from django.urls import path
from .views import calculate_routes, analyze_routes, route_forecast

urlpatterns = [
    path("routes/", calculate_routes, name="calculate-routes"),
    path("analyze/", analyze_routes, name="analyze-routes"),
    path("forecast/", route_forecast, name="route-forecast"),
]