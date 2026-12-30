import requests
from datetime import datetime, timedelta

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


class WeatherServiceError(Exception):
    pass


def get_checkpoint_weather(latitude, longitude, arrival_time):
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "wind_speed_10m,rain,snowfall",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "auto",
        "forecast_days": 16,
    }

    try:
        response = requests.get(
            OPEN_METEO_URL,
            params=params,
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()

    except requests.RequestException as exc:
        raise WeatherServiceError(
            f"Weather API request failed: {exc}"
        ) from exc

    hourly = data.get("hourly", {})
    times = hourly.get("time", [])

    if not times:
        raise WeatherServiceError("No hourly forecast data available.")

    try:
        target_time = datetime.fromisoformat(arrival_time)
        # Forecast timestamps are local to the checkpoint because
        # the API request uses timezone=auto.
        target_time = target_time.replace(tzinfo=None)

        forecast_times = [
            datetime.fromisoformat(value)
            for value in times
        ]

        nearest_index = min(
            range(len(forecast_times)),
            key=lambda index: abs(
                (forecast_times[index] - target_time).total_seconds()
            ),
        )

    except (ValueError, TypeError) as exc:
        raise WeatherServiceError(
            "Invalid arrival time or forecast timestamp."
        ) from exc

    def get_value(field):
        values = hourly.get(field, [])

        if nearest_index >= len(values) or values[nearest_index] is None:
            raise WeatherServiceError(
                f"Missing {field} forecast data."
            )

        return values[nearest_index]

    return {
        "wind_mph": get_value("wind_speed_10m"),
        "rain_in_hr": get_value("rain"),
        "snow_in_hr": get_value("snowfall"),
        "forecast_time": times[nearest_index],
        "timezone": data.get("timezone"),
    }


def get_checkpoint_forecast(latitude, longitude, start_time=None):
    """
    Return hourly weather forecasts for the next 48 hours
    at one route checkpoint.
    """
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "wind_speed_10m,rain,snowfall",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "auto",
        "forecast_days": 4,
    }

    try:
        response = requests.get(
            OPEN_METEO_URL,
            params=params,
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()

    except requests.RequestException as exc:
        raise WeatherServiceError(
            f"Weather forecast request failed: {exc}"
        ) from exc

    hourly = data.get("hourly", {})
    times = hourly.get("time", [])

    if not times:
        raise WeatherServiceError(
            "No hourly forecast data available."
        )

    try:
        target_time = (
            datetime.fromisoformat(start_time)
            if start_time
            else datetime.now()
        )
        target_time = target_time.replace(tzinfo=None)

        forecast_times = [
            datetime.fromisoformat(value)
            for value in times
        ]

        start_index = min(
            range(len(forecast_times)),
            key=lambda index: abs(
                (forecast_times[index] - target_time).total_seconds()
            ),
        )

    except (ValueError, TypeError) as exc:
        raise WeatherServiceError(
            "Invalid forecast start time."
        ) from exc

    forecast = []

    for offset in range(49):
        index = start_index + offset

        if index >= len(times):
            break

        forecast.append({
            "hour": offset,
            "forecast_time": times[index],
            "wind_mph": hourly["wind_speed_10m"][index],
            "rain_in_hr": hourly["rain"][index],
            "snow_in_hr": hourly["snowfall"][index],
        })

    return {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": data.get("timezone"),
        "forecast": forecast,
    }
