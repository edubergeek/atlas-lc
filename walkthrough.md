# Developer Walkthrough - Iteration 3

This walkthrough provides a high-level overview of the ATLAS Light Curve Iteration 3 code and parallel data pipeline. It is designed to help new developers understand the architecture and quickly get up to speed.

## Architecture Overview

The Iteration 3 pipeline is structured to eliminate third-party VizieR spatial crossmatching API dependencies by doing a local **fuzzy join** based on coordinates encoded in the ATLAS and ATLAS-VAR IDs. It supports parallel execution across 1-degree sky cells.

```mermaid
graph TD
    ML[make_manifest.py] -->|Spawns parallel workers| MC[make_atlas_manifest.py]
    G[data/cell_name.gid3] --> MC
    CC[data/atlas_lc_dr1_*.csv] --> MC
    MC -->|Fuzzy Join| MC_C[data/manifest_cell_name.csv]
    MC -->|Extract Light Curves| LC_C[data/atlas_var_light_curves_cell_name.csv]
    MC -->|Download Sub-chunks| SC[data/*.mrg.zst & data/*.json.tgz]
    MC_C -->|Merge| MM[data/manifest.csv]
    LC_C -->|Merge| ML_M[data/atlas_var_light_curves.csv]
    MM --> NB[notebooks/atlas_light_curve_viz.ipynb]
    ML_M --> NB
```

---

## 1. Local Fuzzy Coordinate Join

Rather than using spatial queries on remote servers, the join is done locally:
- Right Ascension and Declination are parsed from the ATLAS ID strings (e.g. `S0005639+300768` -> `0.56390` RA, `30.07680` Dec) and the original `ATO_ID` from `atlas_lc_dr1` CSV files (e.g., `J000.5639+30.0767`).
- The coordinates are scaled to $10000$ decimal degrees and compared as integers.
- **Fuzzy Condition**:
  - Declination difference (signed, to correctly handle equator crossings) is $\le 1$ digit.
  - Right Ascension difference (with modulo $3600000$ to handle carrying across the $0/360$ degree boundary) is $\le 1$ digit.
- If both match, the star is joined.

---

## 2. Command Line Targeting (`make_atlas_manifest.py`)

The manifest builder is targeting a single 1-degree sky cell:
```bash
python3 make_atlas_manifest.py --ra <ra> --dec <dec>
```
- It downloads the `.gid3` file for the cell if not cached.
- Downloads the parent comparison CSV file `atlas_lc_dr1_*.csv` covering the cell's RA.
- Filters variable stars inside the cell, performs the local fuzzy join, caches required sub-chunk files (`.mrg.zst` and `.json.tgz`), and writes cell-level outputs `data/manifest_{cell}.csv` and `data/atlas_var_light_curves_{cell}.csv`.

---

## 3. Parallel Master Execution (`make_manifest.py`)

To process the entire sky (or specific slices), `make_manifest.py` acts as a driver:
- Accepts `--num_workers` (e.g. 12) for parallelization.
- Groups cells by comparison CSV files to download and process cells sharing the same CSV sequentially.
- **Cache Eviction**: Dynamically checks disk space using `shutil.disk_usage()`. If free space drops below 30 GB, it deletes processed large CSV files to keep the disk footprint minimal.
- Merges all individual cell outputs into single master `data/manifest.csv` and `data/atlas_var_light_curves.csv` files, then removes cell-level temporary files.

---

## Developer Operations (How to run)

To run the pipeline on the server context (`moana` / `aragorn`):
1. **Generate Sky Manifest (Parallel)**:
   ```bash
   docker exec -it nvpt-gpu-1 bash -c "cd /scratch/atlas-lc && python3 make_manifest.py --num_workers 12 --ra-start 0 --ra-end 2 --dec-start 30 --dec-end 32"
   ```
2. **Generate the Visualizer Notebook**:
   ```bash
   docker exec -it nvpt-gpu-1 bash -c "cd /scratch/atlas-lc && python3 create_viz_notebook.py"
   ```
3. **Open Jupyter Notebook server**:
   Access the server via your browser at `http://localhost:8888/` (locally or using port forwarding).
