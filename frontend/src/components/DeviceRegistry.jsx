import { useEffect, useState } from 'react'
import { Archive, Boxes, CirclePlus, CircuitBoard, Pencil, RefreshCw, RotateCcw, Search } from 'lucide-react'
import AddDeviceForm from './AddDeviceForm.jsx'
import DeviceDetailsPanel from './DeviceDetailsPanel.jsx'
import { apiRequest } from '../lib/api.js'
import { localDateBounds } from '../lib/activity.js'

function DeviceRegistry() {
  const [devices, setDevices] = useState([])
  const [archivedDevices, setArchivedDevices] = useState([])
  const [projects, setProjects] = useState([])
  const [options, setOptions] = useState(null)
  const [adapters, setAdapters] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [formOpen, setFormOpen] = useState(false)
  const [editingDevice, setEditingDevice] = useState(null)
  const [search, setSearch] = useState('')
  const [projectFilter, setProjectFilter] = useState('all')
  const [selectedId, setSelectedId] = useState(null)
  const [selectedDevice, setSelectedDevice] = useState(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const [detailError, setDetailError] = useState('')
  const [detailReadings, setDetailReadings] = useState([])
  const [detailLatest, setDetailLatest] = useState([])
  const [detailAlerts, setDetailAlerts] = useState([])
  const [detailConnections, setDetailConnections] = useState([])
  const [detailAdapter, setDetailAdapter] = useState(null)
  const [detailStart, setDetailStart] = useState('')
  const [detailEnd, setDetailEnd] = useState('')
  const [readingsLoading, setReadingsLoading] = useState(false)
  const [readingsError, setReadingsError] = useState('')

  async function loadRegistry() {
    setLoading(true)
    setError('')
    try {
      const [deviceRows, projectRows, deviceOptions, adapterRows] = await Promise.all([
        apiRequest('/devices?include_archived=true'),
        apiRequest('/projects'),
        apiRequest('/device-options'),
        apiRequest('/adapters'),
      ])
      setDevices(deviceRows.filter((device) => !device.archived_at))
      setArchivedDevices(deviceRows.filter((device) => device.archived_at))
      setProjects(projectRows)
      setOptions(deviceOptions)
      setAdapters(adapterRows)
    } catch (loadError) {
      setError(loadError.message || 'Registry API se data nahi mil saka.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadRegistry() }, [])
  useEffect(() => {
    const refreshAfterProjectChange = () => loadRegistry()
    window.addEventListener('nexlab:projects-changed', refreshAfterProjectChange)
    return () => window.removeEventListener('nexlab:projects-changed', refreshAfterProjectChange)
  }, [])

  async function saveDevice(payload) {
    setSaving(true)
    setError('')
    try {
      const device = editingDevice
        ? await apiRequest(`/devices/${editingDevice.id}`, { method: 'PATCH', body: JSON.stringify(payload) })
        : await apiRequest('/devices', { method: 'POST', body: JSON.stringify(payload) })
      setDevices((current) => (editingDevice
        ? current.map((row) => row.id === device.id ? device : row)
        : [...current, device]).sort((a, b) => a.name.localeCompare(b.name)))
      setFormOpen(false)
      setNotice(editingDevice ? 'Device details update ho gayin.' : 'Device registry mein add ho gaya.')
      setEditingDevice(null)
      window.setTimeout(() => setNotice(''), 3500)
    } catch (saveError) {
      setError(saveError.message || 'Device save nahi ho saka.')
    } finally {
      setSaving(false)
    }
  }

  async function archiveDevice(device) {
    if (!window.confirm(`“${device.name}” ko active registry se archive karein? Iski telemetry aur history mehfooz rahegi.`)) return
    try {
      await apiRequest(`/devices/${device.id}`, { method: 'DELETE' })
      setDevices((current) => current.filter((row) => row.id !== device.id))
      setArchivedDevices((current) => [...current, { ...device, archived_at: new Date().toISOString() }])
      setNotice('Device archive ho gaya; uska record aur telemetry mehfooz hain.')
    } catch (archiveError) {
      setError(archiveError.message || 'Device archive nahi ho saka.')
    }
  }

  async function restoreDevice(device) {
    try {
      const restored = await apiRequest(`/devices/${device.id}/restore`, { method: 'POST' })
      setArchivedDevices((current) => current.filter((row) => row.id !== device.id))
      setDevices((current) => [...current, restored].sort((a, b) => a.name.localeCompare(b.name)))
      setNotice('Device active registry mein restore ho gaya.')
    } catch (restoreError) {
      setError(restoreError.message || 'Device restore nahi ho saka.')
    }
  }

  async function showDetails(deviceId, start = '', end = '') {
    setSelectedId(deviceId)
    setSelectedDevice(null)
    setDetailError('')
    setDetailReadings([])
    setDetailLatest([])
    setDetailAlerts([])
    setDetailConnections([])
    setDetailAdapter(null)
    setDetailStart(start)
    setDetailEnd(end)
    setReadingsError('')
    setDetailLoading(true)
    setReadingsLoading(true)
    try {
      const params = new URLSearchParams(localDateBounds(start, end))
      const overview = await apiRequest(`/devices/${deviceId}/overview${params.size ? `?${params}` : ''}`)
      setSelectedDevice(overview.device)
      setDetailAdapter(overview.adapter)
      setDetailLatest(overview.latest_telemetry)
      setDetailReadings(overview.readings)
      setDetailAlerts(overview.alerts)
      setDetailConnections(overview.connection_history)
    } catch (detailError) {
      setDetailError(detailError.message || 'Device details load nahi huay.')
    } finally {
      setDetailLoading(false)
      setReadingsLoading(false)
    }
  }

  const onlineCount = devices.filter((device) => device.status === 'online').length
  const projectNames = new Map(projects.map((project) => [project.id, project.name]))
  const visibleDevices = devices.filter((device) => {
    const matchesSearch = `${device.name} ${device.device_type} ${device.manufacturer || ''} ${device.model || ''}`.toLowerCase().includes(search.toLowerCase())
    const matchesProject = projectFilter === 'all' || String(device.project_id || 'unassigned') === projectFilter
    return matchesSearch && matchesProject
  })

  if (selectedId !== null) {
    return <section id="registry" className="mt-10 scroll-mt-24"><DeviceDetailsPanel device={selectedDevice} adapter={detailAdapter} latestTelemetry={detailLatest} alerts={detailAlerts} connectionHistory={detailConnections} loading={detailLoading} error={detailError} readings={detailReadings} readingsLoading={readingsLoading} readingsError={readingsError} initialStart={detailStart} initialEnd={detailEnd} onFilter={(start, end) => showDetails(selectedId, start, end)} onClose={() => { setSelectedId(null); setSelectedDevice(null) }} /></section>
  }

  return (
    <section id="registry" className="mt-10 scroll-mt-24">
      <div className="mb-5 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div><p className="eyebrow"><Boxes size={13} /> UNIVERSAL DEVICE REGISTRY</p><h3 className="mt-1 text-2xl font-semibold tracking-tight text-white">One registry for every project</h3><p className="mt-1 max-w-2xl text-xs leading-5 text-slate-500">Projects, device details, protocol selection and declared capabilities are stored through the Phase 3 API.</p></div>
        <div className="flex gap-2">
          <button type="button" onClick={loadRegistry} disabled={loading} className="icon-button" aria-label="Refresh device registry"><RefreshCw size={16} className={loading ? 'animate-spin' : ''} /></button>
          <button type="button" onClick={() => { setError(''); setEditingDevice(null); setFormOpen(true) }} disabled={!options || loading} className="inline-flex items-center justify-center gap-2 rounded-lg bg-cyan-400 px-3.5 py-2.5 text-xs font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-50"><CirclePlus size={15} />Add device</button>
        </div>
      </div>

      <div className="mb-4 grid gap-3 sm:grid-cols-3">
        <RegistryStat label="Registered devices" value={loading ? '—' : devices.length} />
        <RegistryStat label="Online status" value={loading ? '—' : `${onlineCount} / ${devices.length}`} />
        <RegistryStat label="Projects" value={loading ? '—' : projects.length} />
      </div>

      {notice && <p role="status" className="mb-4 rounded-lg border border-emerald-300/10 bg-emerald-300/[0.04] px-3 py-2 text-xs text-emerald-200">{notice}</p>}
      {error && !formOpen && <div role="alert" className="mb-4 flex flex-col justify-between gap-3 rounded-xl border border-rose-300/15 bg-rose-300/[0.04] p-4 sm:flex-row sm:items-center"><p className="text-sm text-rose-200">{error}</p><button type="button" onClick={loadRegistry} className="text-left text-xs font-medium text-rose-100 underline underline-offset-4">Try again</button></div>}

      {loading && <div className="panel-card p-8 text-center text-sm text-slate-500">Loading device registry…</div>}
      {!loading && !error && devices.length === 0 && <div className="panel-card p-8 text-center"><p className="text-sm font-medium text-slate-200">Abhi registry mein koi device nahi.</p><p className="mt-1 text-xs text-slate-500">Project se jor kar pehla device register karein.</p></div>}
      {!loading && devices.length > 0 && <div className="mb-4 grid gap-2 sm:grid-cols-[minmax(0,1fr)_220px]">
        <label className="flex items-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.02] px-3 text-slate-500"><Search size={15} /><input aria-label="Search registered devices" className="w-full bg-transparent py-2.5 text-xs text-slate-200 outline-none" placeholder="Search devices…" value={search} onChange={(event) => setSearch(event.target.value)} /></label>
        <select aria-label="Filter by project" value={projectFilter} onChange={(event) => setProjectFilter(event.target.value)} className="rounded-lg border border-white/[0.08] bg-[#0b1019] px-3 py-2.5 text-xs text-slate-300"><option value="all">All projects</option><option value="unassigned">Unassigned</option>{projects.map((project) => <option key={project.id} value={String(project.id)}>{project.name}</option>)}</select>
      </div>}
      {!loading && !error && visibleDevices.length === 0 && devices.length > 0 && <p className="panel-card p-6 text-center text-xs text-slate-500">Koi device is filter se match nahi hua.</p>}
      {!loading && !error && visibleDevices.length > 0 && <div className="grid gap-3 lg:grid-cols-2">
        {visibleDevices.map((device) => <article key={device.id} className="panel-card p-4 transition hover:border-cyan-300/15 sm:p-5">
          <div className="flex items-start justify-between gap-3">
            <div className="flex min-w-0 items-start gap-3"><span className="device-icon device-hub"><CircuitBoard size={18} /></span><div className="min-w-0"><h4 className="truncate text-sm font-semibold text-white">{device.name}</h4><p className="mt-1 truncate text-[11px] capitalize text-slate-500">{device.category.replaceAll('_', ' ')} · {device.device_type}</p></div></div>
            <div className="flex items-center gap-2"><StatusBadge status={device.status} /><button type="button" aria-label={`Edit ${device.name}`} title="Edit device" onClick={() => { setEditingDevice(device); setFormOpen(true); setError('') }} className="icon-button h-8 w-8"><Pencil size={14} /></button><button type="button" aria-label={`Archive ${device.name}`} title="Archive device" onClick={() => archiveDevice(device)} className="icon-button h-8 w-8 text-amber-200"><Archive size={14} /></button></div>
          </div>
          <div className="mt-4 grid gap-2 border-y border-white/[0.055] py-3 sm:grid-cols-3">
            <Summary label="Project" value={projectNames.get(device.project_id) || 'Unassigned'} />
            <Summary label="Protocol" value={device.connection_protocol.replaceAll('_', ' ')} />
            <Summary label="Manufacturer / model" value={[device.manufacturer, device.model].filter(Boolean).join(' · ') || 'Not specified'} />
          </div>
          <div className="mt-3 flex flex-wrap gap-1.5">{device.capabilities.length ? device.capabilities.map((capability) => <span key={capability} className="rounded-full border border-white/[0.07] bg-white/[0.025] px-2 py-1 text-[10px] capitalize text-slate-400">{capability.replaceAll('_', ' ')}</span>) : <span className="text-[10px] text-slate-600">No capabilities declared</span>}</div>
          <button type="button" onClick={() => showDetails(device.id)} className="mt-4 text-xs font-medium text-cyan-200 transition hover:text-cyan-100">View device details <span aria-hidden="true">↗</span></button>
        </article>)}
      </div>}

      {!loading && archivedDevices.length > 0 && <div className="mt-7"><h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">Archived devices · history preserved</h4><div className="space-y-2">{archivedDevices.map((device) => <div key={device.id} className="flex items-center justify-between gap-3 rounded-xl border border-white/[0.06] bg-white/[0.015] px-3 py-2.5"><div className="min-w-0"><p className="truncate text-xs text-slate-300">{device.name}</p><p className="text-[10px] text-slate-600">Archived {new Date(device.archived_at).toLocaleString()}</p></div><button type="button" onClick={() => restoreDevice(device)} className="inline-flex shrink-0 items-center gap-1.5 text-xs text-cyan-200 hover:text-cyan-100"><RotateCcw size={13} />Restore</button></div>)}</div></div>}

      <div className="mt-8">
        <div className="mb-3 flex items-end justify-between gap-3"><div><p className="eyebrow">EXTENSION POINTS</p><h4 className="mt-1 text-lg font-semibold text-white">Adapter & protocol catalog</h4></div><span className="hidden text-[10px] text-slate-600 sm:block">Catalog only · no live transports</span></div>
        <p className="mb-3 text-[11px] leading-5 text-slate-500">Adapter entries describe message validation only. The optional backend MQTT telemetry subscriber is separate; HTTP device requests, Bluetooth/BLE radios and serial ports are not connected.</p>
        <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">{adapters.map((adapter) => <div key={adapter.id} className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3.5"><div className="flex items-center justify-between gap-2"><p className="text-xs font-medium text-slate-200">{adapter.name}</p><span className="rounded-full border border-violet-300/10 bg-violet-300/[0.04] px-2 py-1 text-[9px] uppercase tracking-wide text-violet-200">{adapter.mode.replaceAll('_', ' ')}</span></div><p className="mt-2 text-[10px] leading-4 text-slate-500">{adapter.description}</p></div>)}</div>
      </div>

      {formOpen && options && <AddDeviceForm key={editingDevice?.id || 'new'} projects={projects} options={options} device={editingDevice} onClose={() => { setFormOpen(false); setEditingDevice(null) }} onSubmit={saveDevice} saving={saving} serverError={error} />}
    </section>
  )
}

function RegistryStat({ label, value }) {
  return <div className="panel-card px-4 py-3.5"><p className="text-[10px] uppercase tracking-wider text-slate-600">{label}</p><p className="mt-1 text-lg font-semibold text-white">{value}</p></div>
}

function Summary({ label, value }) {
  return <div className="min-w-0"><p className="text-[9px] uppercase tracking-wider text-slate-600">{label}</p><p className="mt-1 truncate text-[11px] capitalize text-slate-300">{value}</p></div>
}

function StatusBadge({ status }) {
  const classes = status === 'online' ? 'status-online' : status === 'offline' ? 'status-offline' : 'border border-amber-300/15 bg-amber-300/[0.05] text-amber-200'
  return <span className={`status-pill capitalize ${classes}`}>{status}</span>
}

export default DeviceRegistry
