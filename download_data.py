#!/usr/bin/env python3
"""
download_data.py

A script to download ATLAS survey light curve datasets from the IFA Hawaii server.
Supports downloading the manifest (.gid3), metadata archive (.json.tgz), and
light curves (.mrg.zst) for a specified 1-degree area.

Example:
    python3 download_data.py --dec dec+30 --ra 000 --sub-ra 000.0 --sub-dec +30.0
"""

import os
import sys
import argparse
import requests

BASE_URL = "http://dtn-itc.ifa.hawaii.edu/atlas/lc/"

def parse_args():
    parser = argparse.ArgumentParser(description="Download ATLAS survey light curve data.")
    parser.add_argument("--dec", type=str, default="dec+30",
                        help="Declination slice directory (e.g., 'dec+30' or '+30').")
    parser.add_argument("--ra", type=str, default="000",
                        help="Right ascension 1-degree area folder (e.g., '000').")
    parser.add_argument("--sub-ra", type=str, default="000.0",
                        help="Sub-chunk Right Ascension (e.g., '000.0').")
    parser.add_argument("--sub-dec", type=str, default="+30.0",
                        help="Sub-chunk Declination (e.g., '+30.0').")
    parser.add_argument("--all", action="store_true",
                        help="If set, download all 25 sub-chunks in the RA/Dec area (0.0 to 0.8 RA, +30.0 to +30.8 Dec).")
    parser.add_argument("--dest-dir", type=str, default="data",
                        help="Destination directory for downloads.")
    return parser.parse_args()

def download_file(url, dest_path):
    print(f"Downloading {url} -> {dest_path}")
    response = requests.get(url, stream=True)
    if response.status_code == 404:
        print(f"Error 404: File not found at {url}")
        return False
    response.raise_for_status()
    
    # Ensure folder exists
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    
    with open(dest_path, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)
    return True

def main():
    args = parse_args()
    
    # Normalize declination prefix
    dec_dir = args.dec
    if not dec_dir.startswith("dec"):
        # E.g. "+30" -> "dec+30"
        dec_dir = f"dec{dec_dir}"
        
    dec_val = dec_dir.replace("dec", "") # E.g. "+30"
    ra_val = args.ra # E.g. "000"
    
    # Manifest filename layout: rrrddd.gid3
    manifest_filename = f"{ra_val}{dec_val}.gid3"
    manifest_url = f"{BASE_URL}{dec_dir}/{ra_val}/{manifest_filename}"
    manifest_dest = os.path.join(args.dest_dir, manifest_filename)
    
    print(f"--- Downloading Manifest for {dec_dir}/{ra_val} ---")
    download_file(manifest_url, manifest_dest)
    
    # Determine sub-chunks to download
    sub_chunks = []
    if args.all:
        print("--- Downloading all 25 sub-chunks ---")
        # Sub-chunks are in steps of 0.2
        # E.g. RA: 000.0, 000.2, 000.4, 000.6, 000.8
        # Dec: +30.0, +30.2, +30.4, +30.6, +30.8
        
        # We need to construct the sub-chunks properly
        # E.g. ra_base is "000" or similar. We parse RA as float or keep it formatted.
        # Let's parse ra_val as a float to generate range, but usually the folder format is fixed.
        # For dec, we have a sign and value. E.g. +30.
        dec_sign = "+" if "-" not in dec_val else "-"
        dec_num = int(dec_val.replace("+", "").replace("-", ""))
        
        for ra_idx in range(5):
            r_val = float(ra_val) + ra_idx * 0.2
            r_str = f"{r_val:05.1f}" # E.g. 000.0, 000.2, etc.
            
            for dec_idx in range(5):
                d_val = float(dec_num) + dec_idx * 0.2
                d_str = f"{dec_sign}{d_val:04.1f}" # E.g. +30.0, +30.2, etc.
                
                sub_chunks.append((r_str, d_str))
    else:
        # Single sub-chunk
        sub_chunks.append((args.sub_ra, args.sub_dec))
        
    for r_str, d_str in sub_chunks:
        sub_name = f"{r_str}{d_str}"
        print(f"\n--- Downloading sub-chunk: {sub_name} ---")
        
        # 1. Metadata JSON Tarball: {sub_ra}{sub_dec}.json.tgz
        tgz_filename = f"{sub_name}.json.tgz"
        tgz_url = f"{BASE_URL}{dec_dir}/{ra_val}/{tgz_filename}"
        tgz_dest = os.path.join(args.dest_dir, tgz_filename)
        download_file(tgz_url, tgz_dest)
        
        # 2. Light Curve ZST: {sub_ra}{sub_dec}.mrg.zst
        zst_filename = f"{sub_name}.mrg.zst"
        zst_url = f"{BASE_URL}{dec_dir}/{ra_val}/{zst_filename}"
        zst_dest = os.path.join(args.dest_dir, zst_filename)
        download_file(zst_url, zst_dest)
        
    print("\nDownload complete.")

if __name__ == "__main__":
    main()
