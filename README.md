# ATLAS Survey Light Curve Explorer

A Python development project for downloading, parsing, and exploring ATLAS (Asteroid Terrestrial-impact Last Alert System) optical photometry light curves and metadata.

## Project Structure

```
atlas-lc/
├── .env                   # Environment configuration (ports, data paths)
├── .gitignore             # Configured to ignore local datasets (data/)
├── Dockerfile             # Multi-stage Docker build with non-root security (atlasuser)
├── docker-compose.yml     # Container orchestration for API, Notebook, and Manifest services
├── requirements.txt       # Python package dependencies
├── manifest/              # Package for sky manifest generation
│   ├── __init__.py
│   ├── download_data.py   # CLI script to download data from ATLAS servers
│   ├── make_atlas_manifest.py # Single cell fuzzy matching manifest builder
│   └── make_manifest.py   # Parallel master manifest builder driver
├── api/                   # REST API service package
│   ├── __init__.py
│   └── app.py             # Flask REST API server (/health endpoint and stubs)
├── automation/            # Setup & notebook generator automation scripts
│   ├── __init__.py
│   ├── create_api_demo_notebook.py # Programmatically generates api_demo.ipynb
│   ├── create_notebook.py # Exploration notebook generator
│   └── create_viz_notebook.py     # Visualization notebook generator
├── notebooks/             # Interactive Jupyter Notebooks
│   ├── api_demo.ipynb     # API validation and health check demonstration notebook
│   ├── atlas_light_curve_viz.ipynb # Phased light curve visualization notebook
│   └── explore.ipynb      # Initial data analysis and GP fits notebook
└── data/                  # [Ignored in Git] Local cache storage for astronomy data files
```

## Docker Compose Orchestration & Runtime Security

Iteration 4 introduces Docker Compose orchestration to provide a reproducible, secure runtime environment.

### Security Highlights
- **Non-Root Account**: Container processes execute under a dedicated non-root user account (`atlasuser` / UID 1000) inside the container namespace.
- **Environment Isolation**: Port mappings and data paths are parameterized via the `.env` file.

### Environment Configuration (`.env`)
Default environment variables defined in `.env`:
```env
API_PORT=5000
NOTEBOOK_PORT=8888
DATA_DIR=/scratch/atlas-lc/data
```

### Starting Container Services
To build and launch the persistent services (`api` and `notebook`) in detached mode:

```bash
docker compose up -d
```

Check running container status:
```bash
docker compose ps
```

To stop services:
```bash
docker compose down
```

---

## Running Sky Manifest Generation via Docker Compose

To run `make_manifest.py` using Docker Compose to produce the full manifest of the sky (or specific RA/Dec slices):

```bash
docker compose run --rm manifest bash -c "cd /scratch/atlas-lc && python3 manifest/make_manifest.py --num_workers 12 --ra-start 0 --ra-end 2 --dec-start 30 --dec-end 32"
```

During development, any Python script can be executed inside the container environment using:
```bash
docker compose run --rm <service> bash -c "cd /scratch/atlas-lc && python3 <script_name>"
```

---

## REST API Service

The REST API service runs in the `api` container on port `5000` (or `API_PORT` from `.env`).

### Health Endpoint
- **URL**: `GET http://localhost:5000/health`
- **Response**:
  ```json
  {
    "status": "ok",
    "service": "atlas-lc-api",
    "version": "4.0.0",
    "data_dir": "/scratch/atlas-lc/data"
  }
  ```

### Stubs
- `GET /metadata/<objid>`: Metadata retrieval stub.
- `GET /timeseries/<objid>`: Light curve time series retrieval stub.

---

## Jupyter Notebook Server

The Jupyter Notebook server runs in the `notebook` container on port `8888` (or `NOTEBOOK_PORT` from `.env`).

Access notebooks via local browser at:
`http://localhost:8888/`

Key notebooks available in `notebooks/`:
1. **`notebooks/api_demo.ipynb`**: Demonstrates and validates the REST API `/health` endpoint and stubs.
2. **`notebooks/atlas_light_curve_viz.ipynb`**: Visualizes folded light curves across variable star classes.
3. **`notebooks/explore.ipynb`**: Demonstrates baseline Lomb-Scargle analysis and Gaussian Process regression.

To programmatically regenerate the demo notebook:
```bash
docker compose run --rm notebook bash -c "cd /scratch/atlas-lc && python3 automation/create_api_demo_notebook.py"
```
