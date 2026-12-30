RISK_SCORES = {
    "low": 1,
    "moderate": 2,
    "high": 3,
    "severe": 4,
    "no_travel": 5,
}


def score_route(route):
    checkpoints = route.get("checkpoints", [])

    if not checkpoints:
        raise ValueError("Route has no weather checkpoints.")

    severe_miles = 0.0
    no_travel_miles = 0.0
    high_miles = 0.0
    weighted_risk = 0.0
    total_sampled_miles = 0.0

    previous_distance = 0.0

    for checkpoint in checkpoints:
        current_distance = float(checkpoint["distance_miles"])
        segment_miles = max(
            0.0,
            current_distance - previous_distance,
        )

        risk = checkpoint["risk"]["overall_risk"]
        risk_score = RISK_SCORES[risk]

        if risk == "no_travel":
            no_travel_miles += segment_miles
        elif risk == "severe":
            severe_miles += segment_miles
        elif risk == "high":
            high_miles += segment_miles

        weighted_risk += risk_score * segment_miles
        total_sampled_miles += segment_miles

        previous_distance = current_distance

    average_risk = (
        weighted_risk / total_sampled_miles
        if total_sampled_miles else 0
    )

    return {
        **route,
        "risk_summary": {
            "no_travel_miles": round(no_travel_miles, 2),
            "severe_miles": round(severe_miles, 2),
            "high_miles": round(high_miles, 2),
            "average_risk": round(average_risk, 2),
        },
    }


def recommend_routes(routes):
    scored_routes = [
        score_route(route) for route in routes
    ]

    scored_routes.sort(
        key=lambda route: (
            # Safety gate: prefer routes without No Travel sections.
            route["risk_summary"]["no_travel_miles"] > 0,

            # Assessment's exact recommendation priorities.
            route["risk_summary"]["severe_miles"],
            route["risk_summary"]["high_miles"],
            route["risk_summary"]["average_risk"],
            route["duration_minutes"],
        )
    )

    for index, route in enumerate(scored_routes):
        route["recommendation_rank"] = index + 1
        route["recommended"] = index == 0

    return scored_routes
