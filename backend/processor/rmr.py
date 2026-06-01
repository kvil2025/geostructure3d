"""
rmr.py — Rock Mass Rating (RMR) and Q-System Calculator
Bieniawski (1989) and Barton et al. (1974)
"""


def compute_rmr(params: dict) -> dict:
    """
    Compute Rock Mass Rating (RMR) score.

    Parameters (dict):
        ucs: float — Uniaxial Compressive Strength (MPa) [manual input]
        rqd: float — Rock Quality Designation (%) [auto or manual]
        spacing: float — Mean discontinuity spacing (m) [from point cloud]
        persistence: float — Discontinuity persistence/length (m) [partial auto]
        aperture: float — Aperture/opening (mm) [manual]
        roughness: str — 'very_rough'|'rough'|'slightly_rough'|'smooth'|'slickensided' [partial auto]
        infilling: str — 'none'|'hard_lt5'|'hard_gt5'|'soft_lt5'|'soft_gt5' [manual]
        weathering: str — 'unweathered'|'slightly'|'moderately'|'highly'|'decomposed' [manual]
        groundwater: str — 'dry'|'damp'|'wet'|'dripping'|'flowing' [manual]
        orientation_adjustment: float — -12 to 0 [from point cloud orientations]

    Returns:
        dict with individual ratings, total RMR, class, and description
    """
    r1 = _rate_ucs(params.get("ucs", 100))
    r2 = _rate_rqd(params.get("rqd", 75))
    r3 = _rate_spacing(params.get("spacing", 0.3))
    r4 = _rate_condition(params)
    r5 = _rate_groundwater(params.get("groundwater", "dry"))
    r6 = params.get("orientation_adjustment", 0)

    total = r1 + r2 + r3 + r4 + r5 + r6
    total = max(0, min(100, total))

    rock_class, description = _classify_rmr(total)

    return {
        "ratings": {
            "R1_ucs": r1,
            "R2_rqd": r2,
            "R3_spacing": r3,
            "R4_condition": r4,
            "R5_groundwater": r5,
            "R6_orientation": r6,
        },
        "total": round(total, 1),
        "class": rock_class,
        "description": description,
        "color": _rmr_color(rock_class),
    }


def compute_q_system(params: dict) -> dict:
    """
    Compute Q-System (Barton et al., 1974).

    Q = (RQD/Jn) × (Jr/Ja) × (Jw/SRF)

    Parameters (dict):
        rqd: float — Rock Quality Designation (%) [auto]
        jn: float — Joint Set Number [auto from clustering]
        jr: float — Joint Roughness Number [partial auto]
        ja: float — Joint Alteration Number [manual]
        jw: float — Joint Water Reduction Factor [manual]
        srf: float — Stress Reduction Factor [manual]

    Returns:
        dict with Q value, category, and support recommendations
    """
    rqd = max(params.get("rqd", 75), 10)  # Minimum RQD = 10 for Q-system
    jn = max(params.get("jn", 6), 0.5)
    jr = max(params.get("jr", 1.5), 0.5)
    ja = max(params.get("ja", 1), 0.75)
    jw = max(params.get("jw", 1), 0.05)
    srf = max(params.get("srf", 1), 0.5)

    q = (rqd / jn) * (jr / ja) * (jw / srf)

    category = _classify_q(q)

    return {
        "Q": round(q, 3),
        "category": category,
        "components": {
            "RQD": rqd,
            "Jn": jn,
            "Jr": jr,
            "Ja": ja,
            "Jw": jw,
            "SRF": srf,
        },
        "ratios": {
            "RQD_Jn": round(rqd / jn, 2),
            "Jr_Ja": round(jr / ja, 2),
            "Jw_SRF": round(jw / srf, 2),
        },
    }


def auto_rmr_from_analysis(planes: list, sets_result: dict, spacings: list) -> dict:
    """
    Auto-fill RMR parameters that can be derived from point cloud analysis.
    User needs to provide remaining parameters manually.

    Returns dict with auto-filled + default values.
    """
    # R2: RQD estimation from volumetric joint count (Jv)
    # RQD ≈ 115 - 3.3 × Jv  (Palmström, 2005)
    n_sets = sets_result.get("n_sets", 3)
    mean_spacings = [s["mean_spacing"] for s in spacings if s["mean_spacing"] is not None]

    if mean_spacings:
        avg_spacing = sum(mean_spacings) / len(mean_spacings)
        # Jv = sum of (1/spacing) for each set
        jv = sum(1.0 / s["mean_spacing"] for s in spacings if s["mean_spacing"] and s["mean_spacing"] > 0)
        rqd = max(10, min(100, 115 - 3.3 * jv))
    else:
        avg_spacing = 0.3
        rqd = 75
        jv = 10

    # R3: Spacing (use minimum mean spacing)
    spacing = min(mean_spacings) if mean_spacings else 0.3

    # R6: Orientation adjustment (simplified)
    orientation_adjustment = -5  # Default moderate adjustment

    # Jn from number of sets
    jn_map = {1: 2, 2: 4, 3: 9, 4: 15, 5: 15, 6: 20}
    jn = jn_map.get(n_sets, 9)

    return {
        "auto_filled": {
            "rqd": round(rqd, 1),
            "spacing": round(spacing, 3),
            "orientation_adjustment": orientation_adjustment,
            "jn": jn,
            "n_sets": n_sets,
            "jv": round(jv, 1),
        },
        "manual_required": {
            "ucs": {"default": 100, "unit": "MPa", "description": "Uniaxial Compressive Strength"},
            "persistence": {"default": 3, "unit": "m", "description": "Joint persistence/trace length"},
            "aperture": {"default": 1, "unit": "mm", "description": "Joint aperture/opening"},
            "roughness": {"default": "rough", "options": ["very_rough", "rough", "slightly_rough", "smooth", "slickensided"]},
            "infilling": {"default": "none", "options": ["none", "hard_lt5", "hard_gt5", "soft_lt5", "soft_gt5"]},
            "weathering": {"default": "slightly", "options": ["unweathered", "slightly", "moderately", "highly", "decomposed"]},
            "groundwater": {"default": "dry", "options": ["dry", "damp", "wet", "dripping", "flowing"]},
            "jr": {"default": 1.5, "description": "Joint Roughness Number"},
            "ja": {"default": 1, "description": "Joint Alteration Number"},
            "jw": {"default": 1, "description": "Joint Water Reduction"},
            "srf": {"default": 1, "description": "Stress Reduction Factor"},
        },
    }


# === Rating Functions ===

def _rate_ucs(ucs: float) -> int:
    """R1: UCS rating (0-15)"""
    if ucs > 250: return 15
    if ucs > 100: return 12
    if ucs > 50: return 7
    if ucs > 25: return 4
    if ucs > 5: return 2
    if ucs > 1: return 1
    return 0


def _rate_rqd(rqd: float) -> int:
    """R2: RQD rating (3-20)"""
    if rqd > 90: return 20
    if rqd > 75: return 17
    if rqd > 50: return 13
    if rqd > 25: return 8
    return 3


def _rate_spacing(spacing: float) -> int:
    """R3: Spacing rating (5-20)"""
    if spacing > 2.0: return 20
    if spacing > 0.6: return 15
    if spacing > 0.2: return 10
    if spacing > 0.06: return 8
    return 5


def _rate_condition(params: dict) -> int:
    """R4: Condition of discontinuities rating (0-30)"""
    score = 0

    # Persistence
    persistence = params.get("persistence", 3)
    if persistence < 1: score += 6
    elif persistence < 3: score += 4
    elif persistence < 10: score += 2
    elif persistence < 20: score += 1
    else: score += 0

    # Aperture
    aperture = params.get("aperture", 1)
    if aperture == 0: score += 6
    elif aperture < 0.1: score += 5
    elif aperture < 1: score += 4
    elif aperture < 5: score += 1
    else: score += 0

    # Roughness
    roughness = params.get("roughness", "rough")
    roughness_scores = {
        "very_rough": 6, "rough": 5, "slightly_rough": 3, "smooth": 1, "slickensided": 0
    }
    score += roughness_scores.get(roughness, 3)

    # Infilling
    infilling = params.get("infilling", "none")
    infilling_scores = {
        "none": 6, "hard_lt5": 4, "hard_gt5": 2, "soft_lt5": 2, "soft_gt5": 0
    }
    score += infilling_scores.get(infilling, 4)

    # Weathering
    weathering = params.get("weathering", "slightly")
    weathering_scores = {
        "unweathered": 6, "slightly": 5, "moderately": 3, "highly": 1, "decomposed": 0
    }
    score += weathering_scores.get(weathering, 3)

    return min(30, score)


def _rate_groundwater(condition: str) -> int:
    """R5: Groundwater rating (0-15)"""
    scores = {"dry": 15, "damp": 10, "wet": 7, "dripping": 4, "flowing": 0}
    return scores.get(condition, 10)


def _classify_rmr(total: float) -> tuple:
    """Classify RMR total into class and description."""
    if total > 80: return ("I", "Very Good Rock")
    if total > 60: return ("II", "Good Rock")
    if total > 40: return ("III", "Fair Rock")
    if total > 20: return ("IV", "Poor Rock")
    return ("V", "Very Poor Rock")


def _rmr_color(rock_class: str) -> str:
    """Get color for RMR class visualization."""
    colors = {
        "I": "#22C55E",    # Green
        "II": "#84CC16",   # Lime
        "III": "#F59E0B",  # Amber
        "IV": "#EF4444",   # Red
        "V": "#991B1B",    # Dark red
    }
    return colors.get(rock_class, "#888888")


def _classify_q(q: float) -> str:
    """Classify Q value into category."""
    if q > 400: return "Exceptionally Good"
    if q > 100: return "Extremely Good"
    if q > 40: return "Very Good"
    if q > 10: return "Good"
    if q > 4: return "Fair"
    if q > 1: return "Poor"
    if q > 0.1: return "Very Poor"
    if q > 0.01: return "Extremely Poor"
    return "Exceptionally Poor"
