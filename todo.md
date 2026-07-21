# Future Roadmap

## Iteration 5: Database 
Create a Postgres database to store the manifest data and support queries on ATLAS ID, Gaia ID, class and coordinates (ra and dec).

Add a table for the manifest data.

Use SQLAlchemy with the GeoAlchemy2 extension to support queries on coordinates as well as ATLAS ID, Gaia ID and class.

Provide a script to populate the table from scratch and run it automatically if the manifest table is empty.

Do not load the light curve data into the database. It is too large.

As always, provide user instructions in README.md and software development documentation in walkthrough.md.

## Iteration 6: API Implementation
Now that we have a database with the manifest data, we will implement a REST API (using Flask) running in a Docker container for querying the manifest. The API will have the following endpoints:
- /metadata/<objid>: Returns metadata for a given ATLAS_ID.
- /metadata/class/<class>: Returns metadata for all objects of a given class.
- /metadata/class/<class>/sample/<sample_size>: Returns metadata for a given class with a given sample size.
- /metadata/<objid>/format/<format>: Returns metadata for a given ATLAS_ID in the specified format.
- /metadata/class/<class>/format/<format>: Returns metadata for all objects of a given class in the specified format.
- /metadata/class/<class>/sample/<sample_size>/format/<format>: Returns metadata for a given class with a given sample size in the specified format.

An <objid> can either be an ATLAS ID, a GAIA DR3 ID or a RA+Dec pair of coordinates. Will use an unambiguous syntax to specify an <objid>. An <objid> is a composite text string composed of a prefix, one of "atlas", "gaia", "coord", followed by a colon separator, followed by the object or coordinate value. In the case of coordinates a comma will separate the ra and dec coordinates. e.g. "atlas:S0005639+300768", "gaia:5954921865509643136", "coord:132.23,45.67". If coordinates are provided, we will implement a k-nearest-neighbors (k-NN) search of the manifest to find the nearest neighbor to the query coordinates.

A <class> must be one of the ATLAS-VAR classes or the special class "all". The exclamation character will be used to invert the selection logic. E.g. "all" will return an empty set, "!PULSE" will return all objects that are not class "PULSE", and so on. Parentheses may be used to group class selections with boolean logic. E.g. "(PULSE or !ECLIPSE)" will return all objects that are either class "PULSE" or not class "ECLIPSE".

A <sample_size> is a positive integer number of examples desired per class. If the number of available objects in a class is less than the requested sample size, then all available objects will be returned. Samples will be randomly selected from the objects in the class (or from all objects if "all" is specified). 

A <format> is either "json", "csv", or "fits". 

If "json" is selected, the response will be a JSON object containing the metadata and/or light curve time series for the requested objects. The JSON object will be formatted as a single line.

If "csv" is selected, the response will be a URL to a CSV file containing the metadata and/or light curve time series for the requested objects. The API will create a temporary CSV file in the local cache directory and return a URL to that file.

If "fits" is selected, the response will be a FITS file containing the metadata and/or light curve time series for the requested objects. The API will create a temporary FITS file in the local cache directory and return a URL to that file.

Temporary files will be cleaned from cache by a clean_cache.py script via a cron job running daily. We will use /etc/cron.d/cache_clean to specify the cron job.

As always, provide user instructions in README.md and software development documentation in walkthrough.md.

## Iteration 7: Light Curve CSV File Creation Bash Script

Implement a bash script that, given a list of ATLAS IDs, will produce a compressed CSV file (using gzip) containing the light curve time series for all objects returned by the query. The bash script will be executable by any user with the necessary permissions and will replace the stub bash script described in Phase 4b. The list of ATLAS IDs will be read from a csv format file. The name of the file will be passed to the script as a command line argument. This script may use existing download functions from the atlas_make_manifest.py script to download light curves for a specified sky cell. To prevent running out of disk storage, the bash script should check the available disk space before downloading and abort with an error message if the disk space is insufficient. The script should also clean up any temporary files it creates.

As always, provide user instructions in README.md and software development documentation in walkthrough.md.

## Iteration 8: Light Curve API Implementation
Now that we have a script that produces a downloadable light curve file, we will implement the timeseries API endpoints using FastAPI. The API will have the following endpoints:
- /timeseries/<objid>: Returns light curve time series for a given ATLAS_ID.
- /timeseries/class/<class>: Returns light curve time series for all objects of a given class.
- /timeseries/class/<class>/sample/<sample_size>: Returns light curve time series for a given class with a given sample size.
- /timeseries/<objid>/format/<format>: Returns light curve time series for a given ATLAS_ID in the specified format.
- /timeseries/class/<class>/format/<format>: Returns light curve time series for all objects of a given class in the specified format.
- /timeseries/class/<class>/sample/<sample_size>/format/<format>: Returns light curve time series for a given class with a given sample size in the specified format.

## Iteration 9: Light Curve Visualization using API
Implement a new light curve visualization Jupyter Notebook, based on the existing one, but using the new API to sample 4 of each class of variable star and produce visualizations of each folded light curve.

As always, provide user instructions in README.md and software development documentation in walkthrough.md.

## Software Guidelines
1. Include a markdown cell before each code cell that explain the code below.
2. Comment code to make the purpose clear 
3. Automatically download data files but only after checking the local data directory for an existing copy. In other words, use the data directory as a local cache to make downloading large files from the public data archives efficient.
4. During development, to run python code use the following syntax: docker compose run --rm <service> bash -c "cd /scratch/atlas-lc && python3 <script_name>".
5. Describe the new functionality in README.md and include instructions for a human user to follow to use the code that was generated.
6. Describe software documentation for devleopers by creating and/or adding sections to a markdown file named "walkthrough.md" that may serve as a high-level overview of the code for new developers.