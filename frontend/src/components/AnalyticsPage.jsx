import { useCallback, useEffect, useState } from 'react'
import { Activity, BarChart3, RefreshCw } from 'lucide-react'
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { apiRequest } from '../lib/api.js'
import { buildAnalyticsQuery, metricFor } from '../lib/analytics.js'

const dateValue = (date) => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
const initialStart = () => { const date = new Date(); date.setDate(date.getDate() - 30); return dateValue(date) }
const inputClass = 'rounded-lg border border-white/[0.08] bg-[#0b1019] px-3 py-2.5 text-xs text-slate-300 outline-none focus:border-cyan-400/40'

function AnalyticsPage() {
  const [filters, setFilters] = useState({ startDate: initialStart(), endDate: dateValue(new Date()), device_id: '', project_id: '' })
  const [devices, setDevices] = useState([])
  const [projects, setProjects] = useState([])
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([apiRequest('/devices'), apiRequest('/projects')]).then(([deviceRows, projectRows]) => {
      setDevices(deviceRows); setProjects(projectRows)
    }).catch(() => {})
  }, [])

  const load = useCallback(async () => {
    setLoading(true); setError('')
    try { setData(await apiRequest(`/analytics/overview?${buildAnalyticsQuery(filters)}`)) }
    catch (err) { setError(err.message || 'Analytics API se data load nahi hua.') }
    finally { setLoading(false) }
  }, [filters])
  useEffect(() => { load() }, [load])

  function setFilter(key, value) {
    setFilters((current) => ({ ...current, [key]: value, ...(key === 'project_id' ? { device_id: '' } : {}) }))
  }
  const scopedDevices = filters.project_id ? devices.filter((device) => String(device.project_id) === filters.project_id) : devices
  const sensors = data?.summary?.sensors || {}
  const temperature = metricFor(sensors, (name) => name.includes('temperature'))
  const humidity = metricFor(sensors, (name) => name.includes('humidity'))
  const battery = metricFor(sensors, (name) => name.includes('battery'))
  const uptimeRows = data?.uptime || []
  const availableUptime = uptimeRows.filter((row) => row.available && row.percent != null)
  const averageUptime = availableUptime.length ? availableUptime.reduce((sum, row) => sum + row.percent, 0) / availableUptime.length : null
  const chartColors = ['#43d9f5', '#a98bff', '#69e5b0', '#ffb86b', '#ff7c9a']

  return <section id="analytics-page" className="mt-10 scroll-mt-24">
    <div className="mb-5 flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><p className="eyebrow"><BarChart3 size={13} /> DATABASE ANALYTICS</p><h2 className="mt-1 text-2xl font-semibold text-white">Advanced Analytics</h2><p className="mt-1 text-xs text-slate-500">Charts aur statistics sirf SQLite readings aur recorded connection events se calculate hote hain.</p></div><button type="button" aria-label="Refresh analytics" onClick={load} disabled={loading} className="icon-button"><RefreshCw size={16} className={loading ? 'animate-spin' : ''} /></button></div>
    <div className="panel-card mb-4 grid gap-2 p-3 sm:grid-cols-2 xl:grid-cols-4">
      <label className="text-[10px] text-slate-500">From<input aria-label="Analytics start date" className={`${inputClass} mt-1 block w-full`} type="date" value={filters.startDate} onChange={(e) => setFilter('startDate', e.target.value)} /></label>
      <label className="text-[10px] text-slate-500">To<input aria-label="Analytics end date" className={`${inputClass} mt-1 block w-full`} type="date" value={filters.endDate} onChange={(e) => setFilter('endDate', e.target.value)} /></label>
      <label className="text-[10px] text-slate-500">Project<select aria-label="Analytics project filter" className={`${inputClass} mt-1 block w-full`} value={filters.project_id} onChange={(e) => setFilter('project_id', e.target.value)}><option value="">All projects</option>{projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}</select></label>
      <label className="text-[10px] text-slate-500">Device<select aria-label="Analytics device filter" className={`${inputClass} mt-1 block w-full`} value={filters.device_id} onChange={(e) => setFilter('device_id', e.target.value)}><option value="">All devices</option>{scopedDevices.map((device) => <option key={device.id} value={device.id}>{device.name}</option>)}</select></label>
    </div>
    {error && <p role="alert" className="mb-4 rounded-lg border border-rose-300/15 bg-rose-300/[0.04] p-3 text-xs text-rose-200">{error}</p>}
    <div className="mb-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
      <Stat label="Stored readings" value={loading ? '—' : data?.summary?.total_readings ?? 0} detail={data?.summary?.truncated ? 'Charts show most recent selected readings' : 'Selected time range'} />
      <Stat label="Average temperature" value={loading ? '—' : temperature ? `${temperature.average.toFixed(1)} ${temperature.unit}` : 'Unavailable'} detail={temperature ? `${temperature.count} stored samples` : 'No temperature history'} />
      <Stat label="Average humidity" value={loading ? '—' : humidity ? `${humidity.average.toFixed(1)} ${humidity.unit}` : 'Unavailable'} detail={humidity ? `${humidity.count} stored samples` : 'No humidity history'} />
      <Stat label="Battery history" value={loading ? '—' : battery ? `${battery.average.toFixed(1)} ${battery.unit}` : 'Unavailable'} detail={battery ? `${battery.count} stored samples` : 'No battery readings'} />
      <Stat label="Observed uptime" value={loading ? '—' : averageUptime == null ? 'Unavailable' : `${averageUptime.toFixed(1)}%`} detail={averageUptime == null ? 'No recorded connection interval' : `${availableUptime.length} device(s) with history`} />
    </div>
    {loading && <div className="panel-card p-10 text-center text-xs text-slate-500">Database analytics load ho rahi hai…</div>}
    {!loading && !error && data?.summary?.total_readings === 0 && <div className="panel-card mb-4 p-7 text-center text-xs text-slate-500">Selected dates/device/project mein telemetry readings nahi hain.</div>}
    {!loading && !error && data && <>
      <div className="mb-4 grid gap-4 xl:grid-cols-2">
        {Object.entries(data.series).filter(([name]) => /temperature|humid|battery/i.test(name)).map(([sensor, rows], index) => <ChartCard key={sensor} title={`${sensor.replaceAll('_', ' ')} history`} data={rows} color={chartColors[index % chartColors.length]} />)}
      </div>
      <div className="mb-4 grid gap-4 xl:grid-cols-2">
        <article className="panel-card chart-card"><div className="mb-4 flex items-center gap-2"><BarChart3 size={15} className="text-cyan-200" /><h3 className="text-sm font-semibold text-white">Telemetry volume by day</h3></div>{data.telemetry_volume.length ? <div className="h-56"><ResponsiveContainer width="100%" height="100%"><BarChart data={data.telemetry_volume}><CartesianGrid stroke="rgba(148,163,184,0.08)" vertical={false} /><XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 9 }} /><YAxis allowDecimals={false} tick={{ fill: '#64748b', fontSize: 9 }} /><Tooltip /><Bar dataKey="count" fill="#43d9f5" radius={[4,4,0,0]} /></BarChart></ResponsiveContainer></div> : <Empty>No recorded readings in this range.</Empty>}</article>
        <article className="panel-card chart-card"><div className="mb-4 flex items-center gap-2"><Activity size={15} className="text-violet-200" /><h3 className="text-sm font-semibold text-white">Device communication activity</h3></div>{data.communication_activity.length ? <div className="h-56"><ResponsiveContainer width="100%" height="100%"><LineChart data={data.communication_activity}><CartesianGrid stroke="rgba(148,163,184,0.08)" vertical={false} /><XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 9 }} /><YAxis allowDecimals={false} tick={{ fill: '#64748b', fontSize: 9 }} /><Tooltip /><Line type="monotone" dataKey="count" stroke="#a98bff" strokeWidth={2} dot={false} /></LineChart></ResponsiveContainer></div> : <Empty>Communication-event tracking started with Phase 4; no events in this selected range.</Empty>}</article>
      </div>
      <article className="panel-card p-4 sm:p-5"><h3 className="text-sm font-semibold text-white">Device health overview</h3><p className="mt-1 text-[10px] text-slate-600">Registry-reported current status; uptime needs stored connection transitions.</p><div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">{Object.entries(data.summary.device_status).map(([status, count]) => <Stat key={status} label={`${status} devices`} value={count} detail="Current registry status" />)}</div><p className="mt-3 text-[10px] text-slate-600">{data.uptime_notice}</p><div className="mt-2 flex flex-wrap gap-2">{uptimeRows.map((row) => <span key={row.device_id} className="rounded-full border border-white/[0.07] px-2.5 py-1 text-[10px] text-slate-400">Device #{row.device_id}: {row.available ? `${row.percent}% observed` : 'uptime unavailable'}</span>)}</div></article>
    </>}
  </section>
}

function ChartCard({ title, data, color }) {
  const points = data.map((row) => ({ ...row, time: new Date(row.timestamp).toLocaleString() }))
  return <article className="panel-card chart-card"><div className="mb-3"><h3 className="text-sm font-semibold capitalize text-white">{title}</h3><p className="text-[10px] text-slate-600">Actual stored API/MQTT readings</p></div>{points.length ? <div className="h-56"><ResponsiveContainer width="100%" height="100%"><AreaChart data={points}><defs><linearGradient id={`analytic-${title.replaceAll(' ', '-')}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={color} stopOpacity={0.25} /><stop offset="100%" stopColor={color} stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="rgba(148,163,184,0.08)" vertical={false} /><XAxis dataKey="time" tick={{ fill: '#64748b', fontSize: 9 }} hide={points.length > 30} /><YAxis tick={{ fill: '#64748b', fontSize: 9 }} /><Tooltip labelFormatter={(label) => label} /><Area type="monotone" dataKey="value" stroke={color} fill={`url(#analytic-${title.replaceAll(' ', '-')})`} dot={false} /></AreaChart></ResponsiveContainer></div> : <Empty>No stored readings for this sensor.</Empty>}</article>
}

function Stat({ label, value, detail }) { return <div className="panel-card px-4 py-3.5"><p className="text-[10px] uppercase tracking-wider text-slate-600">{label}</p><p className="mt-1 text-lg font-semibold text-white">{value}</p><p className="mt-1 text-[9px] text-slate-600">{detail}</p></div> }
function Empty({ children }) { return <p className="grid h-56 place-items-center text-xs text-slate-500">{children}</p> }

export default AnalyticsPage
