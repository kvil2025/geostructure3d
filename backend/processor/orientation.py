"""
orientation.py — Geological Orientation Calculations
Converts normal vectors to geological convention: Dip, Dip Direction, Strike
"""
import numpy as np


def normal_to_orientation(normal: np.ndarray) -> dict:
    """
    Convert a plane normal vector [nx, ny, nz] to geological orientation.

    Convention:
    - X = East, Y = North, Z = Up
    - Dip: angle from horizontal (0°=horizontal, 90°=vertical)
    - Dip Direction: azimuth of maximum dip (0-360°, clockwise from North)
    - Strike: direction perpendicular to dip direction (Right-Hand Rule: strike = dip_dir - 90°)

    Parameters:
        normal: np.ndarray shape (3,) — unit normal vector of the plane

    Returns:
        dict with dip, dip_direction, strike (all in degrees)
    """
    nx, ny, nz = normal

    # Ensure normal points upward (geological convention: lower hemisphere)
    if nz < 0:
        nx, ny, nz = -nx, -ny, -nz

    # Dip angle: angle between normal and vertical (Z-axis)
    # dip = 90° - angle_from_vertical = arccos(|nz|) when normal is unit
    norm_length = np.sqrt(nx**2 + ny**2 + nz**2)
    if norm_length < 1e-10:
        return {"dip": 0.0, "dip_direction": 0.0, "strike": 0.0}

    nx /= norm_length
    ny /= norm_length
    nz /= norm_length

    dip = np.degrees(np.arccos(np.clip(abs(nz), 0, 1)))

    # Dip direction: azimuth where the plane dips most steeply
    # This is the direction of the horizontal projection of the normal (pointing downhill)
    # For a normal pointing up, the dip direction is opposite to the horizontal component
    horiz_length = np.sqrt(nx**2 + ny**2)

    if horiz_length < 1e-10:
        # Horizontal plane — dip direction is undefined
        dip_direction = 0.0
    else:
        # atan2(east, north) gives azimuth from North, clockwise
        # Dip direction is OPPOSITE to the horizontal normal projection
        dip_direction = np.degrees(np.arctan2(-nx, -ny))
        if dip_direction < 0:
            dip_direction += 360.0

    # Strike = Dip Direction - 90° (Right-Hand Rule)
    strike = (dip_direction - 90.0) % 360.0

    return {
        "dip": round(float(dip), 1),
        "dip_direction": round(float(dip_direction), 1),
        "strike": round(float(strike), 1),
    }


def normals_to_orientations(normals: np.ndarray) -> list:
    """
    Convert array of normal vectors to list of orientations.

    Parameters:
        normals: np.ndarray shape (N, 3)

    Returns:
        list of dicts with dip, dip_direction, strike
    """
    return [normal_to_orientation(n) for n in normals]


def orientation_to_pole(dip: float, dip_direction: float) -> tuple:
    """
    Convert geological orientation to pole coordinates for stereonet.

    Pole = normal to the plane projected onto lower hemisphere.
    Returns (trend, plunge) of the pole.

    - Trend: azimuth of the pole (dip_direction + 180° mod 360°)
    - Plunge: 90° - dip
    """
    trend = (dip_direction + 180.0) % 360.0
    plunge = 90.0 - dip
    return (round(float(trend), 1), round(float(plunge), 1))


def orientations_to_poles(orientations: list) -> list:
    """Convert list of orientations to pole coordinates."""
    return [
        orientation_to_pole(o["dip"], o["dip_direction"])
        for o in orientations
    ]


def compute_mean_orientation(orientations: list) -> dict:
    """
    Compute the mean orientation of a set of planes using vector mean of normals.
    Handles the circular nature of azimuthal data.
    """
    if not orientations:
        return {"dip": 0.0, "dip_direction": 0.0, "strike": 0.0}

    # Convert orientations back to unit normals
    normals = []
    for o in orientations:
        dip_rad = np.radians(o["dip"])
        dd_rad = np.radians(o["dip_direction"])

        # Normal pointing upward
        nz = np.cos(dip_rad)
        horiz = np.sin(dip_rad)
        # Dip direction points downhill, normal points opposite
        nx = -horiz * np.sin(dd_rad)
        ny = -horiz * np.cos(dd_rad)
        normals.append([nx, ny, nz])

    normals = np.array(normals)
    mean_normal = normals.mean(axis=0)
    norm = np.linalg.norm(mean_normal)
    if norm < 1e-10:
        return {"dip": 0.0, "dip_direction": 0.0, "strike": 0.0}

    mean_normal /= norm
    return normal_to_orientation(mean_normal)


def compute_fisher_stats(orientations: list) -> dict:
    """
    Compute Fisher statistics for a set of orientations.
    Returns: mean orientation, kappa (concentration), R (resultant length),
    and angular dispersion.
    """
    if len(orientations) < 2:
        return {
            "mean": orientations[0] if orientations else {"dip": 0, "dip_direction": 0, "strike": 0},
            "kappa": float('inf'),
            "R": 1.0,
            "angular_dispersion": 0.0,
            "n": len(orientations),
        }

    # Convert to unit normals
    normals = []
    for o in orientations:
        dip_rad = np.radians(o["dip"])
        dd_rad = np.radians(o["dip_direction"])
        nz = np.cos(dip_rad)
        horiz = np.sin(dip_rad)
        nx = -horiz * np.sin(dd_rad)
        ny = -horiz * np.cos(dd_rad)
        normals.append([nx, ny, nz])

    normals = np.array(normals)
    N = len(normals)

    # Resultant vector
    R_vec = normals.sum(axis=0)
    R = np.linalg.norm(R_vec)

    # Normalized resultant length
    R_bar = R / N

    # Fisher's kappa (concentration parameter)
    if R_bar >= 1.0:
        kappa = float('inf')
    elif R_bar <= 0:
        kappa = 0.0
    else:
        kappa = (N - 1) / (N - R)

    # Angular dispersion (degrees)
    if kappa > 0 and kappa != float('inf'):
        angular_disp = np.degrees(np.sqrt(1.0 / kappa))
    else:
        angular_disp = 0.0

    mean = compute_mean_orientation(orientations)

    return {
        "mean": mean,
        "kappa": round(float(kappa), 2) if kappa != float('inf') else 9999.0,
        "R": round(float(R_bar), 4),
        "angular_dispersion": round(float(angular_disp), 1),
        "n": N,
    }
