#!/usr/bin/env python3
"""
make_atlas_manifest.py

Refactored for Iteration 3.
Processes a single 1-degree sky cell specified by --ra and --dec arguments.
Performs a local fuzzy join between the local manifest (ATLAS_ID) and the
ATLAS-VAR catalog (ATOID) extracted from comparison CSV files.
Caches downloaded files atomically.
Outputs individual cell manifest and light curves.
"""

import os
import csv
import sys
import json
import math
from pathlib import Path
import argparse
import requests

DR2_BASE_URL = "http://dtn-itc.ifa.hawaii.edu/atlas/lc/"
DR1_BASE_URL = "http://dtn-itc.ifa.hawaii.edu/atlas/dr1/"
DATA_DIR = os.getenv("DATA_DIR", "data")

def download_file(url, dest_path):
    if os.path.exists(dest_path):
        return True
    tmp_path = dest_path + ".tmp"
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    try:
        response = requests.get(url, stream=True, timeout=30)
        if response.status_code == 404:
            return False
        response.raise_for_status()
        with open(tmp_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=65536):
                if chunk:
                    f.write(chunk)
        os.replace(tmp_path, dest_path)
        return True
    except Exception:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        return False

def get_comparison_csv_filename(ra):
    """Find which comparison CSV file covers the target RA."""
    dr1_cache = os.path.join(DATA_DIR, "dr1_files.json")
    if os.path.exists(dr1_cache):
        with open(dr1_cache, 'r') as f:
            files = json.load(f)
    else:
        # Fetch file list from server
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
            # Handle boundary logic: e.g. 359-360 covers 359
            if start <= ra < end:
                return f
    return None

def parse_manifest_gid3(gid3_path):
    records = []
    if not os.path.exists(gid3_path):
        return records
    with open(gid3_path, 'r') as f:
        for line in f:
            parts = line.strip().split()
            if not parts:
                continue
            obj_id = parts[0]
            gaia_ids = parts[2:] if len(parts) > 2 else []
            gaia_str = ",".join(gaia_ids) if gaia_ids else ""
            records.append({
                'object_id': obj_id,
                'gaia_dr3_source_id': gaia_str
            })
    return records

def fuzzy_match(obj_id, var_ra, var_dec, threshold=1):
    """
    Fuzzy coordinate matching by digit difference.
    Handles carry-overs and wraps RA at 360 degrees.
    """
    sign_idx = obj_id.find('+')
    if sign_idx == -1:
        sign_idx = obj_id.find('-')
    if sign_idx == -1:
        return False
    ra_str_2 = obj_id[1:sign_idx]
    dec_str_2 = obj_id[sign_idx+1:]
    dec_sign_2 = obj_id[sign_idx]
    
    implied_divisor = 10000.0
    try:
        ra_val_2 = float(ra_str_2) / implied_divisor
        dec_val_2 = float(dec_sign_2 + dec_str_2) / implied_divisor
    except ValueError:
        return False
        
    # Scale to 10000 units and compare as integers
    ra_int_1 = int(round(var_ra * implied_divisor)) % 3600000
    ra_int_2 = int(round(ra_val_2 * implied_divisor)) % 3600000
    
    dec_int_1 = int(round(var_dec * implied_divisor)) % 900000
    dec_int_2 = int(round(dec_val_2 * implied_divisor)) % 900000
    
    diff_ra = abs(ra_int_1 - ra_int_2)
    diff_ra = min(diff_ra, 3600000 - diff_ra)
    
    diff_dec = abs(dec_int_1 - dec_int_2)
    
    return (diff_ra <= threshold) and (diff_dec <= threshold)

def get_sub_chunk_name(ra, dec):
    # Determine 0.2 x 0.2 deg sub-chunk
    sub_ra = 0.2 * math.floor(ra / 0.2)
    sub_dec = 0.2 * math.floor(dec / 0.2)
    dec_sign = '+' if sub_dec >= 0 else '-'
    return f"{sub_ra:05.1f}{dec_sign}{abs(sub_dec):04.1f}"

def get_sub_chunk_urls(ra_cell, dec_cell, sub_chunk_name):
    dec_sign = '+' if dec_cell >= 0 else '-'
    dec_dir = f"dec{dec_sign}{abs(dec_cell):02d}"
    ra_dir = f"{ra_cell:03d}"
    mrg_url = f"{DR2_BASE_URL}{dec_dir}/{ra_dir}/{sub_chunk_name}.mrg.zst"
    json_url = f"{DR2_BASE_URL}{dec_dir}/{ra_dir}/{sub_chunk_name}.json.tgz"
    return mrg_url, json_url

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ra', type=int, default=0, help='Right Ascension (0-359)')
    parser.add_argument('--dec', type=int, default=30, help='Declination (-90 to 89)')
    parser.add_argument('--match', type=int, default=1, help='Fuzzy match limit')
    parser.add_argument('--cache', action='store_true', help="Cache downloaded files")
    parser.add_argument('--dr1', action='store_true', help="Only download the DR1 csv")
    args = parser.parse_args()
    
    ra = args.ra
    dec = args.dec
    dec_sign = '+' if dec >= 0 else '-'
    cell_name = f"{ra:03d}{dec_sign}{abs(dec):02d}"
    dec_dir = f"dec{dec_sign}{abs(dec):02d}"
    
    os.makedirs(DATA_DIR, exist_ok=True)
    
    # 1. Get comparison CSV filename
    comp_file = get_comparison_csv_filename(ra)
    if not comp_file:
        print(f"[{cell_name}] No comparison file found covering RA {ra}.")
        return
        
    comp_path = os.path.join(DATA_DIR, comp_file)
    comp_url = f"{DR1_BASE_URL}{comp_file}"
    print(f"[{cell_name}] Ensuring comparison catalog {comp_file} is downloaded...")
    download_file(comp_url, comp_path)

    if args.dr1:
        print(f"[{cell_name}] DR1 csv download complete.")
        sys.exit(0)

    
    # 2. Download .gid3 manifest file
    gid3_filename = f"{cell_name}.gid3"
    gid3_url = f"{DR2_BASE_URL}{dec_dir}/{ra:03d}/{gid3_filename}"
    gid3_path = os.path.join(DATA_DIR, gid3_filename)
    
    print(f"[{cell_name}] Checking manifest cell file...")
    if not download_file(gid3_url, gid3_path):
        print(f"[{cell_name}] Cell manifest not found on server. Exiting.")
        # Write empty manifest to avoid breaking merge
        with open(os.path.join(DATA_DIR, f"manifest_{cell_name}.csv"), 'w') as f:
            f.write("ATLAS_ID,Gaia_DR3_ID,RA,Dec,mrg_url,json_url,class,ATOID\n")
        return
        
    manifest_stars = parse_manifest_gid3(gid3_path)
    if not manifest_stars:
        print(f"[{cell_name}] No stars in manifest file.")
        with open(os.path.join(DATA_DIR, f"manifest_{cell_name}.csv"), 'w') as f:
            f.write("ATLAS_ID,Gaia_DR3_ID,RA,Dec,mrg_url,json_url,class,ATOID\n")
        return
    
    print(f"[{cell_name}] {len(manifest_stars)} manifest stars ...")

    # 3. Read variable stars from comparison CSV
    print(f"[{cell_name}] Loading variable stars in coordinate cell range...")
    var_stars = {}
    with open(comp_path, 'r') as f:
        reader = csv.reader(f)
        header = next(reader)
        # Find column indices
        idx_atoid = header.index('ATO_ID')
        idx_ra = header.index('ra')
        idx_dec = header.index('dec')
        idx_class = header.index('CLASS')
        
        for row in reader:
            try:
                v_ra = float(row[idx_ra])
                v_dec = float(row[idx_dec])
                # Check if inside our 1-degree box
                if (ra <= v_ra < ra + 1.0) and (dec <= v_dec < dec + 1.0):
                    v_atoid = row[idx_atoid]
                    var_stars[v_atoid] = {
                        'ra': v_ra,
                        'dec': v_dec,
                        'class': row[idx_class].strip()
                    }
            except (ValueError, IndexError):
                continue
                
    print(f"[{cell_name}] Found {len(var_stars)} target variable stars in DR1 CSV.")
    if not var_stars:
        with open(os.path.join(DATA_DIR, f"manifest_{cell_name}.csv"), 'w') as f:
            f.write("ATLAS_ID,Gaia_DR3_ID,RA,Dec,mrg_url,json_url,class,ATOID\n")
        return

    # 4. Perform fuzzy join
    print(f"[{cell_name}] Performing local fuzzy join...")
    matched_records = []
    for m_star in manifest_stars:
        m_id = m_star['object_id']
        for v_atoid, v_data in var_stars.items():
            if fuzzy_match(m_id, v_data['ra'], v_data['dec'], args.match):
                sub_chunk = get_sub_chunk_name(v_data['ra'], v_data['dec'])
                mrg_url, json_url = get_sub_chunk_urls(ra, dec, sub_chunk)
                
                matched_records.append({
                    'ATLAS_ID': m_id,
                    'Gaia_DR3_ID': m_star['gaia_dr3_source_id'],
                    'RA': f"{v_data['ra']:.5f}",
                    'Dec': f"{v_data['dec']:.5f}",
                    'mrg_url': mrg_url,
                    'json_url': json_url,
                    'class': v_data['class'],
                    'sub_chunk': sub_chunk,
                    'ATOID': v_atoid
                })
                break
                
    print(f"[{cell_name}] Matched {len(matched_records)} stars.")
    
#    Don't download large data files. Just build the manifest file!
#    # 5. Download and cache sub-chunk files for matched stars
#    sub_chunks = set(r['sub_chunk'] for r in matched_records)
#    for chunk in sub_chunks:
#        mrg_url, json_url = get_sub_chunk_urls(ra, dec, chunk)
#        download_file(mrg_url, os.path.join(DATA_DIR, f"{chunk}.mrg.zst"))
#        download_file(json_url, os.path.join(DATA_DIR, f"{chunk}.json.tgz"))
#        
#    # 6. Extract comparison light curves to cell file
#    target_atoids = set(r['ATOID'] for r in matched_records)
#    cell_lc_path = os.path.join(DATA_DIR, f"atlas_var_light_curves_{cell_name}.csv")
#    with open(comp_path, 'r') as f_in, open(cell_lc_path, 'w', newline='') as f_out:
#        reader = csv.reader(f_in)
#        writer = csv.writer(f_out)
#        header = next(reader)
#        writer.writerow(header)
#        for row in reader:
#            if row[0] in target_atoids:
#                writer.writerow(row)
                
    # 7. Write cell manifest
    cell_manifest_path = os.path.join(DATA_DIR, f"manifest_{cell_name}.csv")
    with open(cell_manifest_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['ATLAS_ID', 'Gaia_DR3_ID', 'RA', 'Dec', 'mrg_url', 'json_url', 'class', 'ATOID'])
        for r in matched_records:
            writer.writerow([
                r['ATLAS_ID'], r['Gaia_DR3_ID'], r['RA'], r['Dec'],
                r['mrg_url'], r['json_url'], r['class'], r['ATOID']
            ])
            
    # 8. Clean up to iminimize disk space usage
    if not args.cache:
        #f = Path(comp_path)
        #f.unlink(missing_ok=True)
        f = Path(gid3_path)
        f.unlink(missing_ok=True)

    print(f"[{cell_name}] Processing complete.")

if __name__ == "__main__":
    main()
