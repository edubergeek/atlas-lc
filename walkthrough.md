# Developer Walkthrough - Iteration 4: Directory Structure and Docker Compose

This walkthrough provides a high-level technical overview of the reorganized ATLAS Light Curve architecture, Docker Compose orchestration, container security, REST API service, and notebook automation introduced in Iteration 4.

## System Architecture Overview

```mermaid
graph TD
    subgraph Container Runtime (Docker Compose)
        subgraph API Container
            API[api/app.py - Flask REST API]
            HEALTH[/health Endpoint]
            STUBS[Endpoint Stubs]
            API --> HEALTH
            API --> STUBS
        end

        subgraph Notebook Container
            JUP[Jupyter Notebook Server]
            DEMO[notebooks/api_demo.ipynb]
            VIZ[notebooks/atlas_light_curve_viz.ipynb]
            JUP --> DEMO
            JUP --> VIZ
            DEMO -->|HTTP GET /health| API
        end

        subgraph Manifest Service
            MM[manifest/make_manifest.py] -->|Spawns parallel workers| MC[manifest/make_atlas_manifest.py]
            MC -->|Fuzzy Join| MAN[data/manifest.csv]
        end
    end
```

---

## 1. Package Reorganization

The codebase is organized into distinct Python package modules:

1. **`manifest/`**:
   - `make_manifest.py`: Master driver for parallel sky cell manifest creation. Uses `./make_atlas_manifest.py` to launch workers for 1-degree coordinate cells.
   - `make_atlas_manifest.py`: Executes fuzzy coordinate joins for target 1-degree sky cells.
   - `download_data.py`: Command-line utility to retrieve data files directly from ATLAS archives.

2. **`api/`**:
   - `app.py`: Flask REST API providing web service endpoints. Listens on port `5000` (`API_PORT`).

3. **`automation/`**:
   - `create_api_demo_notebook.py`: Programmatically generates `notebooks/api_demo.ipynb`.
   - `create_viz_notebook.py`: Programmatically generates `notebooks/atlas_light_curve_viz.ipynb`.
   - `create_notebook.py`: Exploration notebook generator.

4. **`notebooks/`**:
   - `api_demo.ipynb`: Interactive notebook validating the API service.
   - `atlas_light_curve_viz.ipynb`: Interactive phased light curve visualizer notebook.
   - `explore.ipynb`: Initial data exploration notebook.

---

## 2. Container Security & Docker Compose

### Security Model
- **Non-Root Account**: Container processes execute under the `atlasuser` account (`UID 1000`, `GID 1000`). Root privileges are restricted inside the container namespace.
- **Environment Configuration**: Runtime variables (ports, paths) are managed via `.env`:
  ```env
  API_PORT=5000
  NOTEBOOK_PORT=8888
  DATA_DIR=/scratch/atlas-lc/data
  ```

### Container Services
- **`api`**: Runs `python3 api/app.py` bound to `${API_PORT}:5000`.
- **`notebook`**: Runs `jupyter notebook` bound to `${NOTEBOOK_PORT}:8888`.
- **`manifest`**: One-off container definition for running batch manifest generation.

---

## 3. REST API Implementation

The REST API service (`api/app.py`) provides structured JSON responses:

- **Health Check (`GET /health`)**:
  Returns service status, version, and resolved data directory.
  ```json
  {
    "status": "ok",
    "service": "atlas-lc-api",
    "version": "4.0.0",
    "data_dir": "/scratch/atlas-lc/data"
  }
  ```
- **Stub Endpoints**:
  - `GET /metadata/<objid>`: Returns 501 `not_implemented` status for metadata queries.
  - `GET /timeseries/<objid>`: Returns 501 `not_implemented` status for light curve queries.

---

## 4. Developer Workflows & Commands

### Running Services with Docker Compose
```bash
# Start background services
docker compose up -d

# Check service logs
docker compose logs -f api

# Stop background services
docker compose down
```

### Running Manifest Generation in Docker
```bash
docker compose run --rm manifest bash -c "cd /scratch/atlas-lc && python3 manifest/make_manifest.py --num_workers 12 --ra-start 0 --ra-end 2 --dec-start 30 --dec-end 32"
```

### Regenerating Notebooks
```bash
docker compose run --rm notebook bash -c "cd /scratch/atlas-lc && python3 automation/create_api_demo_notebook.py"
```
