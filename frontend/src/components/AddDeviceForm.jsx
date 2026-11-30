import { useState } from 'react'
import { X } from 'lucide-react'

const fieldClass = 'mt-1.5 w-full rounded-lg border border-white/10 bg-[#0b1019] px-3 py-2.5 text-sm text-slate-200 outline-none transition focus:border-cyan-400/50'

function AddDeviceForm({ projects, options, onClose, onSubmit, saving, serverError, device = null }) {
  const [metadataText, setMetadataText] = useState(() => JSON.stringify(device?.metadata || {}, null, 2))
  const [selectedCapabilities, setSelectedCapabilities] = useState(() => device?.capabilities || [])
  const [formError, setFormError] = useState('')

  function toggleCapability(value) {
    setSelectedCapabilities((current) => current.includes(value)
      ? current.filter((item) => item !== value)
      : [...current, value])
  }

  function handleSubmit(event) {
    event.preventDefault()
    setFormError('')
    let metadata
    try {
      metadata = JSON.parse(metadataText || '{}')
      if (!metadata || Array.isArray(metadata) || typeof metadata !== 'object') {
        throw new Error('Metadata must be a JSON object.')
      }
    } catch {
      setFormError('Metadata JSON sahi format mein object hona chahiye.')
      return
    }

    const form = new FormData(event.currentTarget)
    onSubmit({
      project_id: form.get('project_id') ? Number(form.get('project_id')) : null,
      name: form.get('name'),
      device_type: form.get('device_type'),
      category: form.get('category'),
      manufacturer: form.get('manufacturer') || null,
      model: form.get('model') || null,
      connection_protocol: form.get('connection_protocol'),
      status: form.get('status'),
      location: form.get('location') || null,
      capabilities: selectedCapabilities,
      metadata,
    })
  }

  return (
    <div className="fixed inset-0 z-[70] grid place-items-center overflow-y-auto bg-black/75 p-4 backdrop-blur-sm" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}>
      <section role="dialog" aria-modal="true" aria-labelledby="add-device-title" className="my-4 w-full max-w-3xl rounded-2xl border border-white/10 bg-[#0d121d] p-5 shadow-2xl sm:p-7">
        <div className="mb-5 flex items-start justify-between gap-4">
          <div><p className="eyebrow">UNIVERSAL REGISTRY</p><h3 id="add-device-title" className="mt-1 text-xl font-semibold text-white">{device ? 'Edit device' : 'Add device'}</h3><p className="mt-1 text-xs text-slate-500">Yeh registry entry hai; is se hardware connection start nahi hota.</p></div>
          <button type="button" className="icon-button" aria-label="Close add device form" onClick={onClose}><X size={18} /></button>
        </div>
        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="text-xs text-slate-400">Device name *<input className={fieldClass} name="name" required minLength={1} maxLength={100} defaultValue={device?.name || ''} placeholder="e.g. Lab climate sensor" /></label>
            <label className="text-xs text-slate-400">Project<select className={fieldClass} name="project_id" defaultValue={device?.project_id ?? ''}><option value="">Unassigned</option>{projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}</select></label>
            <label className="text-xs text-slate-400">Device category<select className={fieldClass} name="category" defaultValue={device?.category || 'custom'} required>{options.categories.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select></label>
            <label className="text-xs text-slate-400">Device type *<input className={fieldClass} name="device_type" required maxLength={50} defaultValue={device?.device_type || 'sensor'} placeholder="sensor, controller, gateway" /></label>
            <label className="text-xs text-slate-400">Manufacturer<input className={fieldClass} name="manufacturer" maxLength={100} defaultValue={device?.manufacturer || ''} placeholder="Optional" /></label>
            <label className="text-xs text-slate-400">Model<input className={fieldClass} name="model" maxLength={100} defaultValue={device?.model || ''} placeholder="Optional" /></label>
            <label className="text-xs text-slate-400">Connection protocol<select className={fieldClass} name="connection_protocol" defaultValue={device?.connection_protocol || 'custom'} required>{options.protocols.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select></label>
            <label className="text-xs text-slate-400">Registry status<select className={fieldClass} name="status" defaultValue={device?.status || 'unknown'} required>{options.statuses.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select></label>
            <label className="text-xs text-slate-400 sm:col-span-2">Location<input className={fieldClass} name="location" maxLength={160} defaultValue={device?.location || ''} placeholder="Room, lab or area (optional)" /></label>
          </div>
          <fieldset>
            <legend className="text-xs text-slate-400">Capabilities</legend>
            <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-4">
              {options.capabilities.map((capability) => <label key={capability.value} className="flex min-h-10 cursor-pointer items-center gap-2 rounded-lg border border-white/[0.07] bg-white/[0.02] px-2.5 text-[11px] text-slate-300"><input type="checkbox" checked={selectedCapabilities.includes(capability.value)} onChange={() => toggleCapability(capability.value)} className="accent-cyan-400" />{capability.label}</label>)}
            </div>
          </fieldset>
          <label className="block text-xs text-slate-400">Public metadata (JSON object)<textarea className={`${fieldClass} min-h-20 resize-y font-mono text-xs`} value={metadataText} onChange={(event) => setMetadataText(event.target.value)} spellCheck="false" /></label>
          {(formError || serverError) && <p role="alert" className="text-xs text-rose-300">{formError || serverError}</p>}
          <div className="flex flex-col-reverse justify-end gap-2 border-t border-white/[0.07] pt-4 sm:flex-row">
            <button type="button" className="rounded-lg border border-white/10 px-4 py-2.5 text-sm text-slate-300 hover:bg-white/[0.04]" onClick={onClose}>Cancel</button>
            <button type="submit" disabled={saving} className="rounded-lg bg-cyan-400 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:cursor-wait disabled:opacity-60">{saving ? 'Saving…' : device ? 'Save changes' : 'Add to registry'}</button>
          </div>
        </form>
      </section>
    </div>
  )
}

export default AddDeviceForm
