"""
stereonet.py — Stereographic Projection Mathematics
Generates data for Schmidt (Equal-Area) stereonet visualization.
"""
import numpy as np
from .orientation import orientation_to_pole


def generate_stereonet_data(planes: list, sets_result: dict) -> dict:
    """
    Generate all data needed for stereonet visualization.

    Parameters:
        planes: list of plane dicts with orientations
        sets_result: classification result with set assignments

    Returns:
        dict with poles, great_circles, contour_data, and set_info
    """
    orientations = []
    for p in planes:
        from .orientation import normal_to_orientation
        orient = normal_to_orientation(np.array(p["normal"]))
        orient["plane_id"] = p["id"]
        orient["set_id"] = sets_result["labels"][p["id"]] if p["id"] < len(sets_result["labels"]) else 0
        orientations.append(orient)

    # Generate poles (lower hemisphere projection)
    poles = []
    for o in orientations:
        x, y = schmidt_project_pole(o["dip"], o["dip_direction"])
        set_info = next(
            (s for s in sets_result["sets"] if o["set_id"] == s["id"]),
            sets_result["sets"][0] if sets_result["sets"] else {"color": "#888"}
        )
        poles.append({
            "x": round(float(x), 4),
            "y": round(float(y), 4),
            "dip": o["dip"],
            "dip_direction": o["dip_direction"],
            "strike": o["strike"],
            "plane_id": o["plane_id"],
            "set_id": o["set_id"],
            "color": set_info["color"],
        })

    # Generate great circles for mean orientations of each set
    great_circles = []
    for s in sets_result["sets"]:
        mean = s["mean_orientation"]
        gc_points = generate_great_circle(mean["dip"], mean["dip_direction"])
        great_circles.append({
            "set_id": s["id"],
            "color": s["color"],
            "points": gc_points,
            "mean_dip": mean["dip"],
            "mean_dip_direction": mean["dip_direction"],
            "mean_strike": mean["strike"],
        })

    # Generate density contour data
    if len(orientations) >= 3:
        contour_data = compute_pole_density(orientations)
    else:
        contour_data = None

    return {
        "poles": poles,
        "great_circles": great_circles,
        "contour_data": contour_data,
        "n_poles": len(poles),
    }


def schmidt_project_pole(dip: float, dip_direction: float) -> tuple:
    """
    Project a pole (normal to plane) onto Schmidt (equal-area) stereonet.
    Lower hemisphere projection.

    Pole trend = dip_direction + 180°
    Pole plunge = 90° - dip

    Returns (x, y) in range [-1, 1]
    """
    # Pole coordinates
    trend = np.radians((dip_direction + 180.0) % 360.0)
    plunge = np.radians(90.0 - dip)

    # Lambert equal-area projection
    # r = sqrt(2) * sin((90° - plunge) / 2) = sqrt(2) * cos(plunge/2 + 45°)
    # Simplified: r = sqrt(2) * sin(theta/2) where theta = 90° - plunge = dip
    r = np.sqrt(2) * np.sin(np.radians(dip) / 2)

    # Project to x, y (North at top, East at right)
    x = r * np.sin(trend)
    y = r * np.cos(trend)

    return (x, y)


def generate_great_circle(dip: float, dip_direction: float, n_points: int = 72) -> list:
    """
    Generate points along a great circle on Schmidt projection.

    Parameters:
        dip: dip angle in degrees
        dip_direction: dip direction in degrees
        n_points: number of points along the arc

    Returns:
        list of [x, y] coordinates
    """
    strike_rad = np.radians((dip_direction - 90.0) % 360.0)
    dip_rad = np.radians(dip)

    points = []
    for i in range(n_points + 1):
        # Parameter along the great circle (from -90° to +90°)
        t = np.radians(-90.0 + 180.0 * i / n_points)

        # Point on the plane (in strike-dip coordinate system)
        # Rotate around strike direction
        x_local = np.cos(t)
        y_local = np.sin(t) * np.cos(dip_rad)
        z_local = np.sin(t) * np.sin(dip_rad)

        # Only lower hemisphere
        if z_local < 0:
            x_local = -x_local
            y_local = -y_local
            z_local = -z_local

        # Rotate to geographic coordinates
        cos_s = np.cos(strike_rad)
        sin_s = np.sin(strike_rad)
        x_geo = x_local * sin_s + y_local * cos_s
        y_geo = x_local * cos_s - y_local * sin_s

        # Lambert equal-area projection
        r_denom = 1.0 + z_local
        if r_denom < 1e-10:
            continue
        r = np.sqrt(2.0 / r_denom)
        px = r * x_geo
        py = r * y_geo

        # Clip to unit circle
        if px**2 + py**2 <= 1.01:
            points.append([round(float(px), 4), round(float(py), 4)])

    return points


def compute_pole_density(orientations: list, grid_size: int = 50) -> dict:
    """
    Compute pole density using counting circle method (1% area).
    Returns grid data for contour plotting.
    """
    # Project all poles
    poles_xy = []
    for o in orientations:
        x, y = schmidt_project_pole(o["dip"], o["dip_direction"])
        poles_xy.append([x, y])
    poles_xy = np.array(poles_xy)

    # Create grid over the stereonet
    x_grid = np.linspace(-1, 1, grid_size)
    y_grid = np.linspace(-1, 1, grid_size)

    # Counting circle radius (1% of hemisphere area)
    counting_radius = np.sqrt(0.01)

    density = np.zeros((grid_size, grid_size))

    for i, x in enumerate(x_grid):
        for j, y in enumerate(y_grid):
            if x**2 + y**2 > 1.0:
                density[j, i] = float('nan')
                continue

            # Count poles within counting radius
            dists = np.sqrt((poles_xy[:, 0] - x)**2 + (poles_xy[:, 1] - y)**2)
            count = np.sum(dists <= counting_radius)
            density[j, i] = count / len(poles_xy) * 100  # Percentage

    return {
        "grid_x": x_grid.tolist(),
        "grid_y": y_grid.tolist(),
        "density": [[round(v, 2) if not np.isnan(v) else None for v in row] for row in density],
        "max_density": round(float(np.nanmax(density)), 2),
    }
