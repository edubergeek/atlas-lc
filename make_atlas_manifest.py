#!/usr/bin/env python3
"""
make_atlas_manifest.py

Queries the VizieR catalog J/AJ/156/241/table4 for variable stars within the
1-degree region (RA: 0.0 to 1.0 deg, Dec: 30.0 to 31.0 deg).
Crossmatches these stars with data/000+30.gid3 using coordinate matching.
Determines sub-chunks, caches/downloads the required sub-chunk files from
the Hawaii server, and caches the 1.9 GB atlas_lc_dr1_000-009.csv file.
Outputs the matched manifest to data/manifest.csv.
"""

import os
import csv
import math
import requests

VIZIER_URL = "http://vizier.u-strasbg.fr/viz-bin/asu-tsv?-source=J/AJ/156/241/table4&RAJ2000=0.0..1.0&DEJ2000=30.0..31.0&-out.max=unlimited"
IFA_BASE_URL = "http://dtn-itc.ifa.hawaii.edu/atlas/lc/"
DR1_BASE_URL = "http://dtn-itc.ifa.hawaii.edu/atlas/dr1/"
DATA_DIR = "data"

def download_file(url, dest_path):
    if os.path.exists(dest_path):
        print(f"Cache hit: {dest_path} already exists.")
        return True
    print(f"Downloading {url} -> {dest_path}...")
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    try:
        response = requests.get(url, stream=True, timeout=30)
        if response.status_code == 404:
            print(f"Error 404: File not found at {url}")
            return False
        response.raise_for_status()
        with open(dest_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=65536):
                if chunk:
                    f.write(chunk)
        print(f"Download complete: {dest_path}")
        return True
    except Exception as e:
        print(f"Error downloading {url}: {e}")
        return False

def parse_vizier_tsv(tsv_path):
    print(f"Parsing VizieR TSV: {tsv_path}")
    stars = []
    with open(tsv_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Filter out comments and empty lines
    data_lines = [l for l in lines if not l.startswith('#') and l.strip()]
    if not data_lines:
        print("No data lines found in VizieR TSV.")
        return stars

    # First line is header, second is units, third is dashes
    header = data_lines[0].strip().split('\t')
    data_rows = data_lines[3:]
    
    for row_str in data_rows:
        parts = row_str.strip('\n').split('\t')
        if len(parts) < len(header):
            continue
        row_dict = dict(zip(header, parts))
        stars.append(row_dict)
        
    print(f"Parsed {len(stars)} candidate variable stars from VizieR.")
    return stars

def parse_manifest_gid3(gid3_path):
    print(f"Parsing ATLAS-LC DR2 manifest: {gid3_path}")
    records = []
    with open(gid3_path, 'r') as f:
        for line in f:
            parts = line.strip().split()
            if not parts:
                continue
            obj_id = parts[0]
            flag = int(parts[1])
            gaia_ids = parts[2:] if len(parts) > 2 else []
            gaia_str = ",".join(gaia_ids) if gaia_ids else ""
            
            # Parse coordinates from ID
            # e.g., S0005187+301690
            sign_idx = obj_id.find('+')
            if sign_idx == -1:
                sign_idx = obj_id.find('-')
            if sign_idx == -1:
                continue
            ra_str = obj_id[1:sign_idx]
            dec_str = obj_id[sign_idx:]
            
            try:
                ra_val = float(ra_str) / 10000.0
                dec_val = float(dec_str) / 10000.0
                records.append({
                    'object_id': obj_id,
                    'ra': ra_val,
                    'dec': dec_val,
                    'gaia_dr3_source_id': gaia_str
                })
            except ValueError:
                continue
    print(f"Parsed {len(records)} records from manifest.")
    return records

def get_sub_chunk_name(ra, dec):
    # RA range: [0.0, 1.0], Dec range: [30.0, 31.0]
    # Boxes of 0.2 degrees
    sub_ra = 0.2 * math.floor(ra / 0.2)
    sub_dec = 30.0 + 0.2 * math.floor((dec - 30.0) / 0.2)
    return f"{sub_ra:05.1f}+{sub_dec:04.1f}"

def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    
    # 1. Download VizieR table J/AJ/156/241/table4 if not cached
    vizier_tsv_path = os.path.join(DATA_DIR, "vizier_table4.tsv")
    download_file(VIZIER_URL, vizier_tsv_path)
    
    # 2. Parse datasets
    viz_stars = parse_vizier_tsv(vizier_tsv_path)
    gid3_path = os.path.join(DATA_DIR, "000+30.gid3")
    manifest_stars = parse_manifest_gid3(gid3_path)
    
    # 3. Crossmatch using coordinates
    print("Performing crossmatch (3 arcsecond tolerance)...")
    matched_records = []
    # 3 arcseconds in degrees is 3.0 / 3600.0 = 0.000833 deg
    tolerance = 3.0 / 3600.0
    cos_dec = math.cos(math.radians(30.0))
    
    for v_star in viz_stars:
        v_ra = float(v_star['RAJ2000'])
        v_dec = float(v_star['DEJ2000'])
        v_class = v_star['Class'].strip()
        v_atoid = v_star['ATOID'].strip()
        
        # Find closest star in manifest
        best_match = None
        min_dist = float('inf')
        
        for m_star in manifest_stars:
            d_ra = (v_ra - m_star['ra']) * cos_dec
            d_dec = v_dec - m_star['dec']
            dist = math.sqrt(d_ra**2 + d_dec**2)
            
            if dist < min_dist:
                min_dist = dist
                best_match = m_star
                
        if best_match and min_dist <= tolerance:
            # We have a match!
            sub_chunk = get_sub_chunk_name(v_ra, v_dec)
            
            # Construct URLs
            mrg_url = f"{IFA_BASE_URL}dec+30/000/{sub_chunk}.mrg.zst"
            json_url = f"{IFA_BASE_URL}dec+30/000/{sub_chunk}.json.tgz"
            
            matched_records.append({
                'ATLAS_ID': best_match['object_id'],
                'Gaia_DR3_ID': best_match['gaia_dr3_source_id'],
                'RA': f"{v_ra:.5f}",
                'Dec': f"{v_dec:.5f}",
                'mrg_url': mrg_url,
                'json_url': json_url,
                'class': v_class,
                'sub_chunk': sub_chunk,
                'ATOID': v_atoid
            })
            print(f"Matched {v_atoid} -> {best_match['object_id']} (Class: {v_class}, Dist: {min_dist*3600:.2f} arcsec)")
            
    print(f"Crossmatch complete. Matched {len(matched_records)} stars out of {len(viz_stars)} candidates.")
    
    # 4. Download and cache required sub-chunk files
    sub_chunks_to_download = set(r['sub_chunk'] for r in matched_records)
    print(f"Required sub-chunks to cache: {sub_chunks_to_download}")
    for chunk in sub_chunks_to_download:
        mrg_url = f"{IFA_BASE_URL}dec+30/000/{chunk}.mrg.zst"
        json_url = f"{IFA_BASE_URL}dec+30/000/{chunk}.json.tgz"
        
        download_file(mrg_url, os.path.join(DATA_DIR, f"{chunk}.mrg.zst"))
        download_file(json_url, os.path.join(DATA_DIR, f"{chunk}.json.tgz"))
        
    # 5. Download and cache the large comparison CSV file
    comparison_csv = "atlas_lc_dr1_000-009.csv"
    comparison_url = f"{DR1_BASE_URL}{comparison_csv}"
    download_file(comparison_url, os.path.join(DATA_DIR, comparison_csv))
    
    # 6. Extract comparison light curves for our matched stars
    print("Extracting variable star light curves from the 1.9 GB file...")
    target_atoids = set(r['ATOID'] for r in matched_records)
    var_lc_path = os.path.join(DATA_DIR, "atlas_var_light_curves.csv")
    with open(os.path.join(DATA_DIR, comparison_csv), 'r') as f_in, open(var_lc_path, 'w', newline='') as f_out:
        reader = csv.reader(f_in)
        writer = csv.writer(f_out)
        header = next(reader)
        writer.writerow(header)
        for row in reader:
            if row[0] in target_atoids:
                writer.writerow(row)
    print(f"Extracted light curves to {var_lc_path}")
    
    # 7. Output the manifest CSV
    manifest_csv_path = os.path.join(DATA_DIR, "manifest.csv")
    print(f"Writing manifest CSV to {manifest_csv_path}...")
    
    with open(manifest_csv_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['ATLAS_ID', 'Gaia_DR3_ID', 'RA', 'Dec', 'mrg_url', 'json_url', 'class', 'ATOID'])
        for r in matched_records:
            writer.writerow([
                r['ATLAS_ID'], r['Gaia_DR3_ID'], r['RA'], r['Dec'],
                r['mrg_url'], r['json_url'], r['class'], r['ATOID']
            ])
            
    print("Manifest generation complete!")

if __name__ == "__main__":
    main()
