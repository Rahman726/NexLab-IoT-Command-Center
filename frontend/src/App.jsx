import { lazy, Suspense, useMemo, useState } from 'react'
import { AnimatePresence } from 'framer-motion'
import { BarChart3, Bell, CalendarDays, ChevronDown, Menu, Search, ShieldCheck, Sparkles, Wifi } from 'lucide-react'
import Sidebar from './components/Sidebar.jsx'
import MetricCard from './components/MetricCard.jsx'
import DeviceCard from './components/DeviceCard.jsx'
import ControlPanel from './components/ControlPanel.jsx'
import AlertsPanel from './components/AlertsPanel.jsx'
import DeviceRegistry from './components/DeviceRegistry.jsx'
import ProjectManager from './components/ProjectManager.jsx'
import ActivityHistory, { ActivityFeed } from './components/ActivityHistory.jsx'
import { initialControls } from './data/mockData.js'
import { useDashboardData } from './lib/useDashboardData.js'
import { useMqttStatus } from './lib/useMqttStatus.js'

const SensorChart = lazy(() => import('./components/SensorChart.jsx'))
const AnalyticsPage = lazy(() => import('./components/AnalyticsPage.jsx'))

function App() {
  const { devices: apiDevices, readings, latestByDevice, alerts: apiAlerts, loading, error, live, refresh } = useDashboardData()
  const mqtt = useMqttStatus()
  const devices = apiDevices.map((device) => {
    const reading = latestByDevice.get(device.id) || {}
    return { ...device, type: device.category, online: device.status === 'online', signal: null, battery: null,
      temperature: reading.temperature, humidity: reading.humidity, location: device.location || 'Location not set' }
  })
  const [controls, setControls] = useState(initialControls)
  const [query, setQuery] = useState('')
  const [activeNav, setActiveNav] = useState('dashboard')
  const [mobileOpen, setMobileOpen] = useState(false)
  const onlineCount = apiDevices.filter((device) => device.status === 'online').length
  const offlineCount = apiDevices.filter((device) => device.status === 'offline').length
  const unknownCount = apiDevices.filter((device) => device.status === 'unknown').length
  const activeAlertCount = apiAlerts.filter((alert) => alert.status !== 'resolved').length

  const averages = useMemo(() => {
    const temperature = readings.filter((reading) => reading.temperature !== undefined).map((reading) => reading.temperature)
    const humidity = readings.filter((reading) => reading.humidity !== undefined).map((reading) => reading.humidity)
    return {
      temperature: temperature.length ? temperature.at(-1) : null,
      humidity: humidity.length ? humidity.at(-1) : null,
    }
  }, [readings])
  const visibleDevices = devices.filter((device) =>
    (device.name + ' ' + device.location).toLowerCase().includes(query.toLowerCase()))
  const navigate = (id) => { setActiveNav(id); setMobileOpen(false) }
  const toggleControl = (id) => setControls((current) => ({ ...current, [id]: !current[id] }))

  return (
    <div className="app-shell min-h-screen text-slate-100">
      {mobileOpen && <button className="mobile-scrim lg:hidden" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
      <Sidebar activeNav={activeNav} onNavigate={navigate} mobileOpen={mobileOpen} onClose={() => setMobileOpen(false)} />
      <main className="main-area min-h-screen lg:ml-[252px]">
        <header className="topbar sticky top-0 z-30 flex h-[76px] items-center justify-between gap-4 px-4 sm:px-7 xl:px-10">
          <div className="flex min-w-0 items-center gap-3">
            <button className="icon-button lg:hidden" aria-label="Open navigation" onClick={() => setMobileOpen(true)}><Menu size={19} /></button>
            <div className="min-w-0"><p className="eyebrow hidden sm:block">NEXLAB / CONTROL ROOM</p><h1 className="truncate text-[17px] font-semibold tracking-[-0.03em] text-white sm:text-lg">IoT Command Center</h1></div>
          </div>
          <div className="flex items-center gap-2 sm:gap-3">
            <label className="search-box hidden md:flex"><Search size={16} className="shrink-0 text-slate-500" /><input aria-label="Search devices" placeholder="Search devices..." value={query} onChange={(event) => setQuery(event.target.value)} /><kbd>⌘ K</kbd></label>
            <div className="simulation-pill" title="Control switches are local preview only"><span className="pulse-dot" /><span className="hidden sm:inline">Preview controls</span><span className="sm:hidden">Preview</span></div>
            <div className="simulation-pill" role="status" aria-live="polite" title="MQTT broker connection state">
              <span className={'pulse-dot ' + (mqtt?.connected ? '' : 'opacity-40')} />
              <span className="hidden sm:inline">{mqtt?.connected ? 'MQTT connected' : mqtt?.state === 'connecting' ? 'MQTT connecting' : mqtt?.state === 'error' ? 'MQTT error' : mqtt?.state === 'unavailable' ? 'MQTT unavailable' : 'MQTT disabled'}</span>
              <span className="sm:hidden">{mqtt?.connected ? 'MQTT' : 'MQTT off'}</span>
            </div>
            <button className="icon-button relative" aria-label="Notifications"><Bell size={18} /><span className="notification-dot" /></button>
            <button className="profile-chip hidden sm:flex" aria-label="Demo profile"><span className="avatar">NC</span><span className="hidden text-left md:block"><strong>Demo operator</strong><small>Local preview</small></span><ChevronDown size={14} className="text-slate-500" /></button>
          </div>
        </header>

        <div className="content-wrap mx-auto w-full max-w-[1600px] px-4 pb-12 pt-7 sm:px-7 xl:px-10">
          <section id="dashboard" className="scroll-mt-24">
            <div className="hero-row mb-7 flex flex-col justify-between gap-5 md:flex-row md:items-end">
              <div><div className="eyebrow mb-2"><Sparkles size={13} /> SYSTEM OVERVIEW</div><h2 className="text-3xl font-semibold tracking-[-0.055em] text-white sm:text-[34px]">Your IoT environment, <span className="text-gradient">at a glance.</span></h2><p className="mt-2 max-w-xl text-sm leading-6 text-slate-400">Registry, telemetry and alerts load from the local API. Live readings arrive over WebSocket.</p></div>
              <div className="date-chip"><CalendarDays size={15} /><span>{new Date().toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric' })}</span><span className="date-separator" /><Wifi size={14} className="text-cyan-300" /><span>All systems nominal</span></div>
            </div>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <MetricCard label="Total devices" value={loading ? '—' : String(devices.length)} unit="devices" change="Database registry" icon="devices" tone="cyan" />
              <MetricCard label="Online devices" value={loading ? '—' : String(onlineCount)} unit={'of ' + devices.length} change="Reported registry status" icon="online" tone="green" />
              <MetricCard label="Offline devices" value={loading ? '—' : String(offlineCount)} unit="devices" change="Reported registry status" icon="offline" tone="orange" />
              <MetricCard label="Unknown status" value={loading ? '—' : String(unknownCount)} unit="devices" change="Status not reported" icon="unknown" tone="violet" />
              <MetricCard label="Active alerts" value={loading ? '—' : String(activeAlertCount)} unit="open / acknowledged" change="Unresolved API alerts" icon="alerts" tone="orange" />
              <MetricCard label="Backend status" value={loading ? '—' : error ? 'Offline' : 'Connected'} unit="API" change="Health via API requests" icon="backend" tone={error ? 'orange' : 'green'} />
              <MetricCard label="Latest temperature" value={averages.temperature == null ? '—' : averages.temperature.toFixed(1)} unit="°C" change="Latest stored telemetry" icon="temperature" tone="orange" />
              <MetricCard label="Latest humidity" value={averages.humidity == null ? '—' : averages.humidity.toFixed(0)} unit="%" change="Latest stored telemetry" icon="humidity" tone="violet" />
            </div>
            {error && <p role="alert" className="mt-3 rounded-lg border border-rose-300/15 bg-rose-300/[0.04] p-3 text-xs text-rose-200">Backend data unavailable: {error}</p>}
          </section>

          <section id="dashboard-telemetry" className="mt-7 scroll-mt-24">
            <div className="section-heading mb-4"><div><p className="eyebrow">ENVIRONMENTAL TELEMETRY</p><h3>Sensor analytics</h3></div><div className="live-label"><span className="pulse-dot" /> {live ? 'WebSocket live' : 'Historical API data'}</div></div>
            <div className="grid gap-4 xl:grid-cols-2">
              {loading && <div className="panel-card chart-card grid place-items-center text-xs text-slate-500">Loading readings from API…</div>}
              {!loading && readings.length === 0 && <div className="panel-card chart-card grid place-items-center text-xs text-slate-500">No historical sensor readings yet.</div>}
              {!loading && readings.length > 0 && <>
              <Suspense fallback={<div className="panel-card chart-card grid place-items-center text-xs text-slate-500">Loading charts…</div>}>
                {readings.some((item) => item.temperature !== undefined) && <SensorChart title="Temperature" subtitle="Stored sensor readings" unit="°C" dataKey="temperature" data={readings} color="#43d9f5" gradientId="tempGradient" icon="temperature" />}
                {readings.some((item) => item.humidity !== undefined) && <SensorChart title="Humidity" subtitle="Stored sensor readings" unit="%" dataKey="humidity" data={readings} color="#a98bff" gradientId="humidityGradient" icon="humidity" />}
              </Suspense>
              </>}
            </div>
          </section>

          <div className="mt-7 grid items-start gap-7 2xl:grid-cols-[minmax(0,1fr)_360px]">
            <section id="devices" className="scroll-mt-24">
              <div className="section-heading mb-4"><div><p className="eyebrow">FLEET MANAGEMENT</p><h3>Devices <span className="count-badge">{visibleDevices.length}</span></h3></div><a href="#devices" onClick={() => navigate('devices')} className="text-link">View all <span>↗</span></a></div>
              <div className="grid gap-4 lg:grid-cols-2">
                {loading && <div className="empty-state">Loading database devices…</div>}
                {!loading && <AnimatePresence mode="popLayout">{visibleDevices.map((device, index) => <DeviceCard key={device.id} device={device} index={index} />)}</AnimatePresence>}
                {visibleDevices.length === 0 && <div className="empty-state">No devices match “{query}”. Try another search.</div>}
              </div>
            </section>
            <div className="grid items-start gap-7 sm:grid-cols-2 2xl:grid-cols-1">
              <section id="settings" className="scroll-mt-24"><ControlPanel controls={controls} onToggle={toggleControl} /></section>
              <section id="alerts" className="scroll-mt-24"><AlertsPanel alerts={apiAlerts} loading={loading} error={error} onChanged={refresh} /></section>
            </div>
          </div>
          <div className="mt-7 grid items-start gap-4 xl:grid-cols-2">
            <ActivityFeed onNavigate={navigate} />
            <section className="panel-card flex flex-col justify-between p-5"><div><p className="eyebrow"><BarChart3 size={13} /> ANALYTICS</p><h3 className="mt-1 text-sm font-semibold text-white">Explore historical measurements</h3><p className="mt-1 text-xs leading-5 text-slate-500">Date, project aur device filters ke saath stored telemetry, volume aur observed connection history dekhein.</p></div><a href="#analytics-page" onClick={() => navigate('analytics')} className="mt-4 text-xs font-medium text-cyan-200 hover:text-cyan-100">Open Advanced Analytics ↗</a></section>
          </div>
          <DeviceRegistry />
          <ProjectManager />
          <Suspense fallback={<div className="panel-card mt-10 p-8 text-center text-xs text-slate-500">Loading advanced analytics…</div>}><AnalyticsPage /></Suspense>
          <ActivityHistory />
          <footer className="mt-12 flex flex-col gap-2 border-t border-white/[0.06] pt-5 text-xs text-slate-600 sm:flex-row sm:items-center sm:justify-between">
            <span>© 2026 NexLab IoT Command Center <span className="mx-1 text-slate-700">·</span> Phase 3 registry</span>
            <span className="flex items-center gap-1.5"><ShieldCheck size={13} className="text-cyan-500" /> Registry API · Hardware transport inactive</span>
          </footer>
        </div>
      </main>
    </div>
  )
}

export default App
