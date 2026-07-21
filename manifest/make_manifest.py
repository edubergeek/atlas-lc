#!/usr/bin/env python3
"""
make_manifest.py

Master manifest program for Iteration 3.
Partitions the sky into 1-degree cells and executes make_atlas_manifest.py
in parallel using multiprocessing with a worker pool.
Groups cells by comparison CSV range to optimize disk space and bandwidth.
"""

import os
import csv
import sys
from pathlib import Path
import json
import shutil
import argparse
import subprocess
import requests
from multiprocessing import Pool

DR2_BASE_URL = "http://dtn-itc.ifa.hawaii.edu/atlas/lc/"
DR1_BASE_URL = "http://dtn-itc.ifa.hawaii.edu/atlas/dr1/"
DATA_DIR = os.getenv("DATA_DIR", "data")

def get_comparison_csv_filename(ra):
    """Find which comparison CSV file covers the target RA."""
    dr1_cache = os.path.join(DATA_DIR, "dr1_files.json")
    if os.path.exists(dr1_cache):
        with open(dr1_cache, 'r') as f:
            files = json.load(f)
    else:
        try:
            url = "http://dtn-itc.ifa.hawaii.edu/atlas/dr1/"
            r = requests.get(url, timeout=30)
            r.raise_for_status()
            import re
            files = re.findall(r'href=\"(atlas_lc_dr1_[^\"]+\.csv)\"', r.text)
            with open(dr1_cache, 'w') as f:
                json.dump(files, f)
        except Exception:
            files = ["atlas_lc_dr1_000-009.csv"]
            
    for f in files:
        import re
        match = re.search(r'atlas_lc_dr1_(\d+)-(\d+)\.csv', f)
        if match:
            start = int(match.group(1))
            end = int(match.group(2))
            if start <= ra < end:
                return f
    return None

def run_cell_manifest(args_tuple):
    ra, dec = args_tuple
    dec_sign = '+' if dec >= 0 else '-'
    cell_name = f"{ra:03d}{dec_sign}{abs(dec):02d}"
    
    # Locate make_atlas_manifest.py in the same directory as this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    target_script = os.path.join(script_dir, "make_atlas_manifest.py")
    if not os.path.exists(target_script):
        target_script = "./make_atlas_manifest.py"

    cmd = [
        "python3", target_script,
        "--ra", str(ra),
        "--dec", str(dec),
        "--match", "5"
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        # Parse output line count of matched stars if printed
        return (ra, dec, True, f"Successfully processed cell {cell_name}")
    except subprocess.CalledProcessError as e:
        return (ra, dec, False, f"Failed cell {cell_name}: {e.stderr}")

def run_cell_download(args_tuple):
    ra, dec = args_tuple
    dec_sign = '+' if dec >= 0 else '-'
    cell_name = f"{ra:03d}{dec_sign}{abs(dec):02d}"
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    target_script = os.path.join(script_dir, "make_atlas_manifest.py")
    if not os.path.exists(target_script):
        target_script = "./make_atlas_manifest.py"

    cmd = [
        "python3", target_script,
        "--ra", str(ra),
        "--dec", str(dec),
        "--dr1"
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        # Parse output line count of matched stars if printed
        return (ra, dec, True, f"Successfully downloaded DR1 csv for {cell_name}")
    except subprocess.CalledProcessError as e:
        return (ra, dec, False, f"Failed cell {cell_name}: {e.stderr}")

def clean_cache_if_low_space(comp_file, threshold=30):
    filepath = os.path.join(DATA_DIR, comp_file)
    if not os.path.exists(filepath):
        return
    # Check disk space in data directory
    total, used, free = shutil.disk_usage(DATA_DIR)
    # Evict large cache file if free space is less than threshold GB
    if free < threshold * 1024 * 1024 * 1024:
        print(f"Low disk space ({free / 1e9:.2f} GB free). Evicting large cache file: {filepath}")
        try:
            os.remove(filepath)
        except OSError as e:
            print(f"Error deleting cache file {filepath}: {e}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--num_workers', type=int, default=12, help='Number of parallel workers')
    parser.add_argument('--ra-start', type=int, default=0, help='Start RA (0-359)')
    parser.add_argument('--ra-end', type=int, default=360, help='End RA (0-360)')
    parser.add_argument('--dec-start', type=int, default=-90, help='Start Dec (-90 to 89)')
    parser.add_argument('--dec-end', type=int, default=90, help='End Dec (-90 to 90)')
    parser.add_argument('--min-avail', type=int, default=30, help='Minimum available storage capacity for caching')
    args = parser.parse_args()

    num_workers = args.num_workers
    print(f"Starting master manifest generation with {num_workers} workers...")
    
    # 1. Generate all cell coordinates in range
    cells = []
    for ra in range(args.ra_start, args.ra_end):
        for dec in range(args.dec_start, args.dec_end):
            cells.append((ra, dec))
            
    print(f"Total target cells to process: {len(cells)}")
    
    # 2. Group cells by comparison CSV file
    grouped_cells = {}
    for ra, dec in cells:
        comp_file = get_comparison_csv_filename(ra)
        if comp_file:
            if comp_file not in grouped_cells:
                grouped_cells[comp_file] = []
            grouped_cells[comp_file].append((ra, dec))
            
    print(f"Grouped cells into {len(grouped_cells)} comparison CSV groups.")
    
    processed_cells = []
    
    # 3. Process groups sequentially
    for comp_file, cell_list in sorted(grouped_cells.items()):
        print(f"\nDownloading {comp_file} ...")
        try:
            result = run_cell_download(cell_list[0])
        except OSError as e:
            print(f"Error downloading DR1 csv file {comp_file}: {e}")
        print(f"\nDownload {comp_file} oomplete")

        print(f"\nProcessing group {comp_file} ({len(cell_list)} cells)...")
        
        # Run worker pool for this group
        with Pool(processes=num_workers) as pool:
            results = pool.map(run_cell_manifest, cell_list)
            
        for ra, dec, success, msg in results:
            processed_cells.append((ra, dec, success))
            if not success:
                print(msg)
                
        # Remove DR1 csv file
        comp_path = os.path.join(DATA_DIR, comp_file)
        f = Path(comp_path)
        f.unlink(missing_ok=True)
        print(f"\nRemoved {comp_file}")

        # Space cleanup check
        clean_cache_if_low_space(comp_file, args.min_avail)
        
    # 4. Merge cell manifest CSV files
    manifest_header = 'ATLAS_ID,Gaia_DR3_ID,RA,Dec,mrg_url,json_url,class,ATOID\n'
    master_manifest_path = os.path.join(DATA_DIR, "manifest.csv")
    
    print("\nMerging cell manifest files...")
    cell_manifests = []
    for ra, dec, success in processed_cells:
        if success:
            dec_sign = '+' if dec >= 0 else '-'
            cell_name = f"{ra:03d}{dec_sign}{abs(dec):02d}"
            cell_path = os.path.join(DATA_DIR, f"manifest_{cell_name}.csv")
            if os.path.exists(cell_path):
                cell_manifests.append(cell_path)
                
    with open(master_manifest_path, 'w') as f_out:
        f_out.write(manifest_header)
        for cp in cell_manifests:
            with open(cp, 'r') as f_in:
                # Skip header
                next(f_in)
                for line in f_in:
                    f_out.write(line)
            # Remove cell file
            try:
                os.remove(cp)
            except OSError:
                pass
                
    print(f"Merged manifest written to {master_manifest_path}.")
    
    # 5. Merge cell light curve CSV files
    print("Merging cell light curve files...")
    cell_lcs = []
    lc_header = None
    
    for ra, dec, success in processed_cells:
        if success:
            dec_sign = '+' if dec >= 0 else '-'
            cell_name = f"{ra:03d}{dec_sign}{abs(dec):02d}"
            cell_path = os.path.join(DATA_DIR, f"atlas_var_light_curves_{cell_name}.csv")
            if os.path.exists(cell_path):
                cell_lcs.append(cell_path)
                
    master_lc_path = os.path.join(DATA_DIR, "atlas_var_light_curves.csv")
    
    if cell_lcs:
        # Read header from the first file
        with open(cell_lcs[0], 'r') as f:
            lc_header = f.readline()
            
        with open(master_lc_path, 'w') as f_out:
            f_out.write(lc_header)
            for cp in cell_lcs:
                with open(cp, 'r') as f_in:
                    # Skip header
                    next(f_in)
                    for line in f_in:
                        f_out.write(line)
                # Remove cell file
                try:
                    os.remove(cp)
                except OSError:
                    pass
                    
    print(f"Merged light curves written to {master_lc_path}.")
    
    # Final statistics
    success_count = sum(1 for _, _, s in processed_cells if s)
    print(f"\nSky manifest processing complete. Successfully processed {success_count}/{len(processed_cells)} cells.")

if __name__ == "__main__":
    main()
