import { useEffect, useMemo, useState } from 'react'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { ArrowLeft, Thermometer } from 'lucide-react'

function DeviceDetailsPanel({
  device, adapter, latestTelemetry = [], alerts = [], connectionHistory = [],
  loading, error, readings = [], readingsLoading = false, readingsError = '',
  onClose, onFilter, initialStart = '', initialEnd = '',
}) {
  const [start, setStart] = useState(initialStart)
  const [end, setEnd] = useState(initialEnd)
  const [live, setLive] = useState(false)
  const [liveReadings, setLiveReadings] = useState([])
  useEffect(() => { setStart(initialStart); setEnd(initialEnd) }, [initialStart, initialEnd])
  useEffect(() => {
    if (!device?.id) return undefined
    const url = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/sensors`
    const socket = new WebSocket(url)
    socket.onopen = () => setLive(true)
    socket.onclose = () => setLive(false)
    socket.onerror = () => setLive(false)
    socket.onmessage = (message) => {
      try {
        const event = JSON.parse(message.data)
        if (event.type === 'sensor_reading.created' && event.data?.device_id === device.id) {
          setLiveReadings((current) => [event.data, ...current].slice(0, 50))
        }
      } catch { /* Ignore unrelated or malformed socket events. */ }
    }
    return () => socket.close()
  }, [device?.id])

  const mergedReadings = useMemo(() => {
    const seen = new Set()
    return [...liveReadings, ...readings].filter((row) => {
      const key = row.id || `${row.device_id}-${row.sensor_type}-${row.recorded_at}`
      if (seen.has(key)) return false
      seen.add(key)
      return true
    }).sort((a, b) => Date.parse(b.recorded_at) - Date.parse(a.recorded_at)).slice(0, 50)
  }, [liveReadings, readings])
  const latestRows = useMemo(() => {
    const latest = new Map()
    for (const row of [...liveReadings, ...latestTelemetry].sort((a, b) => Date.parse(b.recorded_at) - Date.parse(a.recorded_at))) {
      if (!latest.has(row.sensor_type)) latest.set(row.sensor_type, row)
    }
    return [...latest.values()]
  }, [latestTelemetry, liveReadings])
  const grouped = useMemo(() => {
    const values = new Map()
    for (const reading of mergedReadings.slice().reverse()) {
      const rows = values.get(reading.sensor_type) || []
      rows.push({ time: new Date(reading.recorded_at).toLocaleString(), value: reading.value })
      values.set(reading.sensor_type, rows)
    }
    return [...values.entries()]
  }, [mergedReadings])

  return <section aria-labelledby="device-details-title" className="panel-card mx-auto w-full max-w-5xl p-5 sm:p-7">
    <div className="mb-6 flex flex-col gap-4 border-b border-white/[0.07] pb-5 sm:flex-row sm:items-center sm:justify-between"><div><button type="button" onClick={onClose} className="mb-4 inline-flex items-center gap-1.5 text-xs font-medium text-cyan-200 hover:text-cyan-100"><ArrowLeft size={14} />Back to device registry</button><p className="eyebrow">DEVICE DETAILS</p><h3 id="device-details-title" className="mt-1 text-xl font-semibold text-white">{device?.name || 'Device details'}</h3></div><span className={'rounded-full border px-3 py-1.5 text-[10px] uppercase tracking-wider ' + (live ? 'border-emerald-300/15 bg-emerald-300/[0.05] text-emerald-200' : 'border-white/[0.07] bg-white/[0.025] text-slate-500')}>{live ? 'WebSocket live' : 'Historical data'}</span></div>
    {loading && <p className="py-10 text-center text-sm text-slate-500">Loading device overview…</p>}
    {error && <p role="alert" className="rounded-lg border border-rose-400/15 bg-rose-400/5 p-3 text-sm text-rose-300">{error}</p>}
    {!loading && !error && device && <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4 rounded-xl border border-white/[0.07] bg-white/[0.02] p-4"><div><p className="text-[10px] uppercase tracking-wider text-slate-600">Device ID #{device.id}</p><h4 className="mt-1 text-lg font-semibold text-white">{device.name}</h4><p className="mt-1 text-xs capitalize text-slate-500">{device.category.replaceAll('_', ' ')} · {device.device_type}</p></div><span className={'status-pill ' + (device.status === 'online' ? 'status-online' : device.status === 'offline' ? 'status-offline' : 'border border-amber-300/15 bg-amber-300/5 text-amber-200')}>{device.status}</span></div>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3"><Info label="Project" value={device.project?.name || 'Unassigned'} /><Info label="Protocol" value={device.connection_protocol.replaceAll('_', ' ')} /><Info label="Adapter" value={`${adapter?.name || 'Not configured'} · ${(adapter?.mode || 'unavailable').replaceAll('_', ' ')}`} /><Info label="Last seen" value={device.last_seen_at ? new Date(device.last_seen_at).toLocaleString() : 'Not yet reported'} /><Info label="Manufacturer / model" value={[device.manufacturer, device.model].filter(Boolean).join(' · ') || 'Not specified'} /><Info label="Location" value={device.location || 'Not specified'} /></div>
      <div><div className="mb-2 flex items-center gap-2"><Thermometer size={15} className="text-cyan-200" /><h4 className="text-xs font-semibold text-slate-300">Latest available telemetry</h4></div>{latestRows.length ? <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">{latestRows.map((row) => <div key={row.sensor_type} className="panel-card px-3.5 py-3"><p className="text-[10px] capitalize text-slate-500">{row.sensor_type.replaceAll('_', ' ')}</p><p className="mt-1 text-lg font-semibold text-white">{row.value} <span className="text-xs font-normal text-slate-500">{row.unit}</span></p><p className="mt-1 text-[9px] text-slate-600">{row.source === 'mqtt' ? 'MQTT' : 'API'} · {new Date(row.recorded_at).toLocaleString()}</p></div>)}</div> : <p className="panel-card p-4 text-xs text-slate-500">No telemetry has been stored for this device.</p>}</div>
      <div><div className="mb-3 flex flex-wrap items-center justify-between gap-3"><div><h4 className="text-xs font-semibold text-slate-300">Telemetry history</h4><p className="mt-1 text-[10px] text-slate-600">Filtered readings · latest 50 · source shown per row</p></div><form className="flex flex-wrap items-end gap-2" onSubmit={(event) => { event.preventDefault(); onFilter?.(start, end) }}><label className="text-[9px] text-slate-600">From<input aria-label="Device history start date" type="date" className="mt-1 block rounded border border-white/10 bg-[#0b1019] px-2 py-1.5 text-[10px] text-slate-300" value={start} onChange={(event) => setStart(event.target.value)} /></label><label className="text-[9px] text-slate-600">To<input aria-label="Device history end date" type="date" className="mt-1 block rounded border border-white/10 bg-[#0b1019] px-2 py-1.5 text-[10px] text-slate-300" value={end} onChange={(event) => setEnd(event.target.value)} /></label><button type="submit" className="rounded-lg bg-cyan-400 px-3 py-2 text-[10px] font-semibold text-slate-950">Apply</button></form></div>
        {readingsLoading && <p className="py-3 text-xs text-slate-500">Loading history…</p>}{readingsError && <p role="alert" className="py-3 text-xs text-rose-300">{readingsError}</p>}
        {!readingsLoading && !readingsError && mergedReadings.length === 0 && <p className="rounded-lg border border-white/[0.06] p-4 text-xs text-slate-500">No readings match this time range.</p>}
        {!readingsLoading && !readingsError && mergedReadings.length > 0 && <>
          <div className="mb-3 grid gap-3 xl:grid-cols-2">{grouped.map(([sensor, points], index) => <article key={sensor} className="panel-card p-3"><h5 className="mb-2 text-xs capitalize text-slate-300">{sensor.replaceAll('_', ' ')}</h5><div className="h-40"><ResponsiveContainer width="100%" height="100%"><AreaChart data={points}><CartesianGrid stroke="rgba(148,163,184,0.08)" vertical={false} /><XAxis dataKey="time" hide /><YAxis width={38} tick={{ fill: '#64748b', fontSize: 9 }} /><Tooltip /><Area type="monotone" dataKey="value" stroke={['#43d9f5','#a98bff','#69e5b0','#ffb86b'][index % 4]} fillOpacity={0.12} dot={false} /></AreaChart></ResponsiveContainer></div></article>)}</div>
          <div className="overflow-x-auto rounded-lg border border-white/[0.07]"><table className="w-full min-w-[560px] text-left text-xs"><thead className="bg-white/[0.025] text-[10px] uppercase tracking-wider text-slate-500"><tr><th className="px-3 py-2">Sensor</th><th className="px-3 py-2">Reading</th><th className="px-3 py-2">Source</th><th className="px-3 py-2">Recorded</th></tr></thead><tbody>{mergedReadings.map((row, index) => <tr key={row.id || `${row.sensor_type}-${row.recorded_at}-${index}`} className="border-t border-white/[0.055] text-slate-300"><td className="px-3 py-2 capitalize">{row.sensor_type.replaceAll('_', ' ')}</td><td className="px-3 py-2">{row.value} {row.unit}</td><td className="px-3 py-2"><span className={'rounded-full px-2 py-1 text-[10px] ' + (row.source === 'mqtt' ? 'bg-cyan-300/10 text-cyan-200' : 'bg-slate-300/10 text-slate-300')}>{row.source === 'mqtt' ? 'MQTT' : 'API'}</span></td><td className="px-3 py-2 text-slate-500">{new Date(row.recorded_at).toLocaleString()}</td></tr>)}</tbody></table></div>
        </>}
      </div>
      <div className="grid gap-4 xl:grid-cols-2"><section><h4 className="mb-2 text-xs font-semibold text-slate-300">Connection history</h4>{connectionHistory.length ? <div className="space-y-2">{connectionHistory.map((event) => <div key={event.id} className="rounded-lg border border-white/[0.06] px-3 py-2"><p className="text-xs text-slate-300">{event.event_type === 'device.connected' ? 'Connected' : 'Disconnected'} · {event.source}</p><time className="text-[10px] text-slate-600">{new Date(event.timestamp).toLocaleString()}</time></div>)}</div> : <p className="rounded-lg border border-white/[0.06] p-3 text-xs text-slate-500">No connection transitions recorded yet; uptime is unavailable.</p>}</section><section><h4 className="mb-2 text-xs font-semibold text-slate-300">Related alerts</h4>{alerts.length ? <div className="space-y-2">{alerts.map((alert) => <div key={alert.id} className="rounded-lg border border-white/[0.06] px-3 py-2"><div className="flex justify-between gap-2"><p className="text-xs text-slate-300">{alert.title}</p><span className="text-[10px] capitalize text-slate-500">{alert.severity} · {alert.status}</span></div><p className="mt-1 text-[10px] text-slate-500">{alert.message}</p></div>)}</div> : <p className="rounded-lg border border-white/[0.06] p-3 text-xs text-slate-500">No alerts associated with this device.</p>}</section></div>
      <p className="text-[10px] leading-5 text-slate-600">Only sensor fields present in stored telemetry are shown. Unsupported battery or signal measurements remain absent. Device credentials are never returned.</p>
    </div>}
  </section>
}

function Info({ label, value }) { return <div className="rounded-lg border border-white/[0.06] bg-white/[0.02] px-3 py-2.5"><p className="text-[10px] uppercase tracking-wider text-slate-600">{label}</p><p className="mt-1 break-words text-sm capitalize text-slate-200">{value}</p></div> }

export default DeviceDetailsPanel
