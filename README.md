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
