import { useCallback, useEffect, useState } from 'react'
import { Activity, ArrowLeft, ArrowRight, RefreshCw } from 'lucide-react'
import { apiRequest } from '../lib/api.js'
import { buildActivityQuery, EVENT_LABELS, localDateBounds } from '../lib/activity.js'

const PAGE_SIZE = 25

export function ActivityFeed({ onNavigate = () => {} }) {
  const [items, setItems] = useState([])
  const [state, setState] = useState('loading')
  useEffect(() => {
    let active = true
    const load = async () => {
      try {
        const page = await apiRequest('/activity?limit=6&offset=0')
        if (active) { setItems(page.items); setState('ready') }
      } catch { if (active) setState('error') }
    }
    load()
    const timer = window.setInterval(load, 30000)
    return () => { active = false; window.clearInterval(timer) }
  }, [])
  return <section className="panel-card p-4 sm:p-5" aria-labelledby="recent-activity-heading">
    <div className="mb-3 flex items-center justify-between gap-3"><div><p className="eyebrow"><Activity size={13} /> RECENT ACTIVITY</p><h3 id="recent-activity-heading" className="mt-1 text-sm font-semibold text-white">Latest recorded events</h3></div><a href="#activity-page" onClick={() => onNavigate('activity')} className="text-link">Activity history ↗</a></div>
    {state === 'loading' && <p className="py-4 text-xs text-slate-500">Loading activity…</p>}
    {state === 'error' && <p role="alert" className="py-4 text-xs text-rose-300">Activity API unavailable.</p>}
    {state === 'ready' && items.length === 0 && <p className="py-4 text-xs text-slate-500">No activity has been recorded yet.</p>}
    {state === 'ready' && items.length > 0 && <div className="divide-y divide-white/[0.05]">{items.map((event) => <ActivityRow key={event.id} event={event} compact />)}</div>}
  </section>
}

function ActivityRow({ event, compact = false }) {
  const severityClass = event.severity === 'critical' || event.severity === 'warning' ? 'text-amber-200' : 'text-cyan-200'
  return <article className={`flex items-start gap-3 ${compact ? 'py-2.5' : 'rounded-xl border border-white/[0.06] bg-white/[0.015] p-3 sm:p-4'}`}>
    <span className={`mt-0.5 h-2 w-2 shrink-0 rounded-full bg-current ${severityClass}`} aria-hidden="true" />
    <div className="min-w-0 flex-1"><div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1"><p className="text-xs font-medium text-slate-200">{EVENT_LABELS[event.event_type] || event.event_type.replaceAll('.', ' ')}</p><time className="text-[10px] text-slate-600" dateTime={event.timestamp}>{new Date(event.timestamp).toLocaleString()}</time></div><p className="mt-1 text-[11px] leading-5 text-slate-400">{event.description}</p><p className="mt-1 text-[9px] uppercase tracking-wide text-slate-600">{event.source}{event.device_id ? ` · Device #${event.device_id}` : ''}{event.project_id ? ` · Project #${event.project_id}` : ''}</p></div>
  </article>
}

function ActivityHistory() {
  const [events, setEvents] = useState([])
  const [projects, setProjects] = useState([])
  const [devices, setDevices] = useState([])
  const [total, setTotal] = useState(0)
  const [offset, setOffset] = useState(0)
  const [filters, setFilters] = useState({ event_type: '', device_id: '', project_id: '', startDate: '', endDate: '' })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const refresh = useCallback(async () => {
    setLoading(true); setError('')
    try {
      const dates = localDateBounds(filters.startDate, filters.endDate)
      const query = buildActivityQuery({ event_type: filters.event_type, device_id: filters.device_id, project_id: filters.project_id, ...dates }, { limit: PAGE_SIZE, offset })
      const page = await apiRequest(`/activity?${query}`)
      setEvents(page.items); setTotal(page.total)
    } catch (err) { setError(err.message || 'Activity history load nahi hui.') }
    finally { setLoading(false) }
  }, [filters, offset])

  useEffect(() => {
    Promise.all([apiRequest('/projects'), apiRequest('/devices?include_archived=true')])
      .then(([projectRows, deviceRows]) => { setProjects(projectRows); setDevices(deviceRows) })
      .catch(() => {})
  }, [])
  useEffect(() => {
    refresh()
    const timer = window.setInterval(refresh, 30000)
    return () => window.clearInterval(timer)
  }, [refresh])

  function setFilter(key, value) { setOffset(0); setFilters((current) => ({ ...current, [key]: value })) }
  const fieldClass = 'rounded-lg border border-white/[0.08] bg-[#0b1019] px-3 py-2.5 text-xs text-slate-300 outline-none focus:border-cyan-400/40'
  return <section id="activity-page" className="mt-10 scroll-mt-24">
    <div className="mb-5 flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><p className="eyebrow"><Activity size={13} /> AUDIT TRAIL</p><h2 className="mt-1 text-2xl font-semibold text-white">Activity History</h2><p className="mt-1 text-xs text-slate-500">SQLite mein waqai record kiye gaye events; koi demo event generate nahi hota.</p></div><button type="button" aria-label="Refresh activity" onClick={refresh} disabled={loading} className="icon-button"><RefreshCw size={16} className={loading ? 'animate-spin' : ''} /></button></div>
    <div className="panel-card mb-4 grid gap-2 p-3 sm:grid-cols-2 xl:grid-cols-5">
      <select aria-label="Filter activity type" className={fieldClass} value={filters.event_type} onChange={(e) => setFilter('event_type', e.target.value)}><option value="">All event types</option>{Object.entries(EVENT_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select>
      <select aria-label="Filter activity device" className={fieldClass} value={filters.device_id} onChange={(e) => setFilter('device_id', e.target.value)}><option value="">All devices</option>{devices.map((device) => <option key={device.id} value={device.id}>{device.name}</option>)}</select>
      <select aria-label="Filter activity project" className={fieldClass} value={filters.project_id} onChange={(e) => setFilter('project_id', e.target.value)}><option value="">All projects</option>{projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}</select>
      <input aria-label="Activity from date" className={fieldClass} type="date" value={filters.startDate} onChange={(e) => setFilter('startDate', e.target.value)} />
      <input aria-label="Activity to date" className={fieldClass} type="date" value={filters.endDate} onChange={(e) => setFilter('endDate', e.target.value)} />
    </div>
    {loading && <div className="panel-card p-8 text-center text-xs text-slate-500">Loading stored activity…</div>}
    {error && !loading && <div role="alert" className="panel-card p-5 text-sm text-rose-300">{error}</div>}
    {!loading && !error && events.length === 0 && <div className="panel-card p-8 text-center text-xs text-slate-500">In filters ke liye koi recorded activity nahi mili.</div>}
    {!loading && !error && events.length > 0 && <><div className="space-y-2">{events.map((event) => <ActivityRow key={event.id} event={event} />)}</div><div className="mt-4 flex items-center justify-between gap-3 text-xs text-slate-500"><span>{total.toLocaleString()} events · {offset + 1}–{Math.min(offset + events.length, total)}</span><div className="flex gap-2"><button type="button" className="icon-button h-8 w-8" aria-label="Previous activity page" disabled={offset === 0 || loading} onClick={() => setOffset((value) => Math.max(0, value - PAGE_SIZE))}><ArrowLeft size={14} /></button><button type="button" className="icon-button h-8 w-8" aria-label="Next activity page" disabled={offset + PAGE_SIZE >= total || loading} onClick={() => setOffset((value) => value + PAGE_SIZE)}><ArrowRight size={14} /></button></div></div></>}
  </section>
}

export default ActivityHistory
