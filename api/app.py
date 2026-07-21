#!/usr/bin/env python3
"""
ATLAS Light Curve REST API Service

Provides web endpoints for catalog metadata and light curve time series.
Iteration 4: Implements active /health endpoint and endpoint stubs.
"""

import os
from flask import Flask, jsonify

app = Flask(__name__)

# Resolve data directory from environment
DATA_DIR = os.getenv("DATA_DIR", "data")


@app.route("/health", methods=["GET"])
def health_check():
    """
    Health check endpoint.
    Returns operational status of the ATLAS Light Curve API.
    """
    return jsonify({
        "status": "ok",
        "service": "atlas-lc-api",
        "version": "4.0.0",
        "data_dir": DATA_DIR
    }), 200


@app.route("/metadata/<objid>", methods=["GET"])
def get_metadata_stub(objid):
    """
    Metadata endpoint stub.
    """
    return jsonify({
        "message": f"Metadata endpoint stub for object: {objid}",
        "status": "not_implemented"
    }), 501


@app.route("/timeseries/<objid>", methods=["GET"])
def get_timeseries_stub(objid):
    """
    Time series endpoint stub.
    """
    return jsonify({
        "message": f"Time series endpoint stub for object: {objid}",
        "status": "not_implemented"
    }), 501


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors with JSON response."""
    return jsonify({"error": "Endpoint or resource not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 internal errors with JSON response."""
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    host = os.getenv("HOST", "0.0.0.0")
    app.run(host=host, port=port, debug=False)
