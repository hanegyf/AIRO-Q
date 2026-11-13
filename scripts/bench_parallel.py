#!/usr/bin/env python3
"""Measure Ollama decode speed at several concurrency levels, to choose OLLAMA_NUM_PARALLEL and QWEN_SLOTS."""
import argparse
import json
import sys
import threading
import time
import urllib.request

PROMPT = (
    "Write a complete Python module that implements a priority queue with decrease-key using a binary heap, "
    "with type hints, docstrings, and pytest tests. Request id: {idx}."
)


def one_request(host, model, num_predict, idx, results, gate):
    body = json.dumps({
        "model": model,
        "prompt": PROMPT.format(idx=idx),
        "stream": False,
        "keep_alive": "30m",
        "options": {"num_predict": num_predict, "temperature": 0.2},
    }).encode()
    req = urllib.request.Request(host + "/api/generate", data=body, headers={"Content-Type": "application/json"})
    gate.wait()
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=3600) as resp:
            d = json.load(resp)
        results[idx] = {
            "ok": True,
            "wall": time.time() - t0,
            "tokens": d.get("eval_count", 0),
            "decode_s": d.get("eval_duration", 0) / 1e9,
        }
    except Exception as exc:
        results[idx] = {"ok": False, "wall": time.time() - t0, "error": str(exc)}


def run_level(host, model, n, num_predict):
    results = [None] * n
    gate = threading.Event()
    threads = [threading.Thread(target=one_request, args=(host, model, num_predict, i, results, gate)) for i in range(n)]
    for t in threads:
        t.start()
    t0 = time.time()
    gate.set()
    for t in threads:
        t.join()
    wall = time.time() - t0
    ok = [r for r in results if r and r["ok"]]
    tokens = sum(r["tokens"] for r in ok)
    per_req = sorted(r["tokens"] / r["decode_s"] for r in ok if r["decode_s"] > 0)
    return {
        "n": n,
        "ok": len(ok),
        "failed": n - len(ok),
        "wall_s": wall,
        "aggregate_tps": tokens / wall if wall > 0 else 0.0,  # wall-clock, includes prompt processing and queueing
        "median_decode_tps": per_req[len(per_req) // 2] if per_req else 0.0,  # one request's own decode speed
        "slowest_s": max((r["wall"] for r in ok), default=0.0),
        "fastest_s": min((r["wall"] for r in ok), default=0.0),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="http://localhost:11434")
    ap.add_argument("--model", default="qwen3-coder-agent")
    ap.add_argument("--levels", type=int, nargs="+", default=[1, 2, 3, 4])
    ap.add_argument("--num-predict", type=int, default=256)
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--json", help="write raw rows to this path")
    args = ap.parse_args()

    print("warm-up (loads the model, not timed)...", flush=True)
    run_level(args.host, args.model, 1, 8)

    rows = []
    for n in args.levels:
        reps = [run_level(args.host, args.model, n, args.num_predict) for _ in range(args.repeats)]
        row = {k: sum(r[k] for r in reps) / len(reps) for k in ("wall_s", "aggregate_tps", "median_decode_tps", "slowest_s", "fastest_s")}
        row["n"] = n
        row["failed"] = sum(r["failed"] for r in reps)
        rows.append(row)
        print(f"N={n}: aggregate {row['aggregate_tps']:.1f} tok/s, per-request decode {row['median_decode_tps']:.1f} tok/s, "
              f"slowest {row['slowest_s']:.1f}s, failed {row['failed']}", flush=True)

    base = rows[0]["aggregate_tps"] or 1.0
    best = max(r["aggregate_tps"] for r in rows)
    knee = next(r["n"] for r in rows if r["aggregate_tps"] >= 0.9 * best)
    print("\n  N | aggregate tok/s | speedup vs N=1 | tok/s per agent (aggregate / N)")
    for r in rows:
        print(f"{r['n']:3d} | {r['aggregate_tps']:15.1f} | {r['aggregate_tps'] / base:14.2f} | {r['aggregate_tps'] / r['n']:.1f}")
    print(f"\nsmallest N reaching 90% of the best aggregate speed: {knee}  -> suggested OLLAMA_NUM_PARALLEL=QWEN_SLOTS={knee}")
    print("If N > OLLAMA_NUM_PARALLEL on the server, the extra requests queue; the aggregate column then stops rising by construction.")
    if args.json:
        with open(args.json, "w") as f:
            json.dump(rows, f, indent=2)
    sys.exit(0 if all(r["failed"] == 0 for r in rows) else 1)


if __name__ == "__main__":
    main()
