import { useCallback, useEffect, useMemo, useState } from 'react'
import { apiRequest } from './api.js'

const toChartRows = (rows) => rows.slice().reverse().map((row) => ({
  time: new Date(row.recorded_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
  sensor_type: row.sensor_type,
  value: row.value,
  device_id: row.device_id,
  source: row.source || 'api',
}))

export function useDashboardData() {
  const [devices, setDevices] = useState([])
  const [readings, setReadings] = useState([])
  const [alerts, setAlerts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [live, setLive] = useState(false)

  const refresh = useCallback(async () => {
    setError('')
    try {
      const [deviceRows, readingRows, alertRows] = await Promise.all([
        apiRequest('/devices'),
        apiRequest('/sensors/readings?limit=200'),
        apiRequest('/alerts?limit=100'),
      ])
      setDevices(deviceRows)
      setReadings(toChartRows(readingRows))
      setAlerts(alertRows)
    } catch (loadError) {
      setError(loadError.message || 'Dashboard data could not be loaded from the API.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refresh()
    const socketUrl = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/sensors`
    const socket = new WebSocket(socketUrl)
    socket.onopen = () => setLive(true)
    socket.onclose = () => setLive(false)
    socket.onerror = () => setLive(false)
    socket.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data)
        if (message.type !== 'sensor_reading.created' || !message.data) return
        const row = message.data
        setReadings((current) => [...current, {
          time: new Date(row.recorded_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          sensor_type: row.sensor_type,
          value: row.value,
          device_id: row.device_id,
          source: row.source || 'api',
        }].slice(-200))
      } catch { /* Ignore malformed events from non-reading clients. */ }
    }
    const poll = window.setInterval(refresh, 30000)
    return () => { window.clearInterval(poll); socket.close() }
  }, [refresh])

  const latestByDevice = useMemo(() => {
    const latest = new Map()
    for (const reading of readings) {
      const values = latest.get(reading.device_id) || {}
      if (reading.sensor_type.toLowerCase().includes('temp')) values.temperature = reading.value
      if (reading.sensor_type.toLowerCase().includes('humid')) values.humidity = reading.value
      latest.set(reading.device_id, values)
    }
    return latest
  }, [readings])

  const chartReadings = useMemo(() => {
    const grouped = new Map()
    for (const reading of readings) {
      const item = grouped.get(reading.time) || { time: reading.time }
      const key = reading.sensor_type.toLowerCase().includes('temp') ? 'temperature'
        : reading.sensor_type.toLowerCase().includes('humid') ? 'humidity' : null
      if (key) item[key] = reading.value
      if (key) {
        const sourceKey = `${key}_source`
        item[sourceKey] = item[sourceKey] && item[sourceKey] !== reading.source
          ? 'mixed'
          : reading.source
      }
      grouped.set(reading.time, item)
    }
    return [...grouped.values()].filter((item) => item.temperature !== undefined || item.humidity !== undefined)
  }, [readings])

  return { devices, readings: chartReadings, latestByDevice, alerts, loading, error, live, refresh }
}
