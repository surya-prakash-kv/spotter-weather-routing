import { useState } from 'react'
import axios from 'axios'
import {
  AlertTriangle,
  ArrowRight,
  CalendarClock,
  CheckCircle2,
  Clock3,
  Cloud,
  CloudRain,
  MapPin,
  Navigation,
  Package,
  RefreshCw,
  Route,
  ShieldCheck,
  Wind,
} from 'lucide-react'
import './App.css'

import RouteMap from './components/RouteMap'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

const API_URL = `${API_BASE_URL}/api/routing/analyze/`
const FORECAST_API_URL = `${API_BASE_URL}/api/routing/forecast/`

function getDefaultDeparture() {
  const date = new Date()
  date.setMinutes(date.getMinutes() - date.getTimezoneOffset())
  return date.toISOString().slice(0, 16)
}

function formatDuration(minutes) {
  const hours = Math.floor(minutes / 60)
  const remainingMinutes = Math.round(minutes % 60)

  if (hours === 0) return `${remainingMinutes} min`
  return `${hours}h ${remainingMinutes}m`
}

function formatRisk(risk) {
  if (!risk) return 'Unknown'
  return risk.replaceAll('_', ' ')
}

function RiskBadge({ risk }) {
  const normalized = (risk || 'unknown').toLowerCase().replaceAll(' ', '_')

  return (
    <span className={`risk-badge risk-${normalized}`}>
      {formatRisk(risk)}
    </span>
  )
}

function RouteCard({ route, selected, onSelect }) {
  const summary = route.risk_summary || {}

  return (
    <button
      type="button"
      className={`route-card ${selected ? 'route-card-selected' : ''}`}
      onClick={onSelect}
    >
      <div className="route-card-top">
        <div>
          <span className="route-label">OPTION {route.recommendation_rank}</span>
          <h3>{route.route_id.replace('_', ' ').toUpperCase()}</h3>
        </div>
        {route.recommended && (
          <span className="recommended-badge">
            <CheckCircle2 size={14} />
            Recommended
          </span>
        )}
      </div>

      <div className="route-stats">
        <div>
          <strong>{Number(route.distance_miles).toFixed(1)}</strong>
          <span>miles</span>
        </div>
        <div>
          <strong>{formatDuration(route.duration_minutes)}</strong>
          <span>travel time</span>
        </div>
        <div>
          <strong>{Number(summary.average_risk ?? 0).toFixed(2)}</strong>
          <span>avg. risk</span>
        </div>
      </div>

      <div className="route-risk-summary">
        <span><i className="risk-dot dot-severe" /> Severe: {summary.severe_miles ?? 0} mi</span>
        <span><i className="risk-dot dot-high" /> High: {summary.high_miles ?? 0} mi</span>
      </div>
    </button>
  )
}

function WeatherDetails({ checkpoint }) {
  const weather = checkpoint.weather || {}
  const risk = checkpoint.risk || {}

  return (
    <div className="checkpoint-row">
      <div className="checkpoint-distance">
        <span className="checkpoint-marker" />
        <div>
          <strong>{Number(checkpoint.distance_miles).toFixed(1)} mi</strong>
          <span>Checkpoint</span>
        </div>
      </div>

      <div className="checkpoint-eta">
        <Clock3 size={15} />
        <span>{checkpoint.estimated_arrival?.replace('T', ' ').slice(0, 16) || '—'}</span>
      </div>

      <div className="weather-values">
        <span><Wind size={14} /> {weather.wind_mph ?? '—'} mph</span>
        <span><CloudRain size={14} /> {weather.rain_in_hr ?? '—'} in/hr</span>
        <span><Cloud size={14} /> {weather.snow_in_hr ?? '—'} in/hr</span>
      </div>

      <div className="checkpoint-risk">
        <RiskBadge risk={risk.overall_risk} />
      </div>
    </div>
  )
}

function App() {
  const [form, setForm] = useState({
    origin: 'Dallas, Texas',
    destination: 'Houston, Texas',
    departure_time: getDefaultDeparture(),
    load_weight: '35000',
    interval_miles: '25',
  })

  const [result, setResult] = useState(null)
  const [selectedRouteId, setSelectedRouteId] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const [forecastData, setForecastData] = useState(null)
  const [forecastHour, setForecastHour] = useState(0)
  const [forecastLoading, setForecastLoading] = useState(false)
  const [forecastError, setForecastError] = useState('')
  const selectedRoute = result?.routes?.find(
  (route) => route.route_id === selectedRouteId,
) || result?.routes?.[0]

  const forecastCheckpoints = forecastData?.checkpoints?.map((checkpoint) => {
  const hourlyForecast = checkpoint.forecast?.[forecastHour]

  return {
    checkpoint_id: checkpoint.checkpoint_id,
    risk: hourlyForecast?.risk,
    wind_mph: hourlyForecast?.wind_mph,
    rain_in_hr: hourlyForecast?.rain_in_hr,
    snow_in_hr: hourlyForecast?.snow_in_hr,
    forecast_time: hourlyForecast?.forecast_time,
  }
}).filter((checkpoint) => checkpoint.risk) || []

  function handleChange(event) {
    const { name, value } = event.target
    setForm((previous) => ({ ...previous, [name]: value }))
  }

    async function fetchRouteForecast(route) {
  if (!route?.checkpoints?.length) return

  setForecastLoading(true)
  setForecastError('')
  setForecastData(null)
  setForecastHour(0)

  try {
    const response = await axios.post(FORECAST_API_URL, {
      departure_time: form.departure_time,
      load_weight: Number(form.load_weight),
      checkpoints: route.checkpoints.map((checkpoint) => ({
        checkpoint_id: checkpoint.checkpoint_id,
        latitude: checkpoint.latitude,
        longitude: checkpoint.longitude,
      })),
    })

    setForecastData(response.data)
  } catch (requestError) {
    setForecastError(
      requestError.response?.data?.error
        || 'Unable to load the 48-hour weather forecast.',
    )
  } finally {
    setForecastLoading(false)
  }
}

  async function handleSubmit(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)
    setSelectedRouteId(null)

    try {
      const response = await axios.post(API_URL, {
        ...form,
        load_weight: Number(form.load_weight),
        interval_miles: Number(form.interval_miles),
        departure_time: form.departure_time,
      })

      setResult(response.data)

if (response.data.routes?.length) {
  const firstRoute = response.data.routes[0]

  setSelectedRouteId(firstRoute.route_id)
  await fetchRouteForecast(firstRoute)
}
    } catch (requestError) {
      const message = requestError.response?.data?.error
        || 'Unable to analyze routes. Check that the Django backend is running.'
      setError(message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><Navigation size={21} /></div>
          <span>spotter<span className="brand-ai">.ai</span></span>
        </div>

        <div className="sidebar-section-label">WORKSPACE</div>
        <nav className="sidebar-nav">
          <a className="nav-item active" href="#planner">
            <Route size={18} /> Route planner
          </a>
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-status">
            <span className="status-indicator" />
            <span>Routing workspace</span>
          </div>
          <p>Weather-aware logistics</p>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <span className="eyebrow">LOGISTICS INTELLIGENCE</span>
            <h1>Weather-aware routing</h1>
          </div>
        </header>

        <section className="welcome-row">
          <div>
            <h2>Plan a safer journey.</h2>
            <p>Compare routes using forecast conditions, cargo weight and travel time.</p>
          </div>
        </section>

        <section className="planner-panel panel" id="planner">
          <div className="section-heading">
            <div className="heading-icon"><Navigation size={18} /></div>
            <div>
              <h2>Trip details</h2>
              <p>Enter your journey information to analyze available routes.</p>
            </div>
          </div>

          <form onSubmit={handleSubmit}>
            <div className="form-grid">
              <label className="field">
                <span>Origin</span>
                <div className="input-wrap">
                  <MapPin size={17} />
                  <input
                    name="origin"
                    value={form.origin}
                    onChange={handleChange}
                    placeholder="Enter starting location"
                    required
                  />
                </div>
              </label>

              <label className="field">
                <span>Destination</span>
                <div className="input-wrap">
                  <MapPin size={17} />
                  <input
                    name="destination"
                    value={form.destination}
                    onChange={handleChange}
                    placeholder="Enter destination"
                    required
                  />
                </div>
              </label>

              <label className="field">
                <span>Departure date & time</span>
                <div className="input-wrap">
                  <CalendarClock size={17} />
                  <input
                    type="datetime-local"
                    name="departure_time"
                    value={form.departure_time}
                    onChange={handleChange}
                    required
                  />
                </div>
              </label>

              <label className="field">
                <span>Load weight (lb)</span>
                <div className="input-wrap">
                  <Package size={17} />
                  <input
                    type="number"
                    name="load_weight"
                    min="1"
                    step="1"
                    value={form.load_weight}
                    onChange={handleChange}
                    placeholder="35000"
                    required
                  />
                </div>
              </label>

              <label className="field">
                <span>Weather checkpoint interval</span>
                <select
                  name="interval_miles"
                  value={form.interval_miles}
                  onChange={handleChange}
                >
                  <option value="10">Every 10 miles</option>
                  <option value="25">Every 25 miles</option>
                  <option value="50">Every 50 miles</option>
                </select>
              </label>
            </div>

            {error && (
              <div className="error-message">
                <AlertTriangle size={17} />
                {error}
              </div>
            )}

            <div className="form-footer">
              <span className="form-note"><ShieldCheck size={15} /> Weather and cargo risk analysis</span>
              <button className="analyze-button" type="submit" disabled={loading}>
                {loading ? <RefreshCw className="spin" size={17} /> : <Route size={17} />}
                {loading ? 'Analyzing routes...' : 'Analyze routes'}
                {!loading && <ArrowRight size={17} />}
              </button>
            </div>
          </form>
        </section>

        {loading && (
          <div className="loading-panel panel">
            <RefreshCw className="spin" size={22} />
            <strong>Analyzing your journey</strong>
            <span>Finding routes and checking weather at each checkpoint...</span>
          </div>
        )}

        {result && (
          <section className="results-section" id="results">
            <div className="results-heading">
              <div>
                <span className="eyebrow">ANALYSIS RESULTS</span>
                <h2>Available routes</h2>
                <p>{result.origin} <ArrowRight size={14} /> {result.destination}</p>
              </div>
              <span className="route-count">{result.available_routes} routes found</span>
            </div>

            {result.available_routes < result.requested_routes && (
              <div className="info-message">
                <AlertTriangle size={16} />
                The routing provider returned {result.available_routes} of {result.requested_routes} requested routes. Only available routes are displayed.
              </div>
            )}

            <div className="route-grid">
              {result.routes.map((route) => (
                <RouteCard
                  key={route.route_id}
                  route={route}
                  selected={selectedRoute?.route_id === route.route_id}
                  onSelect={() => {
  setSelectedRouteId(route.route_id)
  fetchRouteForecast(route)
}}
                />
              ))}
            </div>

            <div className="map-panel panel">
  <div className="map-panel-heading">
    <div>
      <h2>Route map & weather checkpoints</h2>
      <p>Select a route above to view its weather checkpoints.</p>
    </div>
  </div>

  <div className="map-legend">
    <span><i className="legend-dot legend-low" /> Low</span>
    <span><i className="legend-dot legend-moderate" /> Moderate</span>
    <span><i className="legend-dot legend-high" /> High</span>
    <span><i className="legend-dot legend-severe" /> Severe</span>
    <span><i className="legend-dot legend-no-travel" /> No travel</span>
  </div>

  <RouteMap
  routes={result.routes}
  selectedRouteId={selectedRoute?.route_id}
  forecastCheckpoints={forecastCheckpoints}
/>
</div>

<div className="forecast-panel panel">
  <div className="checkpoint-heading">
    <div>
      <span className="eyebrow">WEATHER FORECAST</span>
      <h2>48-hour route forecast</h2>
      <p>Explore weather conditions along your selected route.</p>
    </div>
    <span className="checkpoint-count">
      {forecastData?.checkpoints?.length || 0} locations
    </span>
  </div>

  {forecastLoading && (
    <div className="loading-panel">
      <RefreshCw className="spin" size={20} />
      <span>Loading 48-hour forecast...</span>
    </div>
  )}

  {forecastError && (
    <div className="error-message">
      <AlertTriangle size={17} />
      {forecastError}
    </div>
  )}

  {forecastData && (
    <>
      <div className="forecast-slider">
        <div className="forecast-slider-label">
          <strong>Hour {forecastHour}</strong>
          <span>
            {forecastData.checkpoints[0]?.forecast[forecastHour]?.forecast_time
              ?.replace('T', ' ') || ''}
          </span>
        </div>

        <input
          type="range"
          min="0"
          max="48"
          step="1"
          value={forecastHour}
          onChange={(event) => setForecastHour(Number(event.target.value))}
        />

        <div className="forecast-range-labels">
          <span>Now · 0h</span>
          <span>24h</span>
          <span>48h</span>
        </div>
      </div>

      
<details className="forecast-details">
  <summary>
    View forecast at all {forecastData.checkpoints.length} checkpoints
  </summary>

  <div className="forecast-checkpoint-list">
    {forecastData.checkpoints.map((checkpoint, index) => {
      const hourly = checkpoint.forecast[forecastHour]

      if (!hourly) return null

      return (
        <div
          className="forecast-checkpoint-row"
          key={checkpoint.checkpoint_id || index}
        >
          <div>
            <strong>Checkpoint {index + 1}</strong>
            <span>
              {checkpoint.latitude.toFixed(3)},
              {' '}
              {checkpoint.longitude.toFixed(3)}
            </span>
          </div>

          <div className="weather-values">
            <span><Wind size={14} /> {hourly.wind_mph} mph</span>
            <span><CloudRain size={14} /> {hourly.rain_in_hr} in/hr</span>
            <span><Cloud size={14} /> {hourly.snow_in_hr} in/hr</span>
          </div>

          <RiskBadge risk={hourly.risk?.overall_risk} />
        </div>
      )
    })}
  </div>
</details>

    </>
  )}
</div>

            {selectedRoute && (
              <div className="checkpoint-panel panel">
                <div className="checkpoint-heading">
                  <div>
                    <span className="eyebrow">WEATHER BREAKDOWN</span>
                    <h2>{selectedRoute.route_id.replace('_', ' ').toUpperCase()} checkpoints</h2>
                    <p>Forecast conditions at estimated truck arrival times.</p>
                  </div>
                  <span className="checkpoint-count">
                    {selectedRoute.checkpoints?.length || 0} checkpoints
                  </span>
                </div>

                <div className="checkpoint-table-header">
                  <span>LOCATION</span>
                  <span>EST. ARRIVAL</span>
                  <span>WEATHER</span>
                  <span>RISK</span>
                </div>

                <div className="checkpoint-list">
                  {selectedRoute.checkpoints?.map((checkpoint, index) => (
                    <WeatherDetails key={`${selectedRoute.route_id}-${index}`} checkpoint={checkpoint} />
                  ))}
                </div>
              </div>
            )}
          </section>
        )}

        {!result && !loading && (
          <section className="empty-state">
            <div className="empty-icon"><Route size={25} /></div>
            <h3>Your route analysis will appear here</h3>
            <p>Enter your trip details above and select Analyze routes to get started.</p>
          </section>
        )}

        <footer className="footer">
          <span>SPOTTER WEATHER-AWARE ROUTING</span>
          <span>Plan smarter. Drive safer.</span>
        </footer>
      </main>
    </div>
  )
}

export default App
