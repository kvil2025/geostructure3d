"""
plane_detector.py — Multi-plane Detection using RANSAC + DBSCAN
Iteratively extracts planar surfaces from point clouds.
"""
import numpy as np

try:
    import open3d as o3d
except ImportError:
    o3d = None

from sklearn.cluster import DBSCAN


def estimate_normals(points: np.ndarray, k_neighbors: int = 30) -> np.ndarray:
    """
    Estimate surface normals using PCA on K-nearest neighbors.

    Parameters:
        points: np.ndarray (N, 3)
        k_neighbors: number of neighbors for normal estimation

    Returns:
        normals: np.ndarray (N, 3) — unit normal vectors
    """
    if o3d is None:
        raise ImportError("open3d is required for normal estimation")

    pcd = o3d.geometry.PointCloud()
    pcd.points = o3d.utility.Vector3dVector(points)
    pcd.estimate_normals(
        search_param=o3d.geometry.KDTreeSearchParamKNN(knn=k_neighbors)
    )
    pcd.orient_normals_consistent_tangent_plane(k=k_neighbors)

    return np.asarray(pcd.normals)


def detect_planes(
    points: np.ndarray,
    colors: np.ndarray = None,
    max_planes: int = 15,
    distance_threshold: float = 0.05,
    ransac_n: int = 3,
    num_iterations: int = 2000,
    min_points_ratio: float = 0.02,
    dbscan_eps: float = 0.3,
    dbscan_min_samples: int = 10,
) -> list:
    """
    Detect multiple planar surfaces using iterative RANSAC + DBSCAN refinement.

    Workflow:
    1. Run RANSAC to find the best plane
    2. Extract inliers
    3. Run DBSCAN on inliers to separate spatially disconnected segments
    4. Keep only the largest cluster as the true plane
    5. Remove inliers from the point cloud
    6. Repeat until max_planes reached or too few points remain

    Parameters:
        points: np.ndarray (N, 3) — XYZ coordinates
        colors: np.ndarray (N, 3) or None — RGB colors
        max_planes: maximum number of planes to detect
        distance_threshold: RANSAC distance threshold (meters)
        ransac_n: points per RANSAC sample (3 for planes)
        num_iterations: RANSAC iterations
        min_points_ratio: minimum fraction of remaining points for a valid plane
        dbscan_eps: DBSCAN neighborhood radius
        dbscan_min_samples: DBSCAN minimum cluster size

    Returns:
        list of detected planes, each containing:
        - plane_model: [a, b, c, d] coefficients
        - normal: [nx, ny, nz] unit normal
        - inlier_indices: original indices of inlier points
        - inlier_points: np.ndarray (M, 3)
        - centroid: [x, y, z]
        - area_estimate: float (approximate area in m²)
    """
    if o3d is None:
        raise ImportError("open3d is required for plane detection")

    detected_planes = []
    remaining_indices = np.arange(len(points))
    min_points = max(int(len(points) * min_points_ratio), 50)

    for i in range(max_planes):
        if len(remaining_indices) < min_points:
            break

        # Create point cloud from remaining points
        remaining_points = points[remaining_indices]
        pcd = o3d.geometry.PointCloud()
        pcd.points = o3d.utility.Vector3dVector(remaining_points)

        # RANSAC plane segmentation
        try:
            plane_model, inlier_local = pcd.segment_plane(
                distance_threshold=distance_threshold,
                ransac_n=ransac_n,
                num_iterations=num_iterations,
            )
        except Exception:
            break

        if len(inlier_local) < min_points:
            break

        # Get inlier points in local coordinates
        inlier_points_local = remaining_points[inlier_local]

        # DBSCAN to separate spatially disconnected segments
        if len(inlier_points_local) > dbscan_min_samples:
            db = DBSCAN(eps=dbscan_eps, min_samples=dbscan_min_samples)
            labels = db.fit_predict(inlier_points_local)

            if len(set(labels) - {-1}) > 0:
                # Keep only the largest cluster
                unique_labels = set(labels) - {-1}
                largest_label = max(unique_labels, key=lambda l: np.sum(labels == l))
                cluster_mask = labels == largest_label
                inlier_local = np.array(inlier_local)[cluster_mask]
                inlier_points_local = inlier_points_local[cluster_mask]

        if len(inlier_local) < min_points:
            break

        # Map back to original indices
        original_inlier_indices = remaining_indices[inlier_local]

        # Normal vector (ensure unit)
        normal = np.array(plane_model[:3])
        normal = normal / np.linalg.norm(normal)

        # Centroid
        centroid = inlier_points_local.mean(axis=0)

        # Rough area estimate: convex hull area of projected points onto plane
        area = _estimate_plane_area(inlier_points_local, normal)

        detected_planes.append({
            "id": i,
            "plane_model": [float(v) for v in plane_model],
            "normal": [float(v) for v in normal],
            "inlier_indices": original_inlier_indices.tolist(),
            "inlier_points": inlier_points_local,
            "centroid": [float(v) for v in centroid],
            "area_estimate": round(float(area), 3),
            "num_points": len(inlier_local),
        })

        # Remove inliers from remaining points
        remaining_mask = np.ones(len(remaining_indices), dtype=bool)
        remaining_mask[inlier_local] = False
        remaining_indices = remaining_indices[remaining_mask]

    return detected_planes


def _estimate_plane_area(points: np.ndarray, normal: np.ndarray) -> float:
    """
    Estimate the area of a planar region by projecting points onto the plane
    and computing a rough area metric.
    """
    if len(points) < 3:
        return 0.0

    # Create local 2D coordinate system on the plane
    # Choose arbitrary vector not parallel to normal
    if abs(normal[2]) < 0.9:
        ref = np.array([0, 0, 1])
    else:
        ref = np.array([1, 0, 0])

    u = np.cross(normal, ref)
    u = u / np.linalg.norm(u)
    v = np.cross(normal, u)
    v = v / np.linalg.norm(v)

    # Project points to 2D
    centroid = points.mean(axis=0)
    centered = points - centroid
    proj_u = centered @ u
    proj_v = centered @ v

    # Use convex hull area (approximate)
    try:
        from scipy.spatial import ConvexHull
        pts_2d = np.column_stack([proj_u, proj_v])
        hull = ConvexHull(pts_2d)
        return hull.volume  # In 2D, 'volume' is area
    except Exception:
        # Fallback: bounding box area
        u_range = proj_u.max() - proj_u.min()
        v_range = proj_v.max() - proj_v.min()
        return u_range * v_range


def downsample_points(points: np.ndarray, colors: np.ndarray = None,
                      voxel_size: float = 0.05) -> tuple:
    """
    Voxel downsample for performance.

    Returns:
        (downsampled_points, downsampled_colors)
    """
    if o3d is None:
        raise ImportError("open3d is required")

    pcd = o3d.geometry.PointCloud()
    pcd.points = o3d.utility.Vector3dVector(points)
    if colors is not None:
        pcd.colors = o3d.utility.Vector3dVector(colors)

    pcd_down = pcd.voxel_down_sample(voxel_size=voxel_size)

    out_points = np.asarray(pcd_down.points)
    out_colors = np.asarray(pcd_down.colors) if pcd_down.has_colors() else None

    return out_points, out_colors


def remove_outliers(points: np.ndarray, colors: np.ndarray = None,
                    nb_neighbors: int = 20, std_ratio: float = 2.0) -> tuple:
    """
    Remove statistical outliers from point cloud.

    Returns:
        (cleaned_points, cleaned_colors)
    """
    if o3d is None:
        raise ImportError("open3d is required")

    pcd = o3d.geometry.PointCloud()
    pcd.points = o3d.utility.Vector3dVector(points)
    if colors is not None:
        pcd.colors = o3d.utility.Vector3dVector(colors)

    pcd_clean, mask = pcd.remove_statistical_outlier(
        nb_neighbors=nb_neighbors, std_ratio=std_ratio
    )

    out_points = np.asarray(pcd_clean.points)
    out_colors = np.asarray(pcd_clean.colors) if pcd_clean.has_colors() else None

    return out_points, out_colors
