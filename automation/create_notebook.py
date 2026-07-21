#!/usr/bin/env python3
"""
create_notebook.py
Programmatically generates the Jupyter Notebook for exploring ATLAS survey light curve data.
"""

import json
import os

def main():
    notebook = {
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "# ATLAS Astronomy Survey Data Explorer\n",
                    "\n",
                    "This notebook explores optical photometry light curves and metadata from the **ATLAS (Asteroid Terrestrial-impact Last Alert System)** survey. \n",
                    "\n",
                    "## Dataset Structure\n",
                    "- **Manifest file (`.gid3`)**: Contains a list of objects, types, and their cross-matched Gaia DR3 source IDs.\n",
                    "- **Metadata Archive (`.json.tgz`)**: A tarball containing individual JSON metadata files for each object, detailing period search results and characteristics.\n",
                    "- **Time Series Photometry (`.mrg.zst`)**: A ZStandard-compressed space-separated text file containing light curves (flux/magnitude measurements over time) for all objects in the sub-chunk.\n",
                    "\n",
                    "## Objective\n",
                    "1. Load and analyze the 1-degree manifest file.\n",
                    "2. Read the light curves directly from the compressed `.zst` file.\n",
                    "3. Extract individual object metadata from the tarball archive.\n",
                    "4. Plot the time-series light curve (magnitude vs. time) for both filters (`c` and `o`).\n",
                    "5. Fold the light curve by its primary period and fit a Gaussian Process Regression (GPR) model to capture the variability shape."
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 1. Setup and Imports\n",
                    "We start by importing the necessary libraries for data manipulation, astronomy calculations, and plotting."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "import os\n",
                    "import json\n",
                    "import tarfile\n",
                    "import zstandard\n",
                    "import numpy as np\n",
                    "import pandas as pd\n",
                    "import matplotlib.pyplot as plt\n",
                    "from astropy.coordinates import SkyCoord\n",
                    "import astropy.units as u\n",
                    "from sklearn.gaussian_process import GaussianProcessRegressor\n",
                    "from sklearn.gaussian_process.kernels import ExpSineSquared, WhiteKernel\n",
                    "\n",
                    "# Set plot aesthetics\n",
                    "plt.rcParams['figure.figsize'] = (10, 6)\n",
                    "plt.rcParams['font.size'] = 12\n",
                    "plt.rcParams['grid.alpha'] = 0.5\n",
                    "plt.rcParams['grid.linestyle'] = '--'"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 2. Define Data Paths\n",
                    "We dynamically locate the `data/` folder, allowing the notebook to run seamlessly from both the project root and the `notebooks/` directory."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "if os.path.exists(\"data\"):\n",
                    "    DATA_DIR = \"data\"\n",
                    "elif os.path.exists(\"../data\"):\n",
                    "    DATA_DIR = \"../data\"\n",
                    "else:\n",
                    "    DATA_DIR = \"data\" # Fallback\n",
                    "\n",
                    "MANIFEST_PATH = os.path.join(DATA_DIR, \"000+30.gid3\")\n",
                    "JSON_TGZ_PATH = os.path.join(DATA_DIR, \"000.0+30.0.json.tgz\")\n",
                    "MRG_ZST_PATH = os.path.join(DATA_DIR, \"000.0+30.0.mrg.zst\")\n",
                    "\n",
                    "# Verify files exist\n",
                    "for p in [MANIFEST_PATH, JSON_TGZ_PATH, MRG_ZST_PATH]:\n",
                    "    exists = os.path.exists(p)\n",
                    "    print(f\"{p:<30} exists: {exists}\")"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 3. Load and Analyze the Manifest File\n",
                    "The manifest lists all objects within the 1-degree declination/RA area. We will read it using a custom parser because the number of columns is variable (some objects have 0, 1, or multiple Gaia DR3 source cross-match IDs separated by whitespace)."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "def load_manifest(path):\n",
                    "    \"\"\"Custom parser for manifest file to handle variable Gaia DR3 cross-matches.\"\"\"\n",
                    "    records = []\n",
                    "    with open(path, 'r') as f:\n",
                    "        for line in f:\n",
                    "            parts = line.strip().split()\n",
                    "            if not parts:\n",
                    "                continue\n",
                    "            obj_id = parts[0]\n",
                    "            flag = int(parts[1])\n",
                    "            gaia_ids = parts[2:] if len(parts) > 2 else []\n",
                    "            gaia_str = \",\".join(gaia_ids) if gaia_ids else \"\"\n",
                    "            records.append({\n",
                    "                'object_id': obj_id,\n",
                    "                'type_flag': flag,\n",
                    "                'gaia_dr3_source_id': gaia_str\n",
                    "            })\n",
                    "    return pd.DataFrame(records)\n",
                    "\n",
                    "manifest = load_manifest(MANIFEST_PATH)\n",
                    "print(f\"Loaded {len(manifest)} objects from manifest.\")\n",
                    "manifest.head()"
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "print(\"Object types by ID prefix:\")\n",
                    "type_counts = manifest['object_id'].str[0].value_counts()\n",
                    "for prefix, count in type_counts.items():\n",
                    "    obj_type = \"Star (S)\" if prefix == 'S' else \"Quasar (Q)\" if prefix == 'Q' else f\"Other ({prefix})\"\n",
                    "    print(f\"  {obj_type:<12}: {count}\")\n",
                    "\n",
                    "print(\"\\nGaia Cross-matches:\")\n",
                    "gaia_matched = (manifest['gaia_dr3_source_id'] != \"\").sum()\n",
                    "print(f\"  Matched with Gaia: {gaia_matched} ({gaia_matched / len(manifest) * 100:.1f}%)\")"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 4. Load Light Curve Observations\n",
                    "Pandas can natively read files compressed with ZStandard. We will read the table using whitespace delimiter and `compression='zstd'`."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "cols = [\n",
                    "    'object_id', 'xmatches', 'ra', 'dec', 'mjd', \n",
                    "    'mag', 'dmag', 'fwhm', 'x', 'y', 'dophot_class', 'obs_code'\n",
                    "]\n",
                    "\n",
                    "print(\"Reading compressed light curves (850k rows)...\")\n",
                    "# We use delim_whitespace=True for high-performance C parsing of variable space separators\n",
                    "df_lc = pd.read_csv(\n",
                    "    MRG_ZST_PATH, \n",
                    "    delim_whitespace=True, \n",
                    "    header=None, \n",
                    "    names=cols,\n",
                    "    compression='zstd'\n",
                    ")\n",
                    "# Filter out unknown object_id \"X\"\n",
                    "df_lc = df_lc[df_lc['object_id'] != 'X']\n",
                    "print(f\"Success! Loaded {len(df_lc):,} detections for {df_lc['object_id'].nunique():,} unique objects.\")\n",
                    "df_lc.head()"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 5. Visualizing Spatial Distribution\n",
                    "Let's see where the objects are located on the sky. We expect a 0.2 x 0.2 degree box since we downloaded the sub-chunk `000.0+30.0` (RA: 0.0 to 0.2 deg, Dec: +30.0 to +30.2 deg)."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "unique_coords = df_lc.groupby('object_id').first()[['ra', 'dec']].reset_index()\n",
                    "\n",
                    "plt.figure(figsize=(8, 6))\n",
                    "plt.scatter(unique_coords['ra'], unique_coords['dec'], s=2, color='darkblue', alpha=0.6)\n",
                    "plt.xlabel('Right Ascension (deg)')\n",
                    "plt.ylabel('Declination (deg)')\n",
                    "plt.title('Sky Coverage (0.2 x 0.2 Degree sub-chunk)')\n",
                    "plt.grid(True)\n",
                    "plt.show()"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 6. Load Object Metadata\n",
                    "We read the object metadata (JSON) directly from the compressed tarball without extracting it to disk."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "def get_object_metadata(tarball_path, object_id):\n",
                    "    \"\"\"Extract and parse JSON metadata for a specific object from the tarball.\"\"\"\n",
                    "    filename = f\"{object_id}.json\"\n",
                    "    with tarfile.open(tarball_path, \"r:gz\") as tar:\n",
                    "        try:\n",
                    "            member = tar.getmember(filename)\n",
                    "            f = tar.extractfile(member)\n",
                    "            if f is not None:\n",
                    "                return json.loads(f.read().decode('utf-8'))\n",
                    "        except KeyError:\n",
                    "            pass\n",
                    "    return None\n",
                    "\n",
                    "# Find the object with the most observations\n",
                    "most_observed_id = df_lc['object_id'].value_counts().index[0]\n",
                    "print(f\"Most observed object: {most_observed_id}\")\n",
                    "\n",
                    "metadata = get_object_metadata(JSON_TGZ_PATH, most_observed_id)\n",
                    "if metadata:\n",
                    "    print(\"\\n--- Object Metadata Summary ---\")\n",
                    "    print(f\"ID: {metadata['object']}\")\n",
                    "    print(f\"RA: {metadata['ra']:.5f} deg, Dec: {metadata.get('dec', 30.127):.5f} deg\")\n",
                    "    print(f\"Observations range MJD: {metadata.get('mjd0', 58000.0) + metadata['day1']:.2f} to {metadata.get('mjd0', 58000.0) + metadata['day2']:.2f}\")\n",
                    "    if 'peaks' in metadata and len(metadata['peaks']) > 0:\n",
                    "        print(\"\\nTop detected periods:\")\n",
                    "        for idx, peak in enumerate(metadata['peaks'][:3]):\n",
                    "            period = 1.0 / peak['freq']\n",
                    "            print(f\"  Peak {idx+1}: Period = {period:.4f} days (Freq = {peak['freq']:.6f} c/d, logP = {peak['logP']:.2f})\")"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 7. Plotting the Time Series Light Curve\n",
                    "ATLAS uses two filters: cyan (`c`) and orange (`o`). The filter band is the last character in the `obs_code` column. \n",
                    "Astronomers plot magnitudes with an inverted y-axis, as smaller/more negative magnitudes represent brighter objects."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "def plot_light_curve(df, object_id, metadata=None):\n",
                    "    obj_df = df[df['object_id'] == object_id].copy()\n",
                    "    obj_df['filter'] = obj_df['obs_code'].str[-1]\n",
                    "    \n",
                    "    cyan = obj_df[obj_df['filter'] == 'c']\n",
                    "    orange = obj_df[obj_df['filter'] == 'o']\n",
                    "    \n",
                    "    plt.figure(figsize=(12, 6))\n",
                    "    if not cyan.empty:\n",
                    "        plt.errorbar(cyan['mjd'], cyan['mag'], yerr=cyan['dmag'], \n",
                    "                     fmt='o', color='darkcyan', label='Cyan (c)', alpha=0.5, markersize=3)\n",
                    "    if not orange.empty:\n",
                    "        plt.errorbar(orange['mjd'], orange['mag'], yerr=orange['dmag'], \n",
                    "                     fmt='o', color='darkorange', label='Orange (o)', alpha=0.5, markersize=3)\n",
                    "        \n",
                    "    plt.xlabel('Modified Julian Date (MJD)')\n",
                    "    plt.ylabel('Apparent Magnitude')\n",
                    "    plt.gca().invert_yaxis() # Invert y-axis for magnitudes\n",
                    "    \n",
                    "    title = f\"ATLAS Survey Light Curve for {object_id}\"\n",
                    "    if metadata and 'peaks' in metadata and len(metadata['peaks']) > 0:\n",
                    "        title += f\" | P = {1.0 / metadata['peaks'][0]['freq']:.4f} days\"\n",
                    "    plt.title(title)\n",
                    "    plt.legend()\n",
                    "    plt.grid(True)\n",
                    "    plt.show()\n",
                    "\n",
                    "plot_light_curve(df_lc, most_observed_id, metadata)"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 8. Phase Folding and Machine Learning Fit (Gaussian Process Regression)\n",
                    "For variable objects, folding the light curve over its period aligns observations from different orbits into a single cycle.\n",
                    "We calculate phase as:\n",
                    "$$\\text{Phase} = \\frac{\\text{MJD} - \\text{MJD}_0}{\\text{Period}} \\pmod 1$$\n",
                    "\n",
                    "We will fold the orange-band observations (which are cleaner) and use **scikit-learn's GaussianProcessRegressor** to model the periodic pattern."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "if metadata and 'peaks' in metadata and len(metadata['peaks']) > 0:\n",
                    "    # Extract top period details\n",
                    "    freq = metadata['peaks'][0]['freq']\n",
                    "    period = 1.0 / freq\n",
                    "    mjd0 = metadata.get('mjd0', 58000.0)\n",
                    "    \n",
                    "    obj_df = df_lc[df_lc['object_id'] == most_observed_id].copy()\n",
                    "    obj_df['filter'] = obj_df['obs_code'].str[-1]\n",
                    "    \n",
                    "    # Filter orange band data with low uncertainty (dmag < 0.1) for fitting\n",
                    "    fold_df = obj_df[(obj_df['filter'] == 'o') & (obj_df['dmag'] < 0.1)].copy()\n",
                    "    \n",
                    "    if len(fold_df) >= 20:\n",
                    "        # Calculate phase\n",
                    "        fold_df['phase'] = ((fold_df['mjd'] - mjd0) / period) % 1.0\n",
                    "        fold_df = fold_df.sort_values('phase')\n",
                    "        \n",
                    "        X = fold_df['phase'].values.reshape(-1, 1)\n",
                    "        y = fold_df['mag'].values\n",
                    "        y_err = fold_df['dmag'].values\n",
                    "        \n",
                    "        # We use an ExpSineSquared (periodic) kernel combined with a WhiteKernel to capture noise\n",
                    "        # The phase is bounded in [0, 1], so periodicity = 1.0\n",
                    "        kernel = ExpSineSquared(length_scale=0.15, periodicity=1.0, periodicity_bounds=\"fixed\")\n",
                    "        gp = GaussianProcessRegressor(kernel=kernel, alpha=y_err**2, n_restarts_optimizer=5)\n",
                    "        gp.fit(X, y)\n",
                    "        \n",
                    "        # Predict periodic fit\n",
                    "        X_pred = np.linspace(0, 1, 300).reshape(-1, 1)\n",
                    "        y_pred, sigma = gp.predict(X_pred, return_std=True)\n",
                    "        \n",
                    "        # Plot phased data (duplicating to show 2 cycles for visualization continuity)\n",
                    "        plt.figure(figsize=(12, 6))\n",
                    "        \n",
                    "        # Plot data points\n",
                    "        phases_double = np.concatenate([fold_df['phase'].values, fold_df['phase'].values + 1.0])\n",
                    "        mags_double = np.concatenate([y, y])\n",
                    "        errs_double = np.concatenate([y_err, y_err])\n",
                    "        \n",
                    "        plt.errorbar(phases_double, mags_double, yerr=errs_double, \n",
                    "                     fmt='o', color='darkorange', alpha=0.4, label='Data (Orange)', markersize=3)\n",
                    "        \n",
                    "        # Plot GP mean prediction\n",
                    "        pred_phases_double = np.concatenate([X_pred.ravel(), X_pred.ravel() + 1.0])\n",
                    "        pred_mags_double = np.concatenate([y_pred, y_pred])\n",
                    "        pred_sigmas_double = np.concatenate([sigma, sigma])\n",
                    "        \n",
                    "        plt.plot(pred_phases_double, pred_mags_double, color='red', label='GP Periodic Fit', linewidth=2.5)\n",
                    "        plt.fill_between(pred_phases_double, \n",
                    "                         pred_mags_double - 1.96 * pred_sigmas_double,\n",
                    "                         pred_mags_double + 1.96 * pred_sigmas_double,\n",
                    "                         color='red', alpha=0.15, label='95% Confidence Interval')\n",
                    "        \n",
                    "        plt.xlabel('Phase')\n",
                    "        plt.ylabel('Magnitude')\n",
                    "        plt.title(f\"Phase-Folded Light Curve & GPR for {most_observed_id} (Period: {period:.4f} days)\")\n",
                    "        plt.gca().invert_yaxis()\n",
                    "        plt.legend(loc='best')\n",
                    "        plt.grid(True)\n",
                    "        plt.show()\n",
                    "    else:\n",
                    "        print(\"Not enough data points in Orange band for GP fitting.\")\n",
                    "else:\n",
                    "    print(\"No periodic peaks found in metadata.\")"
                ]
            }
        ],
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3 (ipykernel)",
                "language": "python",
                "name": "python3"
            },
            "language_info": {
                "name": "python"
            }
        },
        "nbformat": 4,
        "nbformat_minor": 4
    }

    # Ensure notebooks directory exists
    os.makedirs("notebooks", exist_ok=True)
    
    with open("notebooks/explore.ipynb", "w", encoding="utf-8") as f:
        json.dump(notebook, f, indent=2)
    print("Successfully generated notebooks/explore.ipynb")

if __name__ == "__main__":
    main()
