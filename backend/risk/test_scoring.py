
from django.test import SimpleTestCase

from .scoring import score_route, recommend_routes


class RouteScoringTests(SimpleTestCase):

    def make_route(self, route_id, duration, risks):
        checkpoints = []
        distance = 0

        for risk in risks:
            distance += 25
            checkpoints.append({
                "distance_miles": distance,
                "risk": {
                    "overall_risk": risk,
                },
            })

        return {
            "route_id": route_id,
            "duration_minutes": duration,
            "checkpoints": checkpoints,
        }

    def test_score_route(self):
        route = self.make_route(
            "route_1",
            120,
            ["low", "high", "severe"],
        )

        result = score_route(route)

        self.assertEqual(result["risk_summary"]["severe_miles"], 25)
        self.assertEqual(result["risk_summary"]["high_miles"], 25)
        self.assertEqual(result["risk_summary"]["average_risk"], 2.67)

    def test_recommendation_prioritizes_fewer_severe_miles(self):
        routes = [
            self.make_route("route_1", 100, ["severe", "low"]),
            self.make_route("route_2", 150, ["low", "low"]),
        ]

        result = recommend_routes(routes)

        self.assertEqual(result[0]["route_id"], "route_2")
        self.assertTrue(result[0]["recommended"])
        self.assertFalse(result[1]["recommended"])

    def test_recommendation_uses_travel_time_as_final_tiebreaker(self):
        routes = [
            self.make_route("route_1", 150, ["low", "low"]),
            self.make_route("route_2", 100, ["low", "low"]),
        ]

        result = recommend_routes(routes)

        self.assertEqual(result[0]["route_id"], "route_2")

    def test_empty_checkpoints_raise_error(self):
        with self.assertRaises(ValueError):
            score_route({
                "route_id": "route_1",
                "duration_minutes": 100,
                "checkpoints": [],
            })

    def test_score_route_counts_no_travel_miles_separately(self):
        route = self.make_route(
            "route_1", 120,
            ["no_travel", "severe", "high"],
        )

        result = score_route(route)
        summary = result["risk_summary"]

        self.assertEqual(summary["no_travel_miles"], 25)
        self.assertEqual(summary["severe_miles"], 25)
        self.assertEqual(summary["high_miles"], 25)

    def test_recommendation_places_no_travel_routes_after_safe_routes(self):
        routes = [
            self.make_route("route_1", 100, ["no_travel", "low"]),
            self.make_route("route_2", 150, ["severe", "low"]),
        ]

        result = recommend_routes(routes)

        self.assertEqual(result[0]["route_id"], "route_2")
        self.assertEqual(result[1]["route_id"], "route_1")

    def test_recommendation_prioritizes_fewer_high_miles(self):
        routes = [
            self.make_route("route_1", 100, ["high", "low"]),
            self.make_route("route_2", 150, ["low", "low"]),
        ]

        result = recommend_routes(routes)

        self.assertEqual(result[0]["route_id"], "route_2")

    def test_recommendation_prioritizes_lower_average_risk(self):
        routes = [
            self.make_route("route_1", 100, ["moderate", "moderate"]),
            self.make_route("route_2", 150, ["low", "low"]),
        ]

        result = recommend_routes(routes)

        self.assertEqual(result[0]["route_id"], "route_2")

    def test_recommendation_priority_order(self):
        routes = [
            self.make_route("route_1", 80, ["severe", "low"]),
            self.make_route("route_2", 100, ["high", "high"]),
            self.make_route("route_3", 120, ["low", "low"]),
        ]

        result = recommend_routes(routes)

        self.assertEqual(
            [route["route_id"] for route in result],
            ["route_3", "route_2", "route_1"],
        )

    def test_recommendation_uses_assessment_priorities_when_all_routes_have_no_travel(self):
        routes = [
            self.make_route("route_1", 100, ["no_travel", "severe"]),
            self.make_route("route_2", 150, ["no_travel", "low"]),
        ]

        result = recommend_routes(routes)

        self.assertEqual(result[0]["route_id"], "route_2")


    def test_severe_miles_take_priority_over_high_miles(self):
        routes = [
            self.make_route(
                "route_1", 80,
                ["severe", "low"],
            ),
            self.make_route(
                "route_2", 150,
                ["high", "high"],
            ),
        ]

        result = recommend_routes(routes)

        self.assertEqual(result[0]["route_id"], "route_2")
