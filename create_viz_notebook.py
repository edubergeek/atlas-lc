#!/usr/bin/env python3
"""
create_viz_notebook.py
Programmatically generates notebooks/atlas_light_curve_viz.ipynb.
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
                    "# ATLAS Survey Variable Star Light Curve Visualizer\n",
                    "\n",
                    "This notebook demonstrates the accuracy of the Asteroid Terrestrial-impact Last Alert System (ATLAS) Lomb-Scargle variability analysis.\n",
                    "It crossmatches candidate variable stars from the **ATLAS-VAR** catalog with the **ATLAS-LC DR2** dataset.\n",
                    "\n",
                    "## Notebook Features\n",
                    "1. Loads the crossmatched manifest containing variable stars, their Gaia DR3 source IDs, and coordinate-derived URLs.\n",
                    "2. Selects exemplars of each variable star class (`dubious`, `PULSE`, `SINE`, `CBH`).\n",
                    "3. Plots side-by-side phased folded light curves (phased over 2 cycles) comparing the newer ATLAS-LC DR2 photometry with the original ATLAS-VAR (DR1) public release.\n",
                    "4. Provides a search feature to look up any Gaia DR3 ID and plot its folded light curve if found in the manifest.\n",
                    "\n",
                    "## Software Guidelines Followed\n",
                    "- Explanatory markdown cells preceding every code cell.\n",
                    "- Clear and commented code.\n",
                    "- Caching dataset downloads locally in the `data/` directory."
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 1. Setup and Imports\n",
                    "We start by importing the necessary python libraries for time series data analysis, tarball extraction, and plotting."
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
                    "import math\n",
                    "import numpy as np\n",
                    "import pandas as pd\n",
                    "import matplotlib.pyplot as plt\n",
                    "\n",
                    "# Configure plotting aesthetics\n",
                    "plt.rcParams['figure.figsize'] = (14, 6)\n",
                    "plt.rcParams['font.size'] = 11\n",
                    "plt.rcParams['grid.alpha'] = 0.4\n",
                    "plt.rcParams['grid.linestyle'] = '--'\n",
                    "plt.rcParams['legend.fontsize'] = 10"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 2. Path Settings and Resource Discovery\n",
                    "Locate the local `data/` directory relative to the notebook, resolving paths to the manifest and comparison light curve files."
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
                    "    DATA_DIR = \"data\"\n",
                    "\n",
                    "MANIFEST_PATH = os.path.join(DATA_DIR, \"manifest.csv\")\n",
                    "VAR_LC_PATH = os.path.join(DATA_DIR, \"atlas_var_light_curves.csv\")\n",
                    "\n",
                    "print(f\"Data Directory resolved to: {DATA_DIR}\")\n",
                    "print(f\"Manifest exists: {os.path.exists(MANIFEST_PATH)}\")\n",
                    "print(f\"ATLAS-VAR light curves exist: {os.path.exists(VAR_LC_PATH)}\")"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 3. Loading the Manifest and Comparison Data\n",
                    "We read the manifest CSV file containing the matched variable stars, coordinates, and classification. We also load the extracted ATLAS-VAR (DR1) light curves."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Load manifest\n",
                    "manifest = pd.read_csv(MANIFEST_PATH)\n",
                    "print(f\"Loaded {len(manifest)} matched variable stars in manifest:\")\n",
                    "print(manifest['class'].value_counts())\n",
                    "\n",
                    "# Load ATLAS-VAR light curve data\n",
                    "df_dr1_all = pd.read_csv(VAR_LC_PATH)\n",
                    "print(f\"\\nLoaded {len(df_dr1_all)} observations from ATLAS-VAR (DR1).\")"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 4. Helper Functions for Data Retrieval\n",
                    "We define functions to extract object metadata from the `.json.tgz` archives and to load light curves for both ATLAS-LC DR2 and ATLAS-VAR."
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
                    "def get_sub_chunk_name(ra, dec):\n",
                    "    \"\"\"Determine the 0.2 x 0.2 deg sub-chunk name based on coordinates.\"\"\"\n",
                    "    sub_ra = 0.2 * math.floor(ra / 0.2)\n",
                    "    sub_dec = 30.0 + 0.2 * math.floor((dec - 30.0) / 0.2)\n",
                    "    return f\"{sub_ra:05.1f}+{sub_dec:04.1f}\"\n",
                    "\n",
                    "def load_dr2_light_curve(object_id, ra, dec):\n",
                    "    \"\"\"Load ATLAS-LC DR2 light curve from its compressed sub-chunk file.\"\"\"\n",
                    "    sub_chunk = get_sub_chunk_name(ra, dec)\n",
                    "    zst_path = os.path.join(DATA_DIR, f\"{sub_chunk}.mrg.zst\")\n",
                    "    if not os.path.exists(zst_path):\n",
                    "        print(f\"Warning: Sub-chunk file {zst_path} not found.\")\n",
                    "        return pd.DataFrame()\n",
                    "    \n",
                    "    cols = [\n",
                    "        'object_id', 'xmatches', 'ra', 'dec', 'mjd', \n",
                    "        'mag', 'dmag', 'fwhm', 'x', 'y', 'dophot_class', 'obs_code'\n",
                    "    ]\n",
                    "    df = pd.read_csv(\n",
                    "        zst_path, \n",
                    "        delim_whitespace=True, \n",
                    "        header=None, \n",
                    "        names=cols,\n",
                    "        compression='zstd'\n",
                    "    )\n",
                    "    df_star = df[df['object_id'] == object_id].copy()\n",
                    "    df_star['filter'] = df_star['obs_code'].str[-1]\n",
                    "    return df_star\n",
                    "\n",
                    "def load_dr1_light_curve(atoid):\n",
                    "    \"\"\"Load ATLAS-VAR (DR1) light curve from our extracted cache.\"\"\"\n",
                    "    df_star = df_dr1_all[df_dr1_all['ATO_ID'] == atoid].copy()\n",
                    "    # Standardize column names to match DR2 for plotting\n",
                    "    # DR1 has 'm' for mag, 'dm' for dmag, 'filter' for filter\n",
                    "    df_star = df_star.rename(columns={'m': 'mag', 'dm': 'dmag'})\n",
                    "    return df_star"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 5. Phase Folding and Side-by-Side Plotting Function\n",
                    "Here we define the core plotting code that folds both light curves over the primary period and plots them side-by-side. The plots share the same units and limits for direct visual comparison."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "def plot_paired_light_curve(star_row):\n",
                    "    object_id = star_row['ATLAS_ID']\n",
                    "    gaia_id = star_row['Gaia_DR3_ID']\n",
                    "    ra = float(star_row['RA'])\n",
                    "    dec = float(star_row['Dec'])\n",
                    "    var_class = star_row['class']\n",
                    "    atoid = star_row['ATOID']\n",
                    "    sub_chunk = get_sub_chunk_name(ra, dec)\n",
                    "    \n",
                    "    # 1. Retrieve period from metadata JSON (if present)\n",
                    "    json_tgz_path = os.path.join(DATA_DIR, f\"{sub_chunk}.json.tgz\")\n",
                    "    period = None\n",
                    "    if os.path.exists(json_tgz_path):\n",
                    "        meta = get_object_metadata(json_tgz_path, object_id)\n",
                    "        if meta and 'peaks' in meta and len(meta['peaks']) > 0:\n",
                    "            period = 1.0 / meta['peaks'][0]['freq']\n",
                    "            \n",
                    "    # 2. Load observations\n",
                    "    df_dr2 = load_dr2_light_curve(object_id, ra, dec)\n",
                    "    df_dr1 = load_dr1_light_curve(atoid)\n",
                    "    \n",
                    "    if df_dr2.empty and df_dr1.empty:\n",
                    "        print(f\"No observations found for {object_id} ({atoid})\")\n",
                    "        return\n",
                    "        \n",
                    "    # If period not in metadata, fallback to Lomb-Scargle period from DR1\n",
                    "    if period is None and not df_dr1.empty:\n",
                    "        period = float(df_dr1['ls_Pday'].iloc[0])\n",
                    "    if period is None:\n",
                    "        period = 1.0 # Default fallback\n",
                    "        \n",
                    "    # Phase fold helper\n",
                    "    # Phase ranges from 0 to 1, duplicate for 2 cycles to show continuity\n",
                    "    mjd0 = df_dr2['mjd'].min() if not df_dr2.empty else df_dr1['mjd'].min()\n",
                    "    \n",
                    "    # Create side-by-side plot with shared X and Y axes\n",
                    "    fig, axes = plt.subplots(1, 2, sharex=True, sharey=True, figsize=(14, 5.5))\n",
                    "    \n",
                    "    # Plotting loop for DR2 and DR1\n",
                    "    datasets = [(df_dr2, axes[0], f\"ATLAS-LC DR2 (Newer)\"), (df_dr1, axes[1], f\"ATLAS-VAR DR1 (Original)\")]\n",
                    "    \n",
                    "    for df_star, ax, title_prefix in datasets:\n",
                    "        if df_star.empty:\n",
                    "            ax.text(0.5, 0.5, 'No Data Available', ha='center', va='center')\n",
                    "            continue\n",
                    "            \n",
                    "        # Calculate phases and duplicate for 2 periods\n",
                    "        phases = ((df_star['mjd'] - mjd0) / period) % 1.0\n",
                    "        phases_double = np.concatenate([phases.values, phases.values + 1.0])\n",
                    "        mags_double = np.concatenate([df_star['mag'].values, df_star['mag'].values])\n",
                    "        errors_double = np.concatenate([df_star['dmag'].values, df_star['dmag'].values])\n",
                    "        filters_double = np.concatenate([df_star['filter'].values, df_star['filter'].values])\n",
                    "        \n",
                    "        # Plot cyan and orange bands\n",
                    "        mask_c = (filters_double == 'c')\n",
                    "        mask_o = (filters_double == 'o')\n",
                    "        \n",
                    "        if np.any(mask_c):\n",
                    "            ax.errorbar(phases_double[mask_c], mags_double[mask_c], yerr=errors_double[mask_c], \n",
                    "                        fmt='o', color='darkcyan', label='Cyan (c)', alpha=0.5, markersize=3)\n",
                    "        if np.any(mask_o):\n",
                    "            ax.errorbar(phases_double[mask_o], mags_double[mask_o], yerr=errors_double[mask_o], \n",
                    "                        fmt='o', color='darkorange', label='Orange (o)', alpha=0.5, markersize=3)\n",
                    "            \n",
                    "        ax.set_xlabel('Phase (2 Cycles)')\n",
                    "        ax.set_title(f\"{title_prefix} | P = {period:.5f} days\")\n",
                    "        ax.grid(True)\n",
                    "        ax.legend(loc='best')\n",
                    "        \n",
                    "    # Label shared Y axis and invert it (smaller magnitudes are brighter)\n",
                    "    axes[0].set_ylabel('Magnitude')\n",
                    "    axes[0].invert_yaxis()\n",
                    "    \n",
                    "    # Main title\n",
                    "    fig.suptitle(f\"Star {object_id} ({atoid}) | Class: {var_class} | Gaia DR3: {gaia_id}\", fontsize=12, weight='bold')\n",
                    "    plt.tight_layout()\n",
                    "    plt.show()"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 6. Plotting Exemplars of Each Variable Star Class\n",
                    "We group the manifest stars by their class (`PULSE`, `SINE`, `CBH`, `dubious`) and plot up to 4 exemplars of each class."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "classes = manifest['class'].unique()\n",
                    "for cls in classes:\n",
                    "    print(f\"\\n{'='*30}\\nShowing exemplars for Class: {cls}\\n{'='*30}\")\n",
                    "    df_cls = manifest[manifest['class'] == cls].head(4)\n",
                    "    for idx, row in df_cls.iterrows():\n",
                    "        plot_paired_light_curve(row)"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 7. Search Manifest by Gaia DR3 Source ID\n",
                    "Use the next two cells to query any Gaia DR3 Source ID. If the star is in the manifest, its phased folded side-by-side light curve will be plotted."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Enter any GAIA DR3 ID here to query the manifest\n",
                    "search_gaia_id = 2861279557302292864"
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Search the manifest and plot if found\n",
                    "matched = manifest[manifest['Gaia_DR3_ID'].astype(str) == str(search_gaia_id)]\n",
                    "\n",
                    "if not matched.empty:\n",
                    "    print(f\"Success! Gaia ID {search_gaia_id} found in the manifest.\")\n",
                    "    plot_paired_light_curve(matched.iloc[0])\n",
                    "else:\n",
                    "    print(f\"Error: Gaia DR3 ID {search_gaia_id} not found in the manifest.\")\n",
                    "    print(\"Please check the ID and try again. Sample IDs in the manifest include:\")\n",
                    "    print(manifest[['ATLAS_ID', 'Gaia_DR3_ID']].head(5).to_string(index=False))"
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
    
    output_path = "notebooks/atlas_light_curve_viz.ipynb"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(notebook, f, indent=2)
    print(f"Successfully generated {output_path}")

if __name__ == "__main__":
    main()
