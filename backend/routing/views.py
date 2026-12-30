from datetime import datetime

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .services import get_routes, RoutingServiceError

from weather.checkpoints import generate_checkpoints
from weather.processor import enrich_checkpoints_with_weather
from weather.services import (
    WeatherServiceError,
    get_checkpoint_forecast,
)

from risk.scoring import recommend_routes
from risk.services import classify_weather


@api_view(["POST"])
def calculate_routes(request):
    origin = request.data.get("origin")
    destination = request.data.get("destination")
    departure_time = request.data.get("departure_time")
    load_weight = request.data.get("load_weight")

    if not all([
        origin,
        destination,
        departure_time,
        load_weight is not None,
    ]):
        return Response(
            {
                "error": (
                    "Origin, destination, departure_time "
                    "and load_weight are required."
                )
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        weight = float(load_weight)

        if weight <= 0:
            raise ValueError

        datetime.fromisoformat(departure_time)

    except (ValueError, TypeError):
        return Response(
            {"error": "Invalid load weight or departure time."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        routes = get_routes(origin, destination)

        return Response({
            "origin": origin,
            "destination": destination,
            "departure_time": departure_time,
            "load_weight": weight,
            "requested_routes": 3,
            "available_routes": len(routes),
            "routes": routes,
        })

    except RoutingServiceError as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_502_BAD_GATEWAY,
        )


@api_view(["POST"])
def analyze_routes(request):
    origin = request.data.get("origin")
    destination = request.data.get("destination")
    departure_time = request.data.get("departure_time")
    load_weight = request.data.get("load_weight")
    interval_miles = request.data.get("interval_miles", 25)

    if not all([
        origin,
        destination,
        departure_time,
        load_weight is not None,
    ]):
        return Response(
            {
                "error": (
                    "Origin, destination, departure_time "
                    "and load_weight are required."
                )
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        weight = float(load_weight)
        interval = int(interval_miles)

        if weight <= 0:
            raise ValueError("Load weight must be positive.")

        if interval not in (10, 25, 50):
            raise ValueError(
                "Interval must be 10, 25 or 50 miles."
            )

        datetime.fromisoformat(departure_time)

    except (ValueError, TypeError):
        return Response(
            {
                "error": (
                    "Invalid load weight, departure time "
                    "or checkpoint interval."
                )
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        routes = get_routes(origin, destination)

        analyzed_routes = []

        for route in routes:
            geometry_with_distance = {
                **route["geometry"],
                "route_distance_miles": route["distance_miles"],
            }

            checkpoints = generate_checkpoints(
                geometry=geometry_with_distance,
                interval_miles=interval,
                departure_time=departure_time,
                duration_minutes=route["duration_minutes"],
            )

            enriched_checkpoints = enrich_checkpoints_with_weather(
                checkpoints=checkpoints,
                load_weight=weight,
            )

            analyzed_routes.append({
                **route,
                "checkpoints": enriched_checkpoints,
            })

        analyzed_routes = recommend_routes(analyzed_routes)

        return Response({
            "origin": origin,
            "destination": destination,
            "departure_time": departure_time,
            "load_weight": weight,
            "interval_miles": interval,
            "requested_routes": 3,
            "available_routes": len(analyzed_routes),
            "routes": analyzed_routes,
        })

    except RoutingServiceError as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    except WeatherServiceError as exc:
        return Response(
            {"error": f"Weather analysis failed: {exc}"},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    except ValueError as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_400_BAD_REQUEST,
        )


@api_view(["POST"])
def route_forecast(request):
    checkpoints = request.data.get("checkpoints")
    departure_time = request.data.get("departure_time")
    load_weight = request.data.get("load_weight")

    if not all([
        isinstance(checkpoints, list) and checkpoints,
        departure_time,
        load_weight is not None,
    ]):
        return Response(
            {
                "error": (
                    "Checkpoints, departure_time and "
                    "load_weight are required."
                )
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        weight = float(load_weight)

        if weight <= 0:
            raise ValueError

        datetime.fromisoformat(departure_time)

        forecast_results = []

        for checkpoint in checkpoints:
            latitude = float(checkpoint["latitude"])
            longitude = float(checkpoint["longitude"])

            forecast_data = get_checkpoint_forecast(
                latitude=latitude,
                longitude=longitude,
                start_time=departure_time,
            )

            hourly_forecast = []

            for item in forecast_data["forecast"]:
                risk = classify_weather(
                    wind_mph=item["wind_mph"],
                    rain_in_hr=item["rain_in_hr"],
                    snow_in_hr=item["snow_in_hr"],
                    load_weight=weight,
                )

                hourly_forecast.append({
                    **item,
                    "risk": risk,
                })

            forecast_results.append({
                "checkpoint_id": checkpoint.get("checkpoint_id"),
                "latitude": latitude,
                "longitude": longitude,
                "timezone": forecast_data["timezone"],
                "forecast": hourly_forecast,
            })

        return Response({
            "departure_time": departure_time,
            "load_weight": weight,
            "forecast_hours": 48,
            "checkpoints": forecast_results,
        })

    except (ValueError, TypeError, KeyError):
        return Response(
            {
                "error": (
                    "Invalid checkpoint coordinates or load weight."
                )
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    except WeatherServiceError as exc:
        return Response(
            {"error": f"Weather forecast failed: {exc}"},
            status=status.HTTP_502_BAD_GATEWAY,
        )
