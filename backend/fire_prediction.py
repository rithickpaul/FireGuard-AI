def estimate_risk(c):
    """
    Transparent heuristic score (0-100), not a trained or validated ML model.
    Inputs are normalized environmental conditions.
    """
    temp = max(0, min(1, (c["temperature_c"] - 10) / 35))
    humidity = 1 - c["humidity_pct"] / 100
    wind = min(1, c["wind_kmh"] / 60)
    dryness = c["dryness"]
    vegetation = c["vegetation"]

    score = 100 * (
        0.22 * temp +
        0.24 * humidity +
        0.18 * wind +
        0.24 * dryness +
        0.12 * vegetation
    )
    score = round(max(0, min(100, score)), 1)
    if score >= 70:
        level, color = "Extreme", "red"
    elif score >= 50:
        level, color = "High", "orange"
    elif score >= 30:
        level, color = "Moderate", "yellow"
    else:
        level, color = "Low", "green"

    drivers = sorted([
        ("High temperature", temp * 0.22),
        ("Low humidity", humidity * 0.24),
        ("Strong wind", wind * 0.18),
        ("Fuel dryness", dryness * 0.24),
        ("Dense vegetation", vegetation * 0.12),
    ], key=lambda x: x[1], reverse=True)

    return {
        "risk_score": score,
        "risk_level": level,
        "color": color,
        "main_drivers": [name for name, value in drivers[:3]]
    }
