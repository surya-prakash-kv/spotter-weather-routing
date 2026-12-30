
from unittest.mock import patch

import requests
from django.test import SimpleTestCase

from .services import (
    get_checkpoint_weather,
    get_checkpoint_forecast,
    WeatherServiceError,
)


class WeatherServiceTests(SimpleTestCase):

    @patch("weather.services.requests.get")
    def test_successful_weather_forecast(self, mock_get):
        mock_response = mock_get.return_value
        mock_response.json.return_value = {
            "timezone": "America/Chicago",
            "hourly": {
                "time": ["2026-12-30T08:00"],
                "wind_speed_10m": [30.0],
                "rain": [0.05],
                "snowfall": [0.0],
            },
        }

        mock_response.raise_for_status.return_value = None

        result = get_checkpoint_weather(
            32.7767,
            -96.7970,
            "2026-12-30T08:00:00",
        )

        self.assertEqual(result["wind_mph"], 30.0)
        self.assertEqual(result["rain_in_hr"], 0.05)
        self.assertEqual(result["snow_in_hr"], 0.0)

    @patch("weather.services.requests.get")
    def test_missing_forecast_data(self, mock_get):
        mock_response = mock_get.return_value
        mock_response.json.return_value = {
            "timezone": "America/Chicago",
            "hourly": {
                "time": [],
                "wind_speed_10m": [],
                "rain": [],
                "snowfall": [],
            },
        }

        mock_response.raise_for_status.return_value = None

        with self.assertRaises(WeatherServiceError):
            get_checkpoint_weather(
                32.7767,
                -96.7970,
                "2026-12-30T08:00:00",
            )

    @patch("weather.services.requests.get")
    def test_api_failure(self, mock_get):
        mock_get.side_effect = requests.Timeout(
            "Weather API timeout"
        )

        with self.assertRaises(WeatherServiceError):
            get_checkpoint_weather(
                32.7767,
                -96.7970,
                "2026-12-30T08:00:00",
            )

    @patch("weather.services.requests.get")
    def test_selects_nearest_forecast_hour(self, mock_get):
        mock_response = mock_get.return_value
        mock_response.json.return_value = {
            "timezone": "America/Chicago",
            "hourly": {
                "time": [
                    "2026-12-30T08:00",
                    "2026-12-30T09:00",
                ],
                "wind_speed_10m": [4.9, 8.0],
                "rain": [0.0, 0.1],
                "snowfall": [0.0, 0.0],
            },
        }

        mock_response.raise_for_status.return_value = None

        result = get_checkpoint_weather(
            32.7767,
            -96.7970,
            "2026-12-30T08:37:00",
        )

        self.assertEqual(
            result["forecast_time"],
            "2026-12-30T09:00",
        )
        self.assertEqual(result["wind_mph"], 8.0)


class CheckpointForecastTests(SimpleTestCase):

    def create_hourly_data(self):
        from datetime import datetime, timedelta

        start = datetime(2026, 12, 29, 15, 0)

        times = [
            (start + timedelta(hours=i)).isoformat(timespec="minutes")
            for i in range(60)
        ]

        return {
            "timezone": "America/Chicago",
            "hourly": {
                "time": times,
                "wind_speed_10m": [5.0 + i for i in range(60)],
                "rain": [0.01 * i for i in range(60)],
                "snowfall": [0.0] * 60,
            },
        }

    @patch("weather.services.requests.get")
    def test_returns_49_hourly_forecast_records(self, mock_get):
        mock_response = mock_get.return_value
        mock_response.json.return_value = self.create_hourly_data()
        mock_response.raise_for_status.return_value = None

        result = get_checkpoint_forecast(
            32.7767,
            -96.7970,
            "2026-12-29T15:00",
        )

        self.assertEqual(len(result["forecast"]), 49)
        self.assertEqual(result["forecast"][0]["hour"], 0)
        self.assertEqual(result["forecast"][-1]["hour"], 48)

    @patch("weather.services.requests.get")
    def test_forecast_contains_weather_values(self, mock_get):
        mock_response = mock_get.return_value
        mock_response.json.return_value = self.create_hourly_data()
        mock_response.raise_for_status.return_value = None

        result = get_checkpoint_forecast(
            32.7767,
            -96.7970,
            "2026-12-29T15:00",
        )

        first_hour = result["forecast"][0]

        self.assertEqual(first_hour["wind_mph"], 5.0)
        self.assertEqual(first_hour["rain_in_hr"], 0.0)
        self.assertEqual(first_hour["snow_in_hr"], 0.0)

    @patch("weather.services.requests.get")
    def test_forecast_api_failure(self, mock_get):
        mock_get.side_effect = requests.Timeout("API timeout")

        with self.assertRaises(WeatherServiceError):
            get_checkpoint_forecast(
                32.7767,
                -96.7970,
                "2026-12-29T15:00",
            )

    @patch("weather.services.requests.get")
    def test_missing_hourly_data_raises_error(self, mock_get):
        mock_response = mock_get.return_value
        mock_response.json.return_value = {
            "timezone": "America/Chicago",
            "hourly": {"time": []},
        }
        mock_response.raise_for_status.return_value = None

        with self.assertRaises(WeatherServiceError):
            get_checkpoint_forecast(
                32.7767,
                -96.7970,
                "2026-12-29T15:00",
            )
