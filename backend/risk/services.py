def classify_weather(wind_mph, rain_in_hr, snow_in_hr, load_weight):
    """
    Classify weather risk using the assessment thresholds
    and apply truck cargo-weight rules.
    """

    # Wind risk
    if wind_mph < 25:
        wind_risk = "low"
    elif wind_mph < 35:
        wind_risk = "moderate"
    elif wind_mph < 45:
        wind_risk = "high"
    elif wind_mph < 55:
        wind_risk = "severe"
    else:
        wind_risk = "no_travel"

    # Rain risk
    if rain_in_hr < 0.10:
        rain_risk = "low"
    elif rain_in_hr < 0.25:
        rain_risk = "moderate"
    elif rain_in_hr < 0.50:
        rain_risk = "high"
    elif rain_in_hr <= 1.00:
        rain_risk = "severe"
    else:
        rain_risk = "no_travel"

    # Snow risk
    if snow_in_hr < 0.5:
        snow_risk = "low"
    elif snow_in_hr < 1.0:
        snow_risk = "moderate"
    elif snow_in_hr < 2.0:
        snow_risk = "high"
    elif snow_in_hr <= 3.0:
        snow_risk = "severe"
    else:
        snow_risk = "no_travel"

    # Apply truck cargo-weight rules to wind risk.
    if wind_mph >= 55:
        wind_risk = "no_travel"

    elif wind_mph >= 45 and load_weight > 30000:
        wind_risk = "no_travel"

    elif wind_mph >= 35 and load_weight > 40000:
        wind_risk = "severe"

    # Determine the highest overall risk.
    risk_order = {
        "low": 1,
        "moderate": 2,
        "high": 3,
        "severe": 4,
        "no_travel": 5,
    }

    overall_risk = max(
        [wind_risk, rain_risk, snow_risk],
        key=lambda risk: risk_order[risk],
    )

    return {
        "wind_risk": wind_risk,
        "rain_risk": rain_risk,
        "snow_risk": snow_risk,
        "overall_risk": overall_risk,
    }
