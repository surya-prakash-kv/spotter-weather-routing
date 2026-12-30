
import math
from datetime import datetime, timedelta


EARTH_RADIUS_MILES = 3958.7613


def haversine_miles(point_a, point_b):
    lon1, lat1 = map(math.radians, point_a)
    lon2, lat2 = map(math.radians, point_b)

    dlon = lon2 - lon1
    dlat = lat2 - lat1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * EARTH_RADIUS_MILES * math.asin(
        math.sqrt(a)
    )


def interpolate_point(start, end, fraction):
    return [
        start[0] + (end[0] - start[0]) * fraction,
        start[1] + (end[1] - start[1]) * fraction,
    ]


def generate_checkpoints(
    geometry,
    interval_miles,
    departure_time,
    duration_minutes,
):
    if interval_miles not in (10, 25, 50):
        raise ValueError("Interval must be 10, 25 or 50 miles.")

    coordinates = geometry.get("coordinates", [])

    if len(coordinates) < 2:
        raise ValueError("Route geometry is invalid.")

    departure = datetime.fromisoformat(departure_time)

    segments = []
    cumulative = [0.0]
    total_distance = 0.0

    for start, end in zip(coordinates, coordinates[1:]):
        distance = haversine_miles(start, end)
        segments.append(distance)
        total_distance += distance
        cumulative.append(total_distance)

        route_distance = geometry.get("route_distance_miles")

    if route_distance is not None:
        scale = float(route_distance) / total_distance

        segments = [segment * scale for segment in segments]
        cumulative = [distance * scale for distance in cumulative]
        total_distance = float(route_distance)    

    if total_distance <= 0:
        raise ValueError("Route distance must be positive.")

    targets = []
    distance = float(interval_miles)

    while distance < total_distance:
        targets.append(distance)
        distance += interval_miles

    # Always include the destination.
    targets.append(total_distance)

    checkpoints = []

    for index, target in enumerate(targets, start=1):
        segment_index = next(
            (
                i for i, segment_end in enumerate(cumulative[1:])
                if segment_end >= target
            ),
            len(segments) - 1,
        )

        segment_start = cumulative[segment_index]
        segment_length = segments[segment_index]

        fraction = (
            (target - segment_start) / segment_length
            if segment_length > 0 else 0
        )

        point = interpolate_point(
            coordinates[segment_index],
            coordinates[segment_index + 1],
            fraction,
        )

        progress = target / total_distance

        eta = departure + timedelta(
            minutes=duration_minutes * progress
        )

        checkpoints.append({
            "checkpoint_id": f"checkpoint_{index}",
            "distance_miles": round(target, 2),
            "latitude": point[1],
            "longitude": point[0],
            "estimated_arrival": eta.isoformat(),
        })

    return checkpoints
