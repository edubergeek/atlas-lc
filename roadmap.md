# Development Roadmap

## Iteration 1
The ATLAS Light Curve project uses an iterative (spiral) development methodology. The project began with a baseline notebook "explore.ipynb" to demonstrate accessing data from the [IfA public ATLAS light curve archive](http://dtn-itc.ifa.hawaii.edu/atlas/lc/) known hereafter as "ATLAS-LC DR2". 

## Iteration 2
The second iteration proves the accuracy of the ATLAS light curve Lomb-Scargle analysis by selecting each variable star from the [ATLAS-VAR](https://archive.stsci.edu/hlsp/atlas-var/), crossmatching to its ATLAS-LC DR2 ATLAS ID and Gaia DR3 ID and generating a manifest in csv file format. The manifest file contains the ATLAS ID, the Gaia DR3 ID, the RA and Dec sky coordinates, the URL of the .2deg by .2def "mrg.zst" file that contains the photometric light curve of the star and the URL of the .2deg by .2deg "json.tgz" file that contains the features, or metadata, of the star. The manifest should include every variable star in the ATLAS-VAR catalog at MAST joined over the ATLAS ID that is shared between ATLAS-VAR and ATLAS-LC DR2. Each row of the manifest (each star) must also include the ATLAS-VAR "class" of the star. 

Once the ATLAS-VAR / ATLAS-LC DR2 crossmatched manifest is produced, generate a jupyter notebook that plots 4 selected exemplars of each class, taken from the ATLAS-VAR paper. Each star's folded light curve will be plotted over 2 periods on the X axis to capture 2 cycles of variability. Each light curve plot will be paired with the same plot using the light curve data from the ATLAS-VAR archive which can be retrieved from the [IfA public ATLAS archive ATLAS-VAR mirror](http://dtn-itc.ifa.hawaii.edu/atlas/dr1/). To be clear, we want to plot 4 examples of each class of variable star as a pair of side-by-side plots, one from ATLAS-LC DR2 and the other from ATLAS-VAR. The plots should share the same X and Y axis units and scales for accurate comparison and should include the ATLAS ID of the star and the human-readbale class (as text).

Finally two cells should allow the user to enter any GAIA DR3 ID for a variable star and search the manifest. If found in the manifest, the folded, 2 period light curve will be plotted with the same information as above.

## Iteration 3
Now that we have a baseline to work with, we should address the fact that our "real" light curves (ATLAS-LC DR2) have IDs that very closely match those of ATLAS-VAR, e.g. (S0005639+300768 vs J000.5639+30.0767). In this iteration we will refactor make_atlas_manifest.py to not use the Vizier cross match and instead, implement a fuzzy join between ATLAS_ID and ATOID (in the manifest.csv file). The fuzzy logic will allow the last digit of either RA or Dec (or both) to differ by 1 from the corresponding value of the other. The other major refactoring change we will make is to specifiy the 1 degree sky cell on the command line by ra and dec arguments. This will allow parallelization of producing the manifest by running multiple one degree sky cells at once. To manage this we will create a new master manifest program named "make_manifest.py" that takes a single argument for the number of parallel tasks then partitions the work across all 1 square degree sky cells with n parallel workers, each running make_atlas-manifest.py for a specific sky cell.

After a full manifest of the entire 4 pi steradian sky is produced we will refactor the atlas_light_curve_viz.ipynb notebook to select 4 samples of every ATLAS-VAR class of variable star and plot them. This is now possible because the manifest.csv now contains nearly every object from the ATLAS-VAR catalog and should contain plenty of examples of each class.


## Software Guidelines
1. Include a markdown cell before each code cell that explain the code below.
2. Comment code to make the purpose clear 
3. Automatically download data files but only after checking the local data directory for an existing copy. In other words, use the data directory as a local cache to make downloading large files from the public data archives efficient.
4. To access the jupyter notebook using a local browser, use, e.g., the url "http://localhost:8888/".
5. Describe the new functionality in README.md and include instructions for a human user to follow to use the code that was generated.
6. Describe software documentation for devleopers by creating and/or adding sections to a markdown file named "walkthrough.md" that may serve as a high-level overview of the code for new developers.