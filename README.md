# ATLAS Survey Light Curve Explorer

A Python development project for downloading, parsing, and exploring ATLAS (Asteroid Terrestrial-impact Last Alert System) optical photometry light curves and metadata.

## Project Structure

```
atlas-lc/
├── .gitignore             # Configured to ignore local datasets (data/)
├── requirements.txt       # Python package dependencies
├── download_data.py       # CLI script to download data from the ATLAS servers
├── notebooks/
│   └── explore.ipynb      # Jupyter Notebook walking through data analysis and GP fits
└── data/                  # [Ignored in Git] Local storage for downloaded astronomy files
    ├── 000+30.gid3        # Manifest file
    ├── 000.0+30.0.json.tgz # Metadata JSONs
    └── 000.0+30.0.mrg.zst # Compressed light curves (pandas parses natively)
```

## Installation

Install the required scientific Python libraries using `pip`:

```bash
pip install -r requirements.txt
```

The core dependencies include:
- `pandas` & `numpy` (for fast data frame loading and manipulation)
- `zstandard` (required by pandas for native `.zst` decompression)
- `astropy` (for astronomical coordinate calculations)
- `scikit-learn` (for Gaussian Process Regression modeling of variability)
- `matplotlib` (for light curve plotting)
- `jupyter` (for running the exploration notebook - assume jupyter is installed in the container/environment)

## Data Downloading

Use `download_data.py` to retrieve ATLAS dataset files for a 1-degree area. The script supports downloading specific sub-chunks or all 25 sub-chunks inside the area.

### Usage

```bash
# Download the manifest and a single 0.2 x 0.2 degree sub-chunk (default: 000.0+30.0)
python3 download_data.py --dec dec+30 --ra 000 --sub-ra 000.0 --sub-dec +30.0

# Download the manifest and ALL 25 sub-chunks for a 1-degree area (approx. 570 MB)
python3 download_data.py --dec dec+30 --ra 000 --all
```

### CLI Arguments
*   `--dec`: Declination slice folder (e.g. `dec+30` or `+30`).
*   `--ra`: Right Ascension 1-degree folder (e.g. `000`).
*   `--sub-ra`: Sub-chunk Right Ascension (e.g., `000.0`).
*   `--sub-dec`: Sub-chunk Declination (e.g., `+30.0`).
*   `--all`: Flag to download all 25 sub-chunks inside the RA/Dec grid.
*   `--dest-dir`: Output directory for downloads (default: `data`).

## Data Exploration Notebook

The notebook `notebooks/explore.ipynb` guides you through:
1.  **Parsing Manifests**: A custom parser handles variable-field columns where objects have zero or multiple Gaia DR3 cross-matches.
2.  **Native ZStandard Loading**: Loads the large 850k-line light curve data frame directly from `000.0+30.0.mrg.zst` in seconds.
3.  **Tarball Metadata Extraction**: Reads JSON object files on the fly from the `.json.tgz` archive without extracting them to disk.
4.  **Astronomical Plots**: Visualizes coordinates and plots magnitude vs time with inverted y-axes (brighter sources plotted upwards) and error bars.
5.  **Phase Folding & Gaussian Process Regression**: Extracts the primary variability period from metadata, folds the light curve in phase, and uses `scikit-learn`'s `GaussianProcessRegressor` with a periodic kernel (`ExpSineSquared`) to generate a smooth model of the source's variability.

To open the notebook server:
```bash
jupyter notebook
```
Then navigate to `notebooks/explore.ipynb` in the browser.

## Iteration 2: Variable Star Light Curve Visualizer

Iteration 2 crossmatches candidate variable stars from the ATLAS-VAR catalog (Heinze et al. 2018) with the ATLAS-LC DR2 dataset, generating a manifest of matched objects and presenting side-by-side phased folded light curves.

### Added Component Files

- **`make_atlas_manifest.py`**: A python script that queries the VizieR candidate variable stars table, matches them with the local manifest coordinates using coordinate thresholding, downloads/caches required sub-chunk files and comparison files, and generates `data/manifest.csv` and `data/atlas_var_light_curves.csv`.
- **`create_viz_notebook.py`**: Programmatically generates the visualizer notebook.
- **`notebooks/atlas_light_curve_viz.ipynb`**: The interactive visualizer notebook comparing DR2 and DR1 data.
- **`walkthrough.md`**: Developer overview documentation.

### Usage Instructions

To run the Iteration 2 components:

1.  **Generate Manifest and Cache Data**:
    Run the following command on the server to execute the manifest builder:
    ```bash
    docker exec -it nvpt-gpu-1 bash -c "cd /scratch/atlas-lc && python3 make_atlas_manifest.py"
    ```
    This script will:
    - Query VizieR J/AJ/156/241/table4 for variable stars in our 1-degree box.
    - Match them against `data/000+30.gid3` using coordinate matching.
    - Cache required `.mrg.zst` and `.json.tgz` sub-chunks.
    - Cache comparison light curves to `data/atlas_var_light_curves.csv`.
    - Generate `data/manifest.csv`.

2.  **Generate the Visualizer Notebook**:
    Run the generator script to create the visualizer notebook:
    ```bash
    docker exec -it nvpt-gpu-1 bash -c "cd /scratch/atlas-lc && python3 create_viz_notebook.py"
    ```

3.  **Access the Visualizer Notebook**:
    Access the notebook server in your local browser using the URL:
    `http://localhost:8888/` (from the local machine or remote host port forwarding).
    Open and run **`notebooks/atlas_light_curve_viz.ipynb`** to visualize exemplars of the variable star classes side-by-side. Use the search cell at the bottom of the notebook to search by Gaia DR3 Source ID.

