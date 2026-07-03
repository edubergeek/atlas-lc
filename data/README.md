# atlas-lc data

## Source
The data for this project can be accessed at the Institute for Astronomy's Manoa DTN at the [ATLAS light curve](http://dtn-itc.ifa.hawaii.edu/atlas/lc/) url.
This data was produced by ATLAS PI John Tonry and the ATLAS team. 

## The ATLAS Survey
ATLAS is funded by NASA's Planetary Defense Office.
The four ATLAS survey telescopes scan the night sky to provide early detection and warning of earth impacting asteroids with days to weeks of warning.
More information about the ATLAS survey can be found at the [fallingstar.com](https://fallingstar.com) website.

## Contents
The data directory is used to store downloaded data files to work with locally.
There are typically 3 kinds of files found here:
- Files with a **.gid3** suffix are a Gaia DR3 cross match with ATLAS object IDs.
- Files with a **.tgz** suffix contain a json file for each object within a 1deg ra x 1deg dec projection on the celestial sphere, identified by the directory name and file prefix. 
These json files contain features of an object produced by ATLAS, using various methods, including outpus of the Lomb-Scargle periodicity algorithm.
- Files with a **.zst** suffix contain lists of time series detections, crossmatched to ATLAS object IDs and sorted by sky coordinates and mjd.

A data exploration notebook, **notebooks/explore.ipynb** is provided that goes into more detail and demonstrates using Python to access, analyze and visualize these ATLAS light curves.
