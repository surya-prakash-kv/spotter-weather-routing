
from unittest.mock import patch

from django.test import TestCase
from rest_framework.test import APIClient


class RoutingAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/api/routing/routes/"

        self.valid_payload = {
            "origin": "Dallas, Texas",
            "destination": "Houston, Texas",
            "departure_time": "2026-12-30T08:00:00",
            "load_weight": 35000,
        }

    @patch("routing.views.get_routes")
    def test_successful_route_request(self, mock_routes):
        mock_routes.return_value = [
            {
                "route_id": "route_1",
                "distance_miles": 241.72,
                "duration_minutes": 208.57,
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[-96.8, 32.8], [-95.3, 29.7]],
                },
            }
        ]

        response = self.client.post(
            self.url,
            self.valid_payload,
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["available_routes"], 1)
        self.assertEqual(len(response.data["routes"]), 1)

    def test_missing_origin(self):
        payload = self.valid_payload.copy()
        payload.pop("origin")

        response = self.client.post(
            self.url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_missing_destination(self):
        payload = self.valid_payload.copy()
        payload.pop("destination")

        response = self.client.post(
            self.url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_invalid_load_weight(self):
        payload = self.valid_payload.copy()
        payload["load_weight"] = -100

        response = self.client.post(
            self.url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_invalid_departure_time(self):
        payload = self.valid_payload.copy()
        payload["departure_time"] = "invalid-date"

        response = self.client.post(
            self.url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    @patch("routing.views.get_routes")
    def test_mapbox_failure(self, mock_routes):
        from routing.services import RoutingServiceError

        mock_routes.side_effect = RoutingServiceError(
            "Mapbox request failed"
        )

        response = self.client.post(
            self.url,
            self.valid_payload,
            format="json",
        )

        self.assertEqual(response.status_code, 502)
