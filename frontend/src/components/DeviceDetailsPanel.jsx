import { ArrowLeft } from 'lucide-react'

function DeviceDetailsPanel({ device, loading, error, readings = [], readingsLoading = false, readingsError = '', onClose }) {
  return (
    <section aria-labelledby="device-details-title" className="panel-card mx-auto w-full max-w-4xl p-5 sm:p-7">
        <div className="mb-6 flex flex-col gap-4 border-b border-white/[0.07] pb-5 sm:flex-row sm:items-center sm:justify-between"><div><button type="button" onClick={onClose} className="mb-4 inline-flex items-center gap-1.5 text-xs font-medium text-cyan-200 hover:text-cyan-100"><ArrowLeft size={14} />Back to device registry</button><p className="eyebrow">DEVICE RECORD</p><h3 id="device-details-title" className="mt-1 text-xl font-semibold text-white">Device details</h3></div><span className="rounded-full border border-white/[0.07] bg-white/[0.025] px-3 py-1.5 text-[10px] uppercase tracking-wider text-slate-500">Registry view</span></div>
        {loading && <p className="py-10 text-center text-sm text-slate-500">Loading device record…</p>}
        {error && <p role="alert" className="rounded-lg border border-rose-400/15 bg-rose-400/5 p-3 text-sm text-rose-300">{error}</p>}
        {!loading && !error && device && <div className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/[0.07] bg-white/[0.02] p-4"><div><h4 className="text-lg font-semibold text-white">{device.name}</h4><p className="mt-1 text-xs text-slate-500">{device.category.replaceAll('_', ' ')} · {device.device_type}</p></div><span className={'status-pill ' + (device.status === 'online' ? 'status-online' : device.status === 'offline' ? 'status-offline' : 'border border-amber-300/15 bg-amber-300/5 text-amber-200')}>{device.status}</span></div>
          <div className="grid gap-3 sm:grid-cols-2">
            <Info label="Project" value={device.project?.name || 'Unassigned'} />
            <Info label="Protocol" value={device.connection_protocol.replaceAll('_', ' ')} />
            <Info label="Manufacturer" value={device.manufacturer || 'Not specified'} />
            <Info label="Model" value={device.model || 'Not specified'} />
            <Info label="Location" value={device.location || 'Not specified'} />
            <Info label="Device type" value={device.device_type} />
          </div>
          <div><p className="text-xs font-medium text-slate-400">Capabilities</p><div className="mt-2 flex flex-wrap gap-2">{device.capabilities.length ? device.capabilities.map((capability) => <span key={capability} className="rounded-full border border-cyan-300/10 bg-cyan-300/[0.05] px-2.5 py-1 text-[11px] text-cyan-100">{capability.replaceAll('_', ' ')}</span>) : <span className="text-xs text-slate-600">No capabilities registered.</span>}</div></div>
          <div><div className="flex items-center justify-between gap-3"><p className="text-xs font-medium text-slate-400">Telemetry history</p><span className="text-[10px] text-slate-600">Stored readings · latest 50 · source shown per row</span></div>
            {readingsLoading && <p className="mt-3 text-xs text-slate-500">Loading telemetry history…</p>}
            {readingsError && <p role="alert" className="mt-3 text-xs text-rose-300">{readingsError}</p>}
            {!readingsLoading && !readingsError && readings.length === 0 && <p className="mt-3 text-xs text-slate-500">No telemetry recorded for this device yet.</p>}
            {!readingsLoading && !readingsError && readings.length > 0 && <div className="mt-3 overflow-x-auto rounded-lg border border-white/[0.07]"><table className="w-full min-w-[480px] text-left text-xs"><thead className="bg-white/[0.025] text-[10px] uppercase tracking-wider text-slate-500"><tr><th className="px-3 py-2">Sensor</th><th className="px-3 py-2">Reading</th><th className="px-3 py-2">Source</th><th className="px-3 py-2">Recorded</th></tr></thead><tbody>{readings.map((reading) => <tr key={reading.id} className="border-t border-white/[0.055] text-slate-300"><td className="px-3 py-2 capitalize">{reading.sensor_type.replaceAll('_', ' ')}</td><td className="px-3 py-2">{reading.value} {reading.unit}</td><td className="px-3 py-2"><span className={'rounded-full px-2 py-1 text-[10px] ' + (reading.source === 'mqtt' ? 'bg-cyan-300/10 text-cyan-200' : 'bg-slate-300/10 text-slate-300')}>{reading.source === 'mqtt' ? 'MQTT' : 'API'}</span></td><td className="px-3 py-2 text-slate-500">{new Date(reading.recorded_at).toLocaleString()}</td></tr>)}</tbody></table></div>}
          </div>
          <div><p className="text-xs font-medium text-slate-400">Metadata</p><pre className="mt-2 max-h-48 overflow-auto rounded-lg border border-white/[0.07] bg-black/20 p-3 text-[11px] leading-5 text-slate-300">{JSON.stringify(device.metadata, null, 2)}</pre></div>
          <p className="text-[11px] leading-5 text-slate-600">Registry details only. Credentials are never included in this response. MQTT telemetry requires a configured backend broker and device credential; no device commands are available.</p>
        </div>}
    </section>
  )
}

function Info({ label, value }) {
  return <div className="rounded-lg border border-white/[0.06] bg-white/[0.02] px-3 py-2.5"><p className="text-[10px] uppercase tracking-wider text-slate-600">{label}</p><p className="mt-1 break-words text-sm capitalize text-slate-200">{value}</p></div>
}

export default DeviceDetailsPanel
