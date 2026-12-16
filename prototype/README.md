# AIRO-Q routing prototype

This prototype is a local web app. It shows how the AIRO-Q span program AND routes each region. It also shows how the machine learning (ML) routers route the same regions. For each router, it shows the total cost and the misses.

A miss is a critical region that a router skips. "Route to quantum" means that the region goes to quantum hardware. "Skip (classical)" means that a classical method computes the region.

## Requirements

- Python 3.10 or later.
- The Python packages in `prototype/requirements.txt`.
- A modern web browser (Chrome, Edge, Firefox or Safari).
- The app does not use the internet. All files come from your computer.

## Install

1. Open a terminal in the repository root.
2. Install the packages:

   ```
   pip install -r prototype/requirements.txt
   ```

3. Copy the HO7-new held-out files to `data/heldout/v7/`. You can also put them in another directory. Then set the environment variable `AIROQ_HO7_DIR` to that directory, or start the server with `--ho7-dir DIRECTORY`.
   If the HO7-new files are not there, the app shows only the other datasets.

## First run: fit the models

Fit the models one time before you start the server:

```
python3 prototype/engine.py --build
```

This step takes a few minutes. It writes the fitted models to disk. The next runs use these files and start quickly.

## Start the app

```
python3 prototype/server.py
```

The server writes `AIRO-Q prototype: http://127.0.0.1:8000`. Open http://127.0.0.1:8000 in your browser. To stop the server, push Ctrl+C in the terminal.

Options:

| Option | Default | Use |
|---|---|---|
| `--host` | 127.0.0.1 | The network address of the server. Keep the default for local use. |
| `--port` | 8000 | The port. Use another port if 8000 is not free. |
| `--root` | the repository root | The directory that contains the data and the models. |
| `--ho7-dir` | none | The directory with the HO7-new files. |

## Use the app

At the top of the page:

- **Dataset**: select the dataset.
- **Seed**: select one of the 5 seeds, or "All seeds". With "All seeds", the app shows the mean total cost and the values for each seed.
- **Upload CSV**: upload your own dataset (see below).

### Overview tab

- One card for each router. The card shows the total cost as a percent of the all-quantum cost, the misses, the recall and the fraction of regions that the router routes to quantum.
- AND (the champion) has a blue border. IND (the industry comparator) has an orange border.
- A bar chart of the total cost of each router. The dashed green line is the oracle. The oracle routes only the critical regions, so its cost is the lower limit.
- A table of cost and misses for each alloy system.
- Counters for the edge cases.

### Regions tab

- One row for each region: the id, the system, the number of sites, E_c/site, critical, the bits C, K and M, and the decisions of AND, IND and full-clf-pooled.
- Filter the rows by system, by critical, by flag, or by a part of the id.
- Click a column header to sort the rows. Click it again to reverse the order.
- The table shows 100 rows on each page. Use "Previous" and "Next" to see more rows.
- Click a row, or select it with the Tab key and push Enter, to open the region details.

### Region details

- The bits C, K and M and the decision of AND for the selected seed.
- A gate diagram of AND(NOT C, OR(K, M)). Blue wires carry 1. Grey dashed wires carry 0.
- One sentence that tells why AND routes or skips the region.
- A number line from 0 to 0.15. It shows the certified interval [lb_site, ub_site], the true E_c/site (if the dataset has labels) and the threshold 0.07.
- The M score and the IND score against their thresholds.
- The decision of every router, and if the decision is a miss.
- The quantum cost of the region and its share of the all-quantum cost.
- Push Esc or click "Close" to close the details.

### Edge cases tab

Lists of regions with counts:

- IND misses and AND misses.
- Critical regions near the threshold (E_c/site in (0.07, 0.08]).
- Non-critical regions near the threshold (E_c/site in [0.06, 0.07]).
- Regions where C vetoes IND: the certificate proves that the region is not critical, but IND routes it to quantum.
- Regions where AND and IND make different decisions.

Click a region id to open its details.

### About tab

The definitions of C, K and M, the formula, the truth table, the total-cost formula with the prices, the thresholds of each seed and the limits of the result.

## Upload and edit a dataset

1. Open the Regions tab. Use the filters to select the regions that you want.
2. Click "Export shown regions" (or "Export all regions"). The browser downloads a CSV file.
3. Open the file in a spreadsheet program or a text editor. Change the values that you want to test. Do not remove or rename a column.
4. Save the file as CSV. You can also compress it with gzip (`.csv.gz`).
5. Click "Upload CSV" and select the file. The server checks the file and computes the bits. This can take some time for a large file.
6. If the file is correct, the app adds it as a new dataset and shows it. If the file has an error, the app shows the error message under the header. Correct the file and upload it again.

### Columns that control the bits

- **C** comes from `e_sec` and `sec_status`. ub_site = (E_uhf - e_sec + 0.0001 n) / n, and C = 1 when ub_site is 0.07 or less. The bound counts only when `sec_status` is `optimal`. To test a failed SDP, set `sec_status` to `failed`. Then C = 0.
- **K** comes from `e_k` (the Krylov energy). lb_site = max(E_uhf - e_k, 0) / n, and K = 1 when lb_site is more than 0.07.
- **M** comes from the ML leaf. It reads all the feature columns, ub_site and lb_site included. A change to a feature changes the M score.
- **critical** is the true label. If you change `E_c_site` or `critical`, the misses change, but the decisions do not change.
- A real bound must be valid. If you set `e_sec` above the true energy, the certificate is false, and AND can miss a critical region. Use this to see why AND needs a valid certificate.

The file must contain all the columns of an export. The label columns E_ed, E_c_site and critical are optional. Without labels, the app shows the decisions but not the misses. The maximum file size is 200 MB.
