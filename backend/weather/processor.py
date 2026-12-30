
from risk.services import classify_weather
from .services import get_checkpoint_weather


def enrich_checkpoints_with_weather(checkpoints, load_weight):
    enriched = []

    for checkpoint in checkpoints:
        weather = get_checkpoint_weather(
            latitude=checkpoint["latitude"],
            longitude=checkpoint["longitude"],
            arrival_time=checkpoint["estimated_arrival"],
        )

        risk = classify_weather(
            wind_mph=weather["wind_mph"],
            rain_in_hr=weather["rain_in_hr"],
            snow_in_hr=weather["snow_in_hr"],
            load_weight=load_weight,
        )

        enriched.append({
            **checkpoint,
            "weather": weather,
            "risk": risk,
        })

    return enriched
