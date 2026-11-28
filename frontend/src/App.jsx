import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { AnimatePresence } from 'framer-motion'
import { Bell, CalendarDays, ChevronDown, Menu, Search, ShieldCheck, Sparkles, Wifi } from 'lucide-react'
import Sidebar from './components/Sidebar.jsx'
import MetricCard from './components/MetricCard.jsx'
import DeviceCard from './components/DeviceCard.jsx'
import ControlPanel from './components/ControlPanel.jsx'
import AlertsPanel from './components/AlertsPanel.jsx'
import DeviceRegistry from './components/DeviceRegistry.jsx'
import { createInitialReadings, initialAlerts, initialControls, initialDevices } from './data/mockData.js'

const SensorChart = lazy(() => import('./components/SensorChart.jsx'))

const vary = (value, min, max, precision = 1) =>
  Number(Math.min(max, Math.max(min, value + (Math.random() - 0.5) * 0.8)).toFixed(precision))

function App() {
  const [devices, setDevices] = useState(initialDevices)
  const [readings, setReadings] = useState(createInitialReadings)
  const [controls, setControls] = useState(initialControls)
  const [query, setQuery] = useState('')
  const [activeNav, setActiveNav] = useState('dashboard')
  const [mobileOpen, setMobileOpen] = useState(false)
  const onlineCount = devices.filter((device) => device.online).length

  useEffect(() => {
    const timer = window.setInterval(() => {
      setDevices((current) => current.map((device) => device.online
        ? { ...device, temperature: vary(device.temperature, 18, 32), humidity: vary(device.humidity, 25, 78) }
        : device))
      setReadings((current) => {
        const last = current[current.length - 1]
        return [...current.slice(1), {
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          temperature: vary(last.temperature, 18, 31),
          humidity: vary(last.humidity, 25, 76),
        }]
      })
    }, 4000)
    return () => window.clearInterval(timer)
  }, [])

  const averages = useMemo(() => {
    const online = devices.filter((device) => device.online)
    const count = online.length || 1
    return {
      temperature: online.reduce((sum, device) => sum + device.temperature, 0) / count,
      humidity: online.reduce((sum, device) => sum + device.humidity, 0) / count,
    }
  }, [devices])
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
            <div className="simulation-pill"><span className="pulse-dot" /><span className="hidden sm:inline">Simulation</span><span className="sm:hidden">Demo</span></div>
            <button className="icon-button relative" aria-label="Notifications"><Bell size={18} /><span className="notification-dot" /></button>
            <button className="profile-chip hidden sm:flex" aria-label="Demo profile"><span className="avatar">NC</span><span className="hidden text-left md:block"><strong>Demo operator</strong><small>Local preview</small></span><ChevronDown size={14} className="text-slate-500" /></button>
          </div>
        </header>

        <div className="content-wrap mx-auto w-full max-w-[1600px] px-4 pb-12 pt-7 sm:px-7 xl:px-10">
          <section id="dashboard" className="scroll-mt-24">
            <div className="hero-row mb-7 flex flex-col justify-between gap-5 md:flex-row md:items-end">
              <div><div className="eyebrow mb-2"><Sparkles size={13} /> SYSTEM OVERVIEW</div><h2 className="text-3xl font-semibold tracking-[-0.055em] text-white sm:text-[34px]">Your IoT environment, <span className="text-gradient">at a glance.</span></h2><p className="mt-2 max-w-xl text-sm leading-6 text-slate-400">Sensor values update automatically in this local simulation.</p></div>
              <div className="date-chip"><CalendarDays size={15} /><span>{new Date().toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric' })}</span><span className="date-separator" /><Wifi size={14} className="text-cyan-300" /><span>All systems nominal</span></div>
            </div>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <MetricCard label="Total devices" value={String(devices.length)} unit="devices" change="Sample device inventory" icon="devices" tone="cyan" />
              <MetricCard label="Online devices" value={String(onlineCount)} unit={'of ' + devices.length} change={Math.round((onlineCount / devices.length) * 100) + '% of preview devices online'} icon="online" tone="green" />
              <MetricCard label="Average temperature" value={averages.temperature.toFixed(1)} unit="°C" change="Across active sensors" icon="temperature" tone="orange" />
              <MetricCard label="Average humidity" value={averages.humidity.toFixed(0)} unit="%" change="Within target range" icon="humidity" tone="violet" />
            </div>
          </section>

          <section id="analytics" className="mt-7 scroll-mt-24">
            <div className="section-heading mb-4"><div><p className="eyebrow">ENVIRONMENTAL TELEMETRY</p><h3>Sensor analytics</h3></div><div className="live-label"><span className="pulse-dot" /> Updating every 4 sec</div></div>
            <div className="grid gap-4 xl:grid-cols-2">
              <Suspense fallback={<div className="panel-card chart-card grid place-items-center text-xs text-slate-500">Loading simulated charts…</div>}>
                <SensorChart title="Temperature" subtitle="Average ambient temperature" unit="°C" dataKey="temperature" data={readings} color="#43d9f5" gradientId="tempGradient" icon="temperature" />
                <SensorChart title="Humidity" subtitle="Relative humidity levels" unit="%" dataKey="humidity" data={readings} color="#a98bff" gradientId="humidityGradient" icon="humidity" />
              </Suspense>
            </div>
          </section>

          <div className="mt-7 grid items-start gap-7 2xl:grid-cols-[minmax(0,1fr)_360px]">
            <section id="devices" className="scroll-mt-24">
              <div className="section-heading mb-4"><div><p className="eyebrow">FLEET MANAGEMENT</p><h3>Devices <span className="count-badge">{visibleDevices.length}</span></h3></div><a href="#devices" onClick={() => navigate('devices')} className="text-link">View all <span>↗</span></a></div>
              <div className="grid gap-4 lg:grid-cols-2">
                <AnimatePresence mode="popLayout">{visibleDevices.map((device, index) => <DeviceCard key={device.id} device={device} index={index} />)}</AnimatePresence>
                {visibleDevices.length === 0 && <div className="empty-state">No devices match “{query}”. Try another search.</div>}
              </div>
            </section>
            <div className="grid items-start gap-7 sm:grid-cols-2 2xl:grid-cols-1">
              <section id="settings" className="scroll-mt-24"><ControlPanel controls={controls} onToggle={toggleControl} /></section>
              <section id="alerts" className="scroll-mt-24"><AlertsPanel alerts={initialAlerts} /></section>
            </div>
          </div>
          <DeviceRegistry />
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
