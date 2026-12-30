import os

import requests
from dotenv import load_dotenv

load_dotenv()

MAPBOX_BASE_URL = "https://api.mapbox.com"
ORS_BASE_URL = "https://api.heigit.org/openrouteservice"


class RoutingServiceError(Exception):
    """Raised when geocoding or route retrieval fails."""


def geocode_location(location):
    token = os.getenv("MAPBOX_ACCESS_TOKEN")

    if not token:
        raise RoutingServiceError(
            "Mapbox access token is not configured."
        )

    try:
        response = requests.get(
            f"{MAPBOX_BASE_URL}/search/geocode/v6/forward",
            params={
                "q": location,
                "access_token": token,
                "limit": 1,
            },
            timeout=15,
        )
        response.raise_for_status()

    except requests.RequestException as exc:
        raise RoutingServiceError(
            f"Geocoding request failed: {exc}"
        ) from exc

    features = response.json().get("features", [])

    if not features:
        raise RoutingServiceError(
            f"Location not found: {location}"
        )

    return features[0]["geometry"]["coordinates"]


def get_routes(origin, destination):
    mapbox_token = os.getenv("MAPBOX_ACCESS_TOKEN")
    ors_key = os.getenv("OPENROUTESERVICE_API_KEY")

    if not mapbox_token:
        raise RoutingServiceError(
            "Mapbox access token is not configured."
        )

    origin_coords = geocode_location(origin)
    destination_coords = geocode_location(destination)

    coordinates = (
        f"{origin_coords[0]},{origin_coords[1]};"
        f"{destination_coords[0]},{destination_coords[1]}"
    )

    routes = []

    # Step 1: Get route options from Mapbox.
    try:
        response = requests.get(
            f"{MAPBOX_BASE_URL}/directions/v5/"
            f"mapbox/driving/{coordinates}",
            params={
                "access_token": mapbox_token,
                "alternatives": "true",
                "overview": "full",
                "geometries": "geojson",
                "steps": "false",
                "continue_straight": "false",
            },
            timeout=25,
        )
        response.raise_for_status()

        data = response.json()

    except (requests.RequestException, ValueError) as exc:
        raise RoutingServiceError(
            f"Mapbox directions request failed: {exc}"
        ) from exc

    if data.get("code") != "Ok":
        raise RoutingServiceError(
            data.get(
                "message",
                "Unable to calculate Mapbox routes."
            )
        )

    for route in data.get("routes", [])[:3]:
        routes.append({
            "route_id": f"route_{len(routes) + 1}",
            "distance_miles": round(
                route["distance"] / 1609.344, 2
            ),
            "duration_minutes": round(
                route["duration"] / 60, 2
            ),
            "geometry": route["geometry"],
        })

    # Step 2: Get an additional route from ORS if needed.
    if len(routes) < 3:
        if not ors_key:
            raise RoutingServiceError(
                "OpenRouteService API key is not configured. "
                "Unable to retrieve three route options."
            )

        try:
            ors_response = requests.get(
                f"{ORS_BASE_URL}/v2/directions/driving-car",
                params={
                    "api_key": ors_key,
                    "start": (
                        f"{origin_coords[0]},{origin_coords[1]}"
                    ),
                    "end": (
                        f"{destination_coords[0]},"
                        f"{destination_coords[1]}"
                    ),
                },
                timeout=30,
            )
            ors_response.raise_for_status()

            ors_data = ors_response.json()

        except (requests.RequestException, ValueError) as exc:
            raise RoutingServiceError(
                f"OpenRouteService request failed: {exc}"
            ) from exc

        features = ors_data.get("features", [])

        if not features:
            raise RoutingServiceError(
                "OpenRouteService did not return a route."
            )

        feature = features[0]
        summary = feature["properties"]["summary"]
        geometry = feature["geometry"]

        # Do not add an exact duplicate geometry.
        is_duplicate = any(
            existing["geometry"] == geometry
            for existing in routes
        )

        if not is_duplicate:
            routes.append({
                "route_id": f"route_{len(routes) + 1}",
                "distance_miles": round(
                    summary["distance"] / 1609.344, 2
                ),
                "duration_minutes": round(
                    summary["duration"] / 60, 2
                ),
                "geometry": geometry,
            })

    if len(routes) < 3:
        raise RoutingServiceError(
            f"Only {len(routes)} distinct route options "
            "were returned. Three routes are required."
        )

    return routes[:3]
