"""
set_classifier.py — Discontinuity Set Classification
Groups detected planes into families based on orientation similarity using K-means.
"""
import numpy as np
from sklearn.cluster import KMeans
from .orientation import normal_to_orientation, compute_mean_orientation, compute_fisher_stats


def classify_discontinuity_sets(
    planes: list,
    n_sets: int = None,
    max_sets: int = 6,
    min_sets: int = 2,
) -> dict:
    """
    Classify detected planes into discontinuity sets (families) based on
    orientation similarity using K-means clustering on normal vectors.

    If n_sets is None, automatically determines the optimal number of sets
    using the silhouette method.

    Parameters:
        planes: list of plane dicts from plane_detector
        n_sets: number of sets to classify (None = auto)
        max_sets: maximum sets to try in auto mode
        min_sets: minimum sets to try in auto mode

    Returns:
        dict with:
        - sets: list of set dicts with id, planes, mean_orientation, fisher_stats, color
        - labels: list of set assignments for each plane
        - n_sets: number of sets found
    """
    if len(planes) < min_sets:
        # Too few planes for meaningful clustering
        return {
            "sets": [{
                "id": 0,
                "plane_ids": [p["id"] for p in planes],
                "mean_orientation": compute_mean_orientation(
                    [normal_to_orientation(np.array(p["normal"])) for p in planes]
                ),
                "fisher_stats": compute_fisher_stats(
                    [normal_to_orientation(np.array(p["normal"])) for p in planes]
                ),
                "color": SET_COLORS[0],
                "n_planes": len(planes),
            }],
            "labels": [0] * len(planes),
            "n_sets": 1,
        }

    # Convert normals to direction cosines
    # Ensure all normals point upward for consistency
    normals = []
    for p in planes:
        n = np.array(p["normal"])
        if n[2] < 0:
            n = -n
        normals.append(n)
    normals = np.array(normals)

    # Determine optimal number of sets
    if n_sets is None:
        n_sets = _find_optimal_k(normals, min_sets, min(max_sets, len(planes)))

    # K-means clustering
    kmeans = KMeans(n_clusters=n_sets, n_init=20, max_iter=500, random_state=42)
    labels = kmeans.fit_predict(normals)

    # Build set information
    sets = []
    for set_id in range(n_sets):
        set_mask = labels == set_id
        set_planes = [planes[i] for i in range(len(planes)) if set_mask[i]]
        set_orientations = [normal_to_orientation(np.array(p["normal"])) for p in set_planes]

        sets.append({
            "id": set_id,
            "plane_ids": [p["id"] for p in set_planes],
            "mean_orientation": compute_mean_orientation(set_orientations),
            "fisher_stats": compute_fisher_stats(set_orientations),
            "color": SET_COLORS[set_id % len(SET_COLORS)],
            "n_planes": len(set_planes),
        })

    return {
        "sets": sets,
        "labels": labels.tolist(),
        "n_sets": n_sets,
    }


def _find_optimal_k(normals: np.ndarray, min_k: int, max_k: int) -> int:
    """Find optimal number of clusters using silhouette score."""
    from sklearn.metrics import silhouette_score

    if len(normals) <= min_k:
        return min_k

    max_k = min(max_k, len(normals) - 1)
    if max_k < min_k:
        return min_k

    best_k = min_k
    best_score = -1

    for k in range(min_k, max_k + 1):
        kmeans = KMeans(n_clusters=k, n_init=10, max_iter=300, random_state=42)
        labels = kmeans.fit_predict(normals)

        if len(set(labels)) < 2:
            continue

        score = silhouette_score(normals, labels)
        if score > best_score:
            best_score = score
            best_k = k

    return best_k


def compute_spacing(planes: list, sets_result: dict) -> list:
    """
    Compute mean spacing between parallel planes within each set.
    Uses perpendicular distance between plane centroids projected
    onto the mean normal direction.

    Returns list of spacing values per set.
    """
    spacings = []

    for disc_set in sets_result["sets"]:
        set_planes = [p for p in planes if p["id"] in disc_set["plane_ids"]]

        if len(set_planes) < 2:
            spacings.append({"set_id": disc_set["id"], "mean_spacing": None, "spacings": []})
            continue

        # Mean normal direction
        mean_orient = disc_set["mean_orientation"]
        dip_rad = np.radians(mean_orient["dip"])
        dd_rad = np.radians(mean_orient["dip_direction"])
        mean_normal = np.array([
            -np.sin(dip_rad) * np.sin(dd_rad),
            -np.sin(dip_rad) * np.cos(dd_rad),
            np.cos(dip_rad),
        ])

        # Project centroids onto mean normal direction
        centroids = np.array([p["centroid"] for p in set_planes])
        projections = centroids @ mean_normal

        # Sort and compute spacings
        sorted_proj = np.sort(projections)
        diffs = np.diff(sorted_proj)
        diffs = diffs[diffs > 0.01]  # Filter out very small values

        spacings.append({
            "set_id": disc_set["id"],
            "mean_spacing": round(float(diffs.mean()), 3) if len(diffs) > 0 else None,
            "spacings": [round(float(d), 3) for d in diffs],
        })

    return spacings


# Predefined colors for discontinuity sets (hex)
SET_COLORS = [
    "#EF4444",  # Red — Set 1
    "#3B82F6",  # Blue — Set 2
    "#22C55E",  # Green — Set 3
    "#F59E0B",  # Amber — Set 4
    "#06B6D4",  # Cyan — Set 5
    "#D4AF37",  # Gold — Set 6
]
