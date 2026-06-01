"""
pipeline.py — Main Processing Pipeline
Orchestrates the full workflow: load → clean → detect → classify → analyze
"""
import numpy as np
import time

from .loader import load_point_cloud, load_from_bytes
from .plane_detector import detect_planes, downsample_points, remove_outliers, estimate_normals
from .orientation import normal_to_orientation, normals_to_orientations
from .set_classifier import classify_discontinuity_sets, compute_spacing
from .stereonet import generate_stereonet_data
from .rmr import auto_rmr_from_analysis, compute_rmr, compute_q_system


def process_point_cloud(
    file_path: str = None,
    file_bytes: bytes = None,
    filename: str = None,
    params: dict = None,
) -> dict:
    """
    Full processing pipeline for geological structure mapping.

    Parameters:
        file_path: path to point cloud file (or)
        file_bytes: raw bytes + filename (for upload)
        params: processing parameters override

    Returns:
        Complete analysis results dict
    """
    params = params or {}
    t_start = time.time()
    log = []

    # === 1. Load ===
    log.append("Loading point cloud...")
    if file_path:
        raw = load_point_cloud(file_path)
    elif file_bytes and filename:
        raw = load_from_bytes(file_bytes, filename)
    else:
        raise ValueError("Provide file_path or (file_bytes + filename)")

    original_count = raw["num_points"]
    log.append(f"Loaded {original_count:,} points")

    points = raw["points"]
    colors = raw["colors"]

    # === 2. Downsample ===
    voxel_size = params.get("voxel_size", _auto_voxel_size(raw["bbox"]))
    log.append(f"Downsampling with voxel size {voxel_size:.3f}m...")

    points, colors = downsample_points(points, colors, voxel_size=voxel_size)
    log.append(f"After downsample: {len(points):,} points")

    # === 3. Remove outliers ===
    log.append("Removing outliers...")
    points, colors = remove_outliers(points, colors, nb_neighbors=20, std_ratio=2.0)
    log.append(f"After cleaning: {len(points):,} points")

    # === 4. Estimate normals ===
    log.append("Estimating normals...")
    k_neighbors = params.get("k_neighbors", 30)
    normals = estimate_normals(points, k_neighbors=k_neighbors)

    # === 5. Detect planes ===
    log.append("Detecting planar surfaces (RANSAC + DBSCAN)...")
    detection_params = {
        "max_planes": params.get("max_planes", 15),
        "distance_threshold": params.get("distance_threshold", voxel_size * 2),
        "ransac_n": 3,
        "num_iterations": params.get("num_iterations", 2000),
        "min_points_ratio": params.get("min_points_ratio", 0.02),
        "dbscan_eps": params.get("dbscan_eps", voxel_size * 5),
        "dbscan_min_samples": params.get("dbscan_min_samples", 10),
    }
    planes = detect_planes(points, colors, **detection_params)
    log.append(f"Detected {len(planes)} planar surfaces")

    # === 6. Compute orientations ===
    log.append("Computing geological orientations...")
    for p in planes:
        orient = normal_to_orientation(np.array(p["normal"]))
        p["orientation"] = orient

    # === 7. Classify into sets ===
    log.append("Classifying discontinuity sets...")
    n_sets = params.get("n_sets", None)
    sets_result = classify_discontinuity_sets(planes, n_sets=n_sets)
    log.append(f"Classified into {sets_result['n_sets']} sets")

    # === 8. Compute spacing ===
    log.append("Computing spacing...")
    spacings = compute_spacing(planes, sets_result)

    # === 9. Generate stereonet data ===
    log.append("Generating stereonet projection...")
    stereonet = generate_stereonet_data(planes, sets_result)

    # === 10. Auto-fill RMR parameters ===
    log.append("Computing RMR auto-parameters...")
    rmr_auto = auto_rmr_from_analysis(planes, sets_result, spacings)

    # Compute default RMR with auto + defaults
    default_rmr_params = {**{k: v for k, v in rmr_auto["auto_filled"].items()},
                          **{k: v["default"] for k, v in rmr_auto["manual_required"].items()
                             if isinstance(v, dict) and "default" in v}}
    rmr_result = compute_rmr(default_rmr_params)

    # Compute default Q-system
    q_params = {
        "rqd": rmr_auto["auto_filled"]["rqd"],
        "jn": rmr_auto["auto_filled"]["jn"],
        "jr": rmr_auto["manual_required"]["jr"]["default"],
        "ja": rmr_auto["manual_required"]["ja"]["default"],
        "jw": rmr_auto["manual_required"]["jw"]["default"],
        "srf": rmr_auto["manual_required"]["srf"]["default"],
    }
    q_result = compute_q_system(q_params)

    t_end = time.time()
    elapsed = round(t_end - t_start, 2)
    log.append(f"Processing complete in {elapsed}s")

    # === Build response ===
    # Prepare point cloud for frontend (serializable)
    pc_data = _prepare_pointcloud_for_frontend(points, colors, planes, sets_result)

    # Prepare planes for frontend (remove non-serializable data)
    planes_serializable = []
    for p in planes:
        ps = {k: v for k, v in p.items() if k != "inlier_points"}
        planes_serializable.append(ps)

    return {
        "metadata": {
            "original_points": original_count,
            "processed_points": len(points),
            "voxel_size": voxel_size,
            "processing_time": elapsed,
            "bbox": raw["bbox"],
        },
        "planes": planes_serializable,
        "sets": sets_result,
        "spacings": spacings,
        "stereonet": stereonet,
        "rmr": {
            "auto_params": rmr_auto,
            "default_result": rmr_result,
        },
        "q_system": {
            "default_result": q_result,
        },
        "pointcloud": pc_data,
        "log": log,
    }


def _auto_voxel_size(bbox: dict) -> float:
    """Determine voxel size based on bounding box dimensions."""
    max_dim = max(bbox["size"]["x"], bbox["size"]["y"], bbox["size"]["z"])
    # Target ~50k-100k points after downsampling
    # Rough heuristic: voxel_size ≈ max_dim / 200
    voxel_size = max_dim / 200.0
    # Clamp to reasonable range
    return max(0.01, min(0.5, voxel_size))


def _prepare_pointcloud_for_frontend(
    points: np.ndarray,
    colors: np.ndarray,
    planes: list,
    sets_result: dict,
) -> dict:
    """
    Prepare point cloud data for Three.js rendering.
    Includes per-point plane and set assignments.
    """
    n = len(points)

    # Create per-point labels
    plane_labels = np.full(n, -1, dtype=int)
    set_labels = np.full(n, -1, dtype=int)

    for p in planes:
        for idx in p["inlier_indices"]:
            if idx < n:
                plane_labels[idx] = p["id"]
                if p["id"] < len(sets_result["labels"]):
                    set_labels[idx] = sets_result["labels"][p["id"]]

    # Flatten arrays for efficient transfer
    return {
        "positions": points.flatten().tolist(),
        "colors": colors.flatten().tolist() if colors is not None else None,
        "plane_labels": plane_labels.tolist(),
        "set_labels": set_labels.tolist(),
        "num_points": n,
    }
