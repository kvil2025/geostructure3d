"""
loader.py — Point Cloud File Loader
Supports: PLY, PCD, OBJ (via Open3D), LAS/LAZ (via laspy)
"""
import os
import tempfile
import numpy as np

try:
    import open3d as o3d
except ImportError:
    o3d = None

try:
    import laspy
except ImportError:
    laspy = None


def load_point_cloud(file_path: str) -> dict:
    """
    Load a point cloud file and return a dict with:
    - points: np.ndarray (N, 3) — XYZ coordinates
    - colors: np.ndarray (N, 3) — RGB colors [0,1] or None
    - normals: np.ndarray (N, 3) — normals or None
    - num_points: int
    - bbox: dict with min/max per axis
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext in ('.las', '.laz'):
        return _load_las(file_path)
    elif ext in ('.ply', '.pcd', '.obj', '.xyz', '.pts'):
        return _load_open3d(file_path)
    else:
        raise ValueError(f"Unsupported file format: {ext}. Supported: .las, .laz, .ply, .pcd, .obj, .xyz, .pts")


def _load_las(file_path: str) -> dict:
    """Load LAS/LAZ file using laspy."""
    if laspy is None:
        raise ImportError("laspy is required for LAS/LAZ files. pip install laspy[lazrs]")

    las = laspy.read(file_path)

    # Get scaled coordinates
    points = np.vstack((las.x, las.y, las.z)).T.astype(np.float64)

    # Try to get RGB colors
    colors = None
    try:
        if hasattr(las, 'red') and hasattr(las, 'green') and hasattr(las, 'blue'):
            r = np.array(las.red, dtype=np.float64)
            g = np.array(las.green, dtype=np.float64)
            b = np.array(las.blue, dtype=np.float64)
            # LAS colors are often 16-bit (0-65535)
            max_val = max(r.max(), g.max(), b.max(), 1.0)
            if max_val > 255:
                r /= 65535.0
                g /= 65535.0
                b /= 65535.0
            else:
                r /= 255.0
                g /= 255.0
                b /= 255.0
            colors = np.vstack((r, g, b)).T
    except Exception:
        pass

    bbox = _compute_bbox(points)

    return {
        "points": points,
        "colors": colors,
        "normals": None,
        "num_points": len(points),
        "bbox": bbox,
    }


def _load_open3d(file_path: str) -> dict:
    """Load PLY/PCD/OBJ using Open3D."""
    if o3d is None:
        raise ImportError("open3d is required for PLY/PCD/OBJ files. pip install open3d")

    pcd = o3d.io.read_point_cloud(file_path)
    points = np.asarray(pcd.points, dtype=np.float64)

    colors = None
    if pcd.has_colors():
        colors = np.asarray(pcd.colors, dtype=np.float64)

    normals = None
    if pcd.has_normals():
        normals = np.asarray(pcd.normals, dtype=np.float64)

    bbox = _compute_bbox(points)

    return {
        "points": points,
        "colors": colors,
        "normals": normals,
        "num_points": len(points),
        "bbox": bbox,
    }


def load_from_bytes(file_bytes: bytes, filename: str) -> dict:
    """Load from bytes (for FastAPI upload handling)."""
    ext = os.path.splitext(filename)[1].lower()
    suffix = ext if ext else '.ply'

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        result = load_point_cloud(tmp_path)
    finally:
        os.unlink(tmp_path)

    return result


def _compute_bbox(points: np.ndarray) -> dict:
    """Compute bounding box from points array."""
    mins = points.min(axis=0)
    maxs = points.max(axis=0)
    return {
        "min": {"x": float(mins[0]), "y": float(mins[1]), "z": float(mins[2])},
        "max": {"x": float(maxs[0]), "y": float(maxs[1]), "z": float(maxs[2])},
        "center": {
            "x": float((mins[0] + maxs[0]) / 2),
            "y": float((mins[1] + maxs[1]) / 2),
            "z": float((mins[2] + maxs[2]) / 2),
        },
        "size": {
            "x": float(maxs[0] - mins[0]),
            "y": float(maxs[1] - mins[1]),
            "z": float(maxs[2] - mins[2]),
        },
    }
