from django.test import SimpleTestCase

from .services import classify_weather


class WeatherRiskTests(SimpleTestCase):

    def test_low_weather_risk(self):
        result = classify_weather(20, 0.05, 0.2, 20000)
        self.assertEqual(result["overall_risk"], "low")

    def test_high_wind(self):
        result = classify_weather(40, 0, 0, 20000)
        self.assertEqual(result["overall_risk"], "high")

    def test_wind_no_travel_for_any_load(self):
        result = classify_weather(55, 0, 0, 20000)
        self.assertEqual(result["overall_risk"], "no_travel")

    def test_heavy_load_no_travel(self):
        result = classify_weather(45, 0, 0, 35000)
        self.assertEqual(result["overall_risk"], "no_travel")

    def test_heavy_load_severe(self):
        result = classify_weather(35, 0, 0, 45000)
        self.assertEqual(result["overall_risk"], "severe")

    def test_exactly_30000_lb_does_not_trigger_override(self):
        result = classify_weather(45, 0, 0, 30000)
        self.assertEqual(result["overall_risk"], "severe")

    def test_exactly_40000_lb_does_not_trigger_override(self):
        result = classify_weather(35, 0, 0, 40000)
        self.assertEqual(result["overall_risk"], "high")

    def test_severe_rain(self):
        result = classify_weather(10, 0.75, 0, 20000)
        self.assertEqual(result["overall_risk"], "severe")

    def test_no_travel_rain(self):
        result = classify_weather(10, 1.1, 0, 20000)
        self.assertEqual(result["overall_risk"], "no_travel")

    def test_severe_snow(self):
        result = classify_weather(10, 0, 2.5, 20000)
        self.assertEqual(result["overall_risk"], "severe")

    def test_exactly_one_inch_rain_is_severe(self):
        result = classify_weather(10, 1.0, 0, 20000)
        self.assertEqual(result["overall_risk"], "severe")

    def test_exactly_three_inches_snow_is_severe(self):
        result = classify_weather(10, 0, 3.0, 20000)
        self.assertEqual(result["overall_risk"], "severe")    

    
    def test_wind_threshold_boundaries(self):
        test_cases = [
            (24.99, "low"),
            (25, "moderate"),
            (34.99, "moderate"),
            (35, "high"),
            (44.99, "high"),
            (45, "severe"),
            (54.99, "severe"),
            (55, "no_travel"),
        ]

        for wind, expected in test_cases:
            with self.subTest(wind=wind):
                result = classify_weather(wind, 0, 0, 20000)
                self.assertEqual(result["wind_risk"], expected)

    def test_rain_threshold_boundaries(self):
        test_cases = [
            (0.099, "low"),
            (0.10, "moderate"),
            (0.249, "moderate"),
            (0.25, "high"),
            (0.499, "high"),
            (0.50, "severe"),
            (1.00, "severe"),
            (1.001, "no_travel"),
        ]

        for rain, expected in test_cases:
            with self.subTest(rain=rain):
                result = classify_weather(10, rain, 0, 20000)
                self.assertEqual(result["rain_risk"], expected)

    def test_snow_threshold_boundaries(self):
        test_cases = [
            (0.499, "low"),
            (0.5, "moderate"),
            (0.999, "moderate"),
            (1.0, "high"),
            (1.999, "high"),
            (2.0, "severe"),
            (3.0, "severe"),
            (3.001, "no_travel"),
        ]

        for snow, expected in test_cases:
            with self.subTest(snow=snow):
                result = classify_weather(10, 0, snow, 20000)
                self.assertEqual(result["snow_risk"], expected)

    def test_cargo_weight_just_above_limits(self):
        # Wind >= 45 mph and load > 30,000 lb
        result = classify_weather(45, 0, 0, 30000.01)
        self.assertEqual(result["wind_risk"], "no_travel")

        # Wind >= 35 mph and load > 40,000 lb
        result = classify_weather(35, 0, 0, 40000.01)
        self.assertEqual(result["wind_risk"], "severe")
    
