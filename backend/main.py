"""
GeoStructure3D — FastAPI Backend
Point cloud processing for geological structure mapping.
"""
import os
import uuid
import json
import math
import tempfile
from pathlib import Path

import numpy as np
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from processor.pipeline import process_point_cloud
from processor.rmr import compute_rmr, compute_q_system


class NumpyEncoder(json.JSONEncoder):
    """JSON encoder that handles numpy types and NaN/Infinity."""
    def default(self, obj):
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            v = float(obj)
            if math.isnan(v) or math.isinf(v):
                return None
            return v
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)


def sanitize_for_json(obj):
    """Recursively sanitize an object for JSON serialization."""
    if isinstance(obj, dict):
        return {k: sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [sanitize_for_json(item) for item in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        v = float(obj)
        if math.isnan(v) or math.isinf(v):
            return None
        return v
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, np.ndarray):
        return sanitize_for_json(obj.tolist())
    return obj


class SafeJSONResponse(JSONResponse):
    """JSONResponse that handles numpy types and NaN values."""
    def render(self, content) -> bytes:
        return json.dumps(
            sanitize_for_json(content),
            cls=NumpyEncoder,
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")

app = FastAPI(
    title="GeoStructure3D API",
    description="Geological structure mapping from LiDAR point clouds",
    version="0.1.0",
)

# CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session storage (for MVP; use Redis/DB in production)
sessions = {}

# Data directory
DATA_DIR = Path(os.environ.get("DATA_DIR", "./data"))
DATA_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".ply", ".las", ".laz", ".pcd", ".obj", ".xyz", ".pts"}
MAX_FILE_SIZE = 500 * 1024 * 1024  # 500 MB


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "GeoStructure3D API", "version": "0.1.0"}


@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Upload a point cloud file and get a session ID.
    Supported: PLY, LAS, LAZ, PCD, OBJ, XYZ, PTS
    """
    # Validate extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported format: {ext}. Supported: {', '.join(ALLOWED_EXTENSIONS)}")

    # Read file
    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(400, f"File too large. Max: {MAX_FILE_SIZE // (1024*1024)} MB")

    # Generate session
    session_id = str(uuid.uuid4())[:8]

    # Save file
    file_path = DATA_DIR / f"{session_id}{ext}"
    with open(file_path, "wb") as f:
        f.write(contents)

    sessions[session_id] = {
        "id": session_id,
        "filename": file.filename,
        "file_path": str(file_path),
        "size_bytes": len(contents),
        "status": "uploaded",
        "results": None,
    }

    return {
        "session_id": session_id,
        "filename": file.filename,
        "size_mb": round(len(contents) / (1024 * 1024), 2),
    }


@app.post("/api/process/{session_id}")
async def process_session(session_id: str, params: dict = None):
    """
    Process an uploaded point cloud file.
    Optional params: voxel_size, max_planes, distance_threshold, n_sets, etc.
    """
    if session_id not in sessions:
        raise HTTPException(404, f"Session {session_id} not found")

    session = sessions[session_id]

    if session["status"] == "processing":
        raise HTTPException(409, "Processing already in progress")

    session["status"] = "processing"

    try:
        results = process_point_cloud(
            file_path=session["file_path"],
            params=params or {},
        )
        session["results"] = results
        session["status"] = "complete"

        return {
            "session_id": session_id,
            "status": "complete",
            "summary": {
                "original_points": results["metadata"]["original_points"],
                "processed_points": results["metadata"]["processed_points"],
                "planes_detected": len(results["planes"]),
                "sets_classified": results["sets"]["n_sets"],
                "processing_time": results["metadata"]["processing_time"],
                "rmr_class": results["rmr"]["default_result"]["class"],
                "rmr_total": results["rmr"]["default_result"]["total"],
            },
            "log": results["log"],
        }
    except Exception as e:
        session["status"] = "error"
        session["error"] = str(e)
        raise HTTPException(500, f"Processing failed: {str(e)}")


@app.get("/api/results/{session_id}")
async def get_results(session_id: str):
    """Get full analysis results for a session."""
    if session_id not in sessions:
        raise HTTPException(404, f"Session {session_id} not found")

    session = sessions[session_id]

    if session["status"] != "complete":
        return {"session_id": session_id, "status": session["status"]}

    # Return everything except the raw pointcloud data (sent separately)
    results = session["results"]
    return SafeJSONResponse(content={
        "session_id": session_id,
        "status": "complete",
        "metadata": results["metadata"],
        "planes": results["planes"],
        "sets": results["sets"],
        "spacings": results["spacings"],
        "stereonet": results["stereonet"],
        "rmr": results["rmr"],
        "q_system": results["q_system"],
    })


@app.get("/api/pointcloud/{session_id}")
async def get_pointcloud(session_id: str):
    """Get point cloud data formatted for Three.js rendering."""
    if session_id not in sessions:
        raise HTTPException(404, f"Session {session_id} not found")

    session = sessions[session_id]
    if session["status"] != "complete" or not session["results"]:
        raise HTTPException(400, "Processing not complete")

    return SafeJSONResponse(content=session["results"]["pointcloud"])


@app.post("/api/rmr/{session_id}")
async def recalculate_rmr(session_id: str, params: dict = {}):
    """Recalculate RMR with user-provided parameters."""
    if session_id not in sessions:
        raise HTTPException(404, f"Session {session_id} not found")

    session = sessions[session_id]
    if session["status"] != "complete":
        raise HTTPException(400, "Processing not complete")

    # Merge auto-filled with user params
    auto = session["results"]["rmr"]["auto_params"]["auto_filled"]
    merged = {**auto, **params}

    rmr_result = compute_rmr(merged)
    q_result = compute_q_system(merged)

    return SafeJSONResponse(content={
        "rmr": rmr_result,
        "q_system": q_result,
    })


@app.get("/api/sessions")
async def list_sessions():
    """List all sessions."""
    return [
        {
            "id": s["id"],
            "filename": s["filename"],
            "status": s["status"],
            "size_mb": round(s["size_bytes"] / (1024 * 1024), 2),
        }
        for s in sessions.values()
    ]


# === Synthetic Data Generator (for testing) ===

@app.post("/api/generate-synthetic")
async def generate_synthetic():
    """Generate a synthetic point cloud with known geological structures for testing."""
    from processor.synthetic import generate_synthetic_outcrop

    session_id = "synthetic"
    file_path = DATA_DIR / "synthetic.ply"

    generate_synthetic_outcrop(str(file_path))

    sessions[session_id] = {
        "id": session_id,
        "filename": "synthetic_outcrop.ply",
        "file_path": str(file_path),
        "size_bytes": os.path.getsize(str(file_path)),
        "status": "uploaded",
        "results": None,
    }

    return {
        "session_id": session_id,
        "message": "Synthetic outcrop generated with 3 joint sets",
        "file": str(file_path),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
