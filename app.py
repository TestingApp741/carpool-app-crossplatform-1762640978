import argparse
import json
import logging
import os
import random
import socket
from pathlib import Path
from typing import Optional

from flask import Flask, jsonify, send_from_directory, request

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

# Initialize Flask app
app = Flask(__name__)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Configure JSON responses to ensure consistent content type and encoding
app.config["JSONIFY_PRETTYPRINT_REGULAR"] = False
app.config["JSON_SORT_KEYS"] = False


@app.route("/", methods=["GET"])
def serve_smoke_test():
    """
    Serve the smoke-test HTML file at the root endpoint.
    This allows UI preview without requiring Flask static folders.
    """
    base_dir = Path(__file__).resolve().parent
    test_file = "test_index.html"
    test_path = base_dir / test_file
    if not test_path.is_file():
        logger.error(f"Smoke test file not found: {test_path}")
        return (
            "Smoke test file not found. Please ensure test_index.html exists.",
            500,
            {"Content-Type": "text/plain; charset=utf-8"},
        )
    return send_from_directory(directory=str(base_dir), filename=test_file)


@app.route("/api/health", methods=["GET"])
def health_check():
    """
    Health check endpoint for automated monitoring.
    Returns a simple JSON indicating service status.
    """
    response = {"status": "ok"}
    return jsonify(response), 200


def _find_free_port() -> int:
    """
    Find a free port on localhost by binding to port 0.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def _get_port_from_env_or_default() -> int:
    """
    Determine the port to run the server on, checking environment variables
    and falling back to a free port.
    """
    for env_var in ("PREVIEW_SERVER_PORT", "PORT"):
        port_str = os.getenv(env_var)
        if port_str:
            try:
                port = int(port_str)
                if 1 <= port <= 65535:
                    return port
                else:
                    logger.warning(
                        f"Environment variable {env_var}={port_str} is out of valid port range."
                    )
            except ValueError:
                logger.warning(
                    f"Environment variable {env_var}={port_str} is not a valid integer."
                )
    return _find_free_port()


def create_app() -> Flask:
    """
    Factory function to create and configure the Flask app.
    This allows for easier testing and extensibility.
    """
    # Additional configuration, blueprint registration, and middleware setup
    # would be done here in a full implementation.

    return app


def main():
    parser = argparse.ArgumentParser(description="Run the Carpool Flask server.")
    parser.add_argument(
        "--host",
        type=str,
        default="0.0.0.0",
        help="Host IP address to listen on (default: 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Port number to listen on (default: from PREVIEW_SERVER_PORT, PORT, or random free port)",
    )
    args = parser.parse_args()

    host = args.host
    port: Optional[int] = args.port

    if port is None:
        port = _get_port_from_env_or_default()

    logger.info(f"Starting server on {host}:{port} (debug=False)")
    # Run with debug=False to avoid multiprocessing semaphore leaks
    app.run(host=host, port=port, debug=False)


if __name__ == "__main__":
    main()