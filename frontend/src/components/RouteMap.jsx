
import { useEffect, useRef, useState } from 'react'
import mapboxgl from 'mapbox-gl'
import 'mapbox-gl/dist/mapbox-gl.css'

const TOKEN = import.meta.env.VITE_MAPBOX_ACCESS_TOKEN

const ROUTE_COLORS = ['#087f72', '#3978d5', '#9b6acb']

const RISK_COLORS = {
  low: '#22a06b',
  moderate: '#e6ae32',
  high: '#ed8b35',
  severe: '#dc4d4d',
  no_travel: '#651f2b',
}

function normalizeRisk(risk) {
  return (risk || 'low').toLowerCase().replaceAll(' ', '_')
}

function getRiskWeight(risk) {
  const weights = {
    low: 0.2,
    moderate: 0.4,
    high: 0.65,
    severe: 0.85,
    no_travel: 1.0,
  }

  return weights[normalizeRisk(risk)] ?? 0.2
}

function getRiskColor(risk) {
  const colors = {
    low: '#22a06b',
    moderate: '#e6ae32',
    high: '#ed8b35',
    severe: '#dc4d4d',
    no_travel: '#651f2b',
  }

  return colors[normalizeRisk(risk)] ?? '#8794a3'
}

function emptyCollection() {
  return { type: 'FeatureCollection', features: [] }
}


function buildInterpolatedHeatmapFeatures(
  checkpointFeatures,
  routeGeometry,
  spacingMiles = 5,
) {
  const checkpoints = checkpointFeatures.features || []
  const coordinates = routeGeometry?.coordinates || []

  if (checkpoints.length < 2 || coordinates.length < 2) {
    return {
      type: 'FeatureCollection',
      features: checkpoints,
    }
  }

  const toRadians = (degrees) => (degrees * Math.PI) / 180

  const distanceMiles = (a, b) => {
    const lat1 = toRadians(a[1])
    const lat2 = toRadians(b[1])
    const deltaLat = lat2 - lat1
    const deltaLon = toRadians(b[0] - a[0])

    const value =
      Math.sin(deltaLat / 2) ** 2 +
      Math.cos(lat1) *
        Math.cos(lat2) *
        Math.sin(deltaLon / 2) ** 2

    return 3958.8 * 2 * Math.atan2(
      Math.sqrt(value),
      Math.sqrt(1 - value),
    )
  }

  const segments = []
  let totalMiles = 0

  for (let i = 0; i < coordinates.length - 1; i += 1) {
    const start = coordinates[i]
    const end = coordinates[i + 1]
    const length = distanceMiles(start, end)

    if (length <= 0) continue

    segments.push({
      start,
      end,
      startDistance: totalMiles,
      endDistance: totalMiles + length,
    })

    totalMiles += length
  }

  if (totalMiles <= 0) {
    return {
      type: 'FeatureCollection',
      features: checkpoints,
    }
  }

  const getCoordinateAtDistance = (distance) => {
    const target = Math.max(0, Math.min(distance, totalMiles))

    const segment = segments.find(
      (item) =>
        target >= item.startDistance &&
        target <= item.endDistance,
    ) || segments[segments.length - 1]

    const segmentLength =
      segment.endDistance - segment.startDistance

    const ratio =
      segmentLength > 0
        ? (target - segment.startDistance) / segmentLength
        : 0

    return [
      segment.start[0] +
        (segment.end[0] - segment.start[0]) * ratio,
      segment.start[1] +
        (segment.end[1] - segment.start[1]) * ratio,
    ]
  }

  const getRiskAtDistance = (distance) => {
    const checkpointDistances = checkpoints.map((feature) => ({
      distance: Number(feature.properties.distance),
      weight: Number(feature.properties.risk_weight),
    }))

    if (distance <= checkpointDistances[0].distance) {
      return checkpointDistances[0].weight
    }

    for (let i = 0; i < checkpointDistances.length - 1; i += 1) {
      const start = checkpointDistances[i]
      const end = checkpointDistances[i + 1]

      if (distance <= end.distance) {
        const ratio =
          (distance - start.distance) /
          (end.distance - start.distance)

        return start.weight + (end.weight - start.weight) * ratio
      }
    }

    return checkpointDistances[checkpointDistances.length - 1].weight
  }

  const features = []

const routeDistance = Number(
  checkpoints[checkpoints.length - 1].properties.distance,
)

for (
  let distance = 0;
  distance < totalMiles;
  distance += spacingMiles
) {
  const coordinate = getCoordinateAtDistance(distance)

  const checkpointDistance =
    (distance / totalMiles) * routeDistance

  features.push({
    type: 'Feature',
    properties: {
      distance: checkpointDistance,
      risk_weight: getRiskAtDistance(checkpointDistance),
    },
    geometry: {
      type: 'Point',
      coordinates: coordinate,
    },
  })
}

  const finalDistance = Number(
    checkpoints[checkpoints.length - 1].properties.distance,
  )

  features.push({
    type: 'Feature',
    properties: {
      distance: finalDistance,
      risk_weight: getRiskAtDistance(finalDistance),
    },
    geometry: {
      type: 'Point',
      coordinates: coordinates[coordinates.length - 1],
    },
  })

  return {
    type: 'FeatureCollection',
    features,
  }
}

function buildRouteFeatures(routes, selectedRouteId) {
  return {
    type: 'FeatureCollection',
    features: routes
      .filter((route) => route.geometry?.coordinates?.length)
      .map((route, index) => ({
        type: 'Feature',
        properties: {
          route_id: route.route_id,
          selected: route.route_id === selectedRouteId,
          color: ROUTE_COLORS[index % ROUTE_COLORS.length],
        },
        geometry: route.geometry,
      })),
  }
}

function buildCheckpointFeatures(route, forecastCheckpoints = []) {
  return {
    type: 'FeatureCollection',
    features: (route?.checkpoints || [])
      .filter(
        (checkpoint) =>
          Number.isFinite(Number(checkpoint.longitude)) &&
          Number.isFinite(Number(checkpoint.latitude)),
      )
      .map((checkpoint, index) => {
        const forecast = forecastCheckpoints.find(
          (item) => item.checkpoint_id === checkpoint.checkpoint_id,
        ) || forecastCheckpoints[index]

        const activeRisk = forecast?.risk || checkpoint.risk
        const activeWind = forecast?.wind_mph ?? checkpoint.weather?.wind_mph
        const activeRain = forecast?.rain_in_hr ?? checkpoint.weather?.rain_in_hr
        const activeSnow = forecast?.snow_in_hr ?? checkpoint.weather?.snow_in_hr

        return {
          type: 'Feature',
          properties: {
  distance: checkpoint.distance_miles,
  risk: normalizeRisk(activeRisk?.overall_risk),
  risk_weight: getRiskWeight(activeRisk?.overall_risk),
  risk_color: getRiskColor(activeRisk?.overall_risk),
  eta: forecast?.forecast_time || checkpoint.estimated_arrival || '',
  wind: activeWind ?? 'N/A',
  rain: activeRain ?? 'N/A',
  snow: activeSnow ?? 'N/A',
},
          geometry: {
            type: 'Point',
            coordinates: [
              Number(checkpoint.longitude),
              Number(checkpoint.latitude),
            ],
          },
        }
      }),
  }
}

function buildEndpointFeatures(route) {
  const coordinates = route?.geometry?.coordinates || []

  if (coordinates.length < 2) return emptyCollection()

  return {
    type: 'FeatureCollection',
    features: [
      {
        type: 'Feature',
        properties: { label: 'Origin', color: '#087f72' },
        geometry: { type: 'Point', coordinates: coordinates[0] },
      },
      {
        type: 'Feature',
        properties: { label: 'Destination', color: '#dc4d4d' },
        geometry: {
          type: 'Point',
          coordinates: coordinates[coordinates.length - 1],
        },
      },
    ],
  }
}

function getBounds(routes) {
  const coordinates = routes.flatMap(
    (route) => route.geometry?.coordinates || [],
  )

  if (!coordinates.length) return null

  const bounds = new mapboxgl.LngLatBounds()

  coordinates.forEach((coordinate) => {
    if (
      Array.isArray(coordinate) &&
      Number.isFinite(coordinate[0]) &&
      Number.isFinite(coordinate[1])
    ) {
      bounds.extend(coordinate)
    }
  })

  return bounds.isEmpty() ? null : bounds
}

export default function RouteMap({
  routes = [],
  selectedRouteId,
  forecastCheckpoints = [],
}) {
  const mapContainer = useRef(null)
  const mapRef = useRef(null)
  const [mapReady, setMapReady] = useState(false)

  useEffect(() => {
    if (!TOKEN || !mapContainer.current || mapRef.current) return

    mapboxgl.accessToken = TOKEN

    const map = new mapboxgl.Map({
      container: mapContainer.current,
      style: 'mapbox://styles/mapbox/streets-v12',
      center: [-96.8, 32.8],
      zoom: 6,
    })

    mapRef.current = map

    map.addControl(new mapboxgl.NavigationControl(), 'top-right')
    map.addControl(new mapboxgl.ScaleControl(), 'bottom-left')

    map.on('load', () => {
      map.addSource('routes', {
        type: 'geojson',
        data: emptyCollection(),
      })

      map.addLayer({
        id: 'route-casing',
        type: 'line',
        source: 'routes',
        layout: {
          'line-join': 'round',
          'line-cap': 'round',
        },
        paint: {
          'line-color': '#ffffff',
          'line-width': [
            'case',
            ['get', 'selected'],
            10,
            7,
          ],
          'line-opacity': 0.9,
        },
      })

      map.addLayer({
        id: 'route-lines',
        type: 'line',
        source: 'routes',
        layout: {
          'line-join': 'round',
          'line-cap': 'round',
        },
        paint: {
          'line-color': ['get', 'color'],
          'line-width': [
            'case',
            ['get', 'selected'],
            6,
            3,
          ],
          'line-opacity': [
            'case',
            ['get', 'selected'],
            1,
            0.65,
          ],
        },
      })

      map.addSource('checkpoints', {
        type: 'geojson',
        data: emptyCollection(),
      })

      map.addSource('heatmap-points', {
  type: 'geojson',
  data: emptyCollection(),
})
      

map.addLayer({
  id: 'weather-risk-heatmap',
  type: 'heatmap',
  source: 'heatmap-points',
  maxzoom: 14,
  paint: {
    'heatmap-weight': [
      'get',
      'risk_weight',
    ],
    'heatmap-intensity': [
      'interpolate',
      ['linear'],
      ['zoom'],
      5, 0.8,
      12, 1.5,
    ],
    'heatmap-radius': [
      'interpolate',
      ['linear'],
      ['zoom'],
      4, 25,
      8, 40,
      12, 55,
    ],
    'heatmap-opacity': 0.8,
    'heatmap-color': [
      'interpolate',
      ['linear'],
      ['heatmap-density'],
      0, 'rgba(34,160,107,0)',
      0.2, '#22a06b',
      0.4, '#e6ae32',
      0.65, '#ed8b35',
      0.85, '#dc4d4d',
      1, '#651f2b',
    ],
  },
})



      map.addLayer({
  id: 'checkpoint-risk-glow',
  type: 'circle',
  source: 'checkpoints',
  paint: {
    'circle-radius': [
      'interpolate',
      ['linear'],
      ['zoom'],
      4, 9,
      8, 13,
      12, 17,
    ],
    'circle-color': ['get', 'risk_color'],
    'circle-opacity': 0.35,
    'circle-blur': 0.9,
  },
})


      map.addLayer({
        id: 'checkpoint-circles',
        type: 'circle',
        source: 'checkpoints',
        paint: {
          'circle-radius': 7,
          'circle-color': [
            'match',
            ['get', 'risk'],
            'low', RISK_COLORS.low,
            'moderate', RISK_COLORS.moderate,
            'high', RISK_COLORS.high,
            'severe', RISK_COLORS.severe,
            'no_travel', RISK_COLORS.no_travel,
            '#8794a3',
          ],
          'circle-stroke-color': '#ffffff',
          'circle-stroke-width': 2,
        },
      })

      map.addSource('endpoints', {
        type: 'geojson',
        data: emptyCollection(),
      })

      map.addLayer({
        id: 'endpoint-circles',
        type: 'circle',
        source: 'endpoints',
        paint: {
          'circle-radius': 10,
          'circle-color': ['get', 'color'],
          'circle-stroke-color': '#ffffff',
          'circle-stroke-width': 3,
        },
      })

      map.addLayer({
        id: 'endpoint-labels',
        type: 'symbol',
        source: 'endpoints',
        layout: {
          'text-field': ['get', 'label'],
          'text-size': 12,
          'text-offset': [0, 1.7],
          'text-anchor': 'top',
          'text-font': ['Open Sans Bold', 'Arial Unicode MS Bold'],
        },
        paint: {
          'text-color': '#172b3a',
          'text-halo-color': '#ffffff',
          'text-halo-width': 2,
        },
      })

      map.on('click', 'checkpoint-circles', (event) => {
        const feature = event.features?.[0]
        if (!feature) return

        const properties = feature.properties
        const coordinates = feature.geometry.coordinates.slice()

        const popupContent = document.createElement('div')
        const title = document.createElement('strong')
        const risk = document.createElement('p')
        const wind = document.createElement('p')
        const rain = document.createElement('p')
        const snow = document.createElement('p')
        const eta = document.createElement('p')

        title.textContent = `Checkpoint: ${Number(properties.distance).toFixed(1)} mi`
        risk.textContent = `Risk: ${properties.risk.replaceAll('_', ' ')}`
        wind.textContent = `Wind: ${properties.wind} mph`
        rain.textContent = `Rain: ${properties.rain} in/hr`
        snow.textContent = `Snow: ${properties.snow} in/hr`
        eta.textContent = `ETA: ${properties.eta || 'N/A'}`

        popupContent.append(title, risk, wind, rain, snow, eta)

        new mapboxgl.Popup()
          .setLngLat(coordinates)
          .setDOMContent(popupContent)
          .addTo(map)
      })

      map.on('mouseenter', 'checkpoint-circles', () => {
        map.getCanvas().style.cursor = 'pointer'
      })

      map.on('mouseleave', 'checkpoint-circles', () => {
        map.getCanvas().style.cursor = ''
      })

      setMapReady(true)
    })

    return () => {
      map.remove()
      mapRef.current = null
      setMapReady(false)
    }
  }, [])

  useEffect(() => {
    const map = mapRef.current

    if (!map || !mapReady || !routes.length) return

    const selectedRoute =
      routes.find((route) => route.route_id === selectedRouteId) ||
      routes[0]

    map.getSource('routes')?.setData(
      buildRouteFeatures(routes, selectedRoute.route_id),
    )

    const checkpointData = buildCheckpointFeatures(
    selectedRoute,
  forecastCheckpoints,
)

map.getSource('checkpoints')?.setData(checkpointData)

map.getSource('heatmap-points')?.setData(
  buildInterpolatedHeatmapFeatures(
    checkpointData,
    selectedRoute.geometry,
  ),
)

    map.getSource('endpoints')?.setData(
      buildEndpointFeatures(selectedRoute),
    )

    const bounds = getBounds(routes)

    if (bounds) {
      map.fitBounds(bounds, {
        padding: 75,
        duration: 1000,
        maxZoom: 11,
      })
    }
  }, [routes, selectedRouteId, forecastCheckpoints, mapReady])

  if (!TOKEN) {
    return (
      <div className="map-error">
        Mapbox token is missing. Check frontend/.env.
      </div>
    )
  }

  return <div ref={mapContainer} className="route-map-canvas" />
}
