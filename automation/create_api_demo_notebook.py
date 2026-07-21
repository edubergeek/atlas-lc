#!/usr/bin/env python3
"""
automation/create_api_demo_notebook.py

Programmatically generates notebooks/api_demo.ipynb to demonstrate
and validate the ATLAS Light Curve API endpoints.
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
                    "# ATLAS Light Curve API Validation Demo\n",
                    "\n",
                    "This notebook demonstrates and validates the REST API service implemented in Iteration 4.\n",
                    "\n",
                    "## Notebook Features\n",
                    "1. Configures connection to the ATLAS Light Curve API container/service.\n",
                    "2. Tests the `/health` endpoint to verify service status and data directory configuration.\n",
                    "3. Tests endpoint stubs (`/metadata/<objid>` and `/timeseries/<objid>`) to confirm API routing.\n",
                    "\n",
                    "## Software Guidelines Followed\n",
                    "- Markdown cells explaining each code block prior to execution.\n",
                    "- Well-commented and clean python code."
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 1. Setup and Imports\n",
                    "We start by importing the Python standard library modules required to make HTTP requests and format JSON responses."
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
                    "import requests"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 2. API Service Configuration\n",
                    "We resolve the target API base URL. Inside the Docker Compose network, the service is accessible at `http://api:5000`, or via `http://localhost:5000` when accessed externally."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Resolve API base URL from environment or default to localhost / container service\n",
                    "API_BASE_URL = os.getenv(\"API_URL\", \"http://localhost:5000\")\n",
                    "print(f\"Target API Base URL: {API_BASE_URL}\")"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 3. Test API Health Endpoint (`/health`)\n",
                    "We issue an HTTP GET request to the `/health` endpoint to confirm operational health and view server parameters."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Send request to /health endpoint\n",
                    "health_url = f\"{API_BASE_URL}/health\"\n",
                    "try:\n",
                    "    response = requests.get(health_url, timeout=10)\n",
                    "    print(f\"HTTP Status Code: {response.status_code}\")\n",
                    "    if response.status_code == 200:\n",
                    "        print(\"API Health Check Response:\")\n",
                    "        print(json.dumps(response.json(), indent=2))\n",
                    "    else:\n",
                    "        print(f\"API health check failed with status: {response.status_code}\")\n",
                    "except Exception as e:\n",
                    "    print(f\"Could not connect to API at {health_url}: {e}\")"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## 4. Test API Endpoint Stubs\n",
                    "We query the stub endpoints `/metadata/<objid>` and `/timeseries/<objid>` to verify endpoint routing."
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "test_objid = \"atlas:S0005639+300768\"\n",
                    "\n",
                    "# Test metadata stub\n",
                    "meta_url = f\"{API_BASE_URL}/metadata/{test_objid}\"\n",
                    "try:\n",
                    "    resp = requests.get(meta_url, timeout=10)\n",
                    "    print(f\"GET {meta_url} -> Status {resp.status_code}\")\n",
                    "    print(json.dumps(resp.json(), indent=2))\n",
                    "except Exception as e:\n",
                    "    print(f\"Error connecting to metadata endpoint: {e}\")\n",
                    "\n",
                    "print(\"\\n\" + \"-\"*40 + \"\\n\")\n",
                    "\n",
                    "# Test timeseries stub\n",
                    "ts_url = f\"{API_BASE_URL}/timeseries/{test_objid}\"\n",
                    "try:\n",
                    "    resp = requests.get(ts_url, timeout=10)\n",
                    "    print(f\"GET {ts_url} -> Status {resp.status_code}\")\n",
                    "    print(json.dumps(resp.json(), indent=2))\n",
                    "except Exception as e:\n",
                    "    print(f\"Error connecting to timeseries endpoint: {e}\")"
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

    os.makedirs("notebooks", exist_ok=True)
    output_path = "notebooks/api_demo.ipynb"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(notebook, f, indent=2)
    print(f"Successfully generated {output_path}")


if __name__ == "__main__":
    main()
