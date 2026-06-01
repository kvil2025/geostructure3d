"""
synthetic.py — Generate synthetic point cloud data for testing
Creates a realistic rock face with 3 known joint sets.
"""
import numpy as np

try:
    import open3d as o3d
except ImportError:
    o3d = None


def generate_synthetic_outcrop(output_path: str, n_points: int = 50000):
    """
    Generate a synthetic rock face outcrop with 3 joint sets.

    The outcrop simulates a bench face with:
    - Set 1: Bedding planes (dip=30°, dip_dir=180°) — sub-horizontal layering
    - Set 2: Joint set (dip=75°, dip_dir=090°) — steep E-dipping joints
    - Set 3: Joint set (dip=60°, dip_dir=315°) — moderate NW-dipping joints
    - Background: Rock face surface with noise

    Parameters:
        output_path: path to save PLY file
        n_points: total number of points
    """
    all_points = []
    all_colors = []

    # Background rock face (70% of points)
    n_bg = int(n_points * 0.70)
    bg_points, bg_colors = _generate_rock_face(n_bg)
    all_points.append(bg_points)
    all_colors.append(bg_colors)

    # Set 1: Bedding planes — dip=30°, dip_dir=180° (S)
    n_set1 = int(n_points * 0.12)
    set1_points = _generate_plane_set(
        n_points=n_set1,
        dip=30, dip_dir=180,
        n_planes=4,
        spacing=1.5,
        extent=3.0,
        noise=0.02,
        center=np.array([5, 5, 3]),
    )
    set1_colors = np.tile([0.8, 0.6, 0.3], (len(set1_points), 1))  # Brown/tan
    all_points.append(set1_points)
    all_colors.append(set1_colors)

    # Set 2: Joints — dip=75°, dip_dir=090° (E)
    n_set2 = int(n_points * 0.10)
    set2_points = _generate_plane_set(
        n_points=n_set2,
        dip=75, dip_dir=90,
        n_planes=5,
        spacing=1.0,
        extent=2.5,
        noise=0.03,
        center=np.array([5, 5, 3]),
    )
    set2_colors = np.tile([0.5, 0.5, 0.7], (len(set2_points), 1))  # Bluish gray
    all_points.append(set2_points)
    all_colors.append(set2_colors)

    # Set 3: Joints — dip=60°, dip_dir=315° (NW)
    n_set3 = int(n_points * 0.08)
    set3_points = _generate_plane_set(
        n_points=n_set3,
        dip=60, dip_dir=315,
        n_planes=3,
        spacing=1.2,
        extent=2.0,
        noise=0.025,
        center=np.array([5, 5, 3]),
    )
    set3_colors = np.tile([0.6, 0.7, 0.5], (len(set3_points), 1))  # Greenish
    all_points.append(set3_points)
    all_colors.append(set3_colors)

    # Combine all
    points = np.vstack(all_points)
    colors = np.vstack(all_colors)

    # Add global noise
    colors += np.random.normal(0, 0.05, colors.shape)
    colors = np.clip(colors, 0, 1)

    # Save as PLY
    if o3d is not None:
        pcd = o3d.geometry.PointCloud()
        pcd.points = o3d.utility.Vector3dVector(points)
        pcd.colors = o3d.utility.Vector3dVector(colors)
        o3d.io.write_point_cloud(output_path, pcd)
    else:
        _write_ply_manual(output_path, points, colors)

    print(f"Generated synthetic outcrop: {len(points)} points → {output_path}")
    print(f"  Set 1: Bedding (dip=30°, dip_dir=180°) — {n_set1} pts")
    print(f"  Set 2: Joints  (dip=75°, dip_dir=090°) — {n_set2} pts")
    print(f"  Set 3: Joints  (dip=60°, dip_dir=315°) — {n_set3} pts")
    print(f"  Background: Rock face — {n_bg} pts")

    return output_path


def _generate_rock_face(n_points: int) -> tuple:
    """Generate a rough rock face surface with realistic texture."""
    # Main face as a tilted surface (roughly vertical, facing south)
    x = np.random.uniform(0, 10, n_points)
    z = np.random.uniform(0, 8, n_points)

    # Surface undulation (fractal-like roughness)
    y = (
        2.0  # Base offset
        + 0.3 * np.sin(x * 0.8) * np.cos(z * 0.6)  # Large-scale waviness
        + 0.1 * np.sin(x * 2.5 + z * 1.5)           # Medium-scale roughness
        + np.random.normal(0, 0.08, n_points)         # Small-scale noise
    )

    points = np.column_stack([x, y, z])

    # Rock colors (brownish-gray with variation)
    base_color = np.array([0.55, 0.50, 0.45])
    color_variation = np.random.normal(0, 0.08, (n_points, 3))
    colors = base_color + color_variation
    colors = np.clip(colors, 0, 1)

    return points, colors


def _generate_plane_set(
    n_points: int,
    dip: float,
    dip_dir: float,
    n_planes: int = 3,
    spacing: float = 1.0,
    extent: float = 2.0,
    noise: float = 0.02,
    center: np.ndarray = None,
) -> np.ndarray:
    """
    Generate a set of parallel planar discontinuities.

    Parameters:
        n_points: total points across all planes
        dip: dip angle in degrees
        dip_dir: dip direction in degrees
        n_planes: number of parallel planes
        spacing: distance between planes (meters)
        extent: radius of each plane (meters)
        noise: Gaussian noise added perpendicular to plane
        center: 3D center position

    Returns:
        np.ndarray (n_points, 3)
    """
    if center is None:
        center = np.array([5, 5, 3])

    # Compute normal vector from dip/dip_direction
    dip_rad = np.radians(dip)
    dd_rad = np.radians(dip_dir)

    # Normal pointing upward
    nz = np.cos(dip_rad)
    horiz = np.sin(dip_rad)
    nx = -horiz * np.sin(dd_rad)
    ny = -horiz * np.cos(dd_rad)
    normal = np.array([nx, ny, nz])
    normal = normal / np.linalg.norm(normal)

    # Create plane basis vectors
    if abs(normal[2]) < 0.9:
        ref = np.array([0, 0, 1])
    else:
        ref = np.array([1, 0, 0])

    u = np.cross(normal, ref)
    u = u / np.linalg.norm(u)
    v = np.cross(normal, u)
    v = v / np.linalg.norm(v)

    # Generate points
    pts_per_plane = n_points // n_planes
    all_pts = []

    for i in range(n_planes):
        offset = (i - n_planes / 2) * spacing

        # Random 2D coordinates on the plane
        u_coords = np.random.uniform(-extent, extent, pts_per_plane)
        v_coords = np.random.uniform(-extent, extent, pts_per_plane)

        # 3D points on the plane + offset + noise
        pts = (
            center
            + np.outer(u_coords, u)
            + np.outer(v_coords, v)
            + offset * normal
            + np.random.normal(0, noise, (pts_per_plane, 3))
        )

        all_pts.append(pts)

    return np.vstack(all_pts)


def _write_ply_manual(path: str, points: np.ndarray, colors: np.ndarray):
    """Write PLY file without Open3D."""
    n = len(points)
    header = f"""ply
format ascii 1.0
element vertex {n}
property float x
property float y
property float z
property uchar red
property uchar green
property uchar blue
end_header
"""
    with open(path, 'w') as f:
        f.write(header)
        for i in range(n):
            x, y, z = points[i]
            r, g, b = (colors[i] * 255).astype(int)
            f.write(f"{x:.4f} {y:.4f} {z:.4f} {r} {g} {b}\n")


if __name__ == "__main__":
    generate_synthetic_outcrop("data/synthetic.ply")
