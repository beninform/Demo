"""Flask server for the Bongard experiment.

This is the deployment target (see deploy/PYTHONANYWHERE.md) and replaces the
original Express server, which is kept for reference in legacy-node/server.js.

Routes mirror the Express version:

    GET  /                  -> web/index.html
    GET  /contents          -> { "files": <tree of web/> }
    POST /save              -> writes <data dir>/<filename> from the JSON body
    GET  /<path:filename>   -> static asset out of web/

The catch-all static route only exists so ``flask run`` works locally. On
PythonAnywhere, the img/, logos/ and rules/ folders are served by static file
mappings instead (see deploy/PYTHONANYWHERE.md).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"

# Absolute so the path does not depend on the process working directory.
# Override with DEMO_DATA_DIR to store data outside the repository.
DATA_DIR = Path(os.environ.get("DEMO_DATA_DIR") or BASE_DIR / "data").resolve()

app = Flask(__name__, static_folder=None)

# WSGI entry point name used by PythonAnywhere / gunicorn.
application = app


def _read_dir_recursive(directory: Path) -> dict[str, Any]:
    """Return a nested {name: tree-or-None} mapping, skipping .DS_Store."""
    tree: dict[str, Any] = {}
    for entry in sorted(directory.iterdir()):
        if entry.name == ".DS_Store":
            continue
        tree[entry.name] = _read_dir_recursive(entry) if entry.is_dir() else None
    return tree


@app.get("/")
def index():
    return send_from_directory(WEB_DIR, "index.html")


@app.get("/contents")
def contents():
    try:
        return jsonify({"files": _read_dir_recursive(WEB_DIR)})
    except OSError as err:
        app.logger.error("Error reading directory: %s", err)
        return "Error reading directory", 500


@app.post("/save")
def save():
    payload = request.get_json(silent=True) or {}

    filename = payload.get("filename")
    data = payload.get("data")

    # Same status code and message as the Express route for parity.
    if not filename or not data:
        return jsonify({"error": "Missing filename or data in request body"}), 500

    # Never trust the client-supplied name: reject anything that is not a plain
    # "*.csv" file name so a request cannot escape DATA_DIR.
    raw_name = str(filename)
    safe_name = secure_filename(raw_name)
    if not safe_name.endswith(".csv") or Path(raw_name).name != raw_name:
        return jsonify({"error": "Invalid filename in request body"}), 500

    file_path = DATA_DIR / safe_name
    if file_path.parent != DATA_DIR:
        return jsonify({"error": "Invalid filename in request body"}), 500

    if safe_name != raw_name:
        app.logger.warning("Sanitised filename %r -> %r", raw_name, safe_name)

    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        # newline="" keeps the CSV's LF line endings byte-identical to what
        # Node's fs.writeFile produced (no CRLF translation on Windows).
        with open(file_path, "w", encoding="utf-8", newline="") as handle:
            handle.write(str(data))
    except OSError as err:
        app.logger.error("Error saving the file: %s", err)
        return "Error saving the data", 500

    app.logger.info("Data saved to %s", file_path)
    return jsonify({"success": True, "filePath": str(file_path)})


@app.get("/<path:filename>")
def static_files(filename: str):
    return send_from_directory(WEB_DIR, filename)


if __name__ == "__main__":
    # Local development only; PythonAnywhere uses the WSGI file instead.
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)), debug=True)
