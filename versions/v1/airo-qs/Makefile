.PHONY: all quick test figures clean-cache
all:       ; bash run_all.sh
quick:     ; bash run_all.sh --quick
test:      ; python3 -m pytest -q
figures:   ; python3 experiments/make_figures.py
clean-cache: ; rm -rf results/default/cache
