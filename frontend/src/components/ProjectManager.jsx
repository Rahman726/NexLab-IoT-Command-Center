import { useEffect, useState } from 'react'
import { FolderKanban, Pencil, Plus, RefreshCw, Trash2, X } from 'lucide-react'
import { apiRequest } from '../lib/api.js'

const inputClass = 'mt-1.5 w-full rounded-lg border border-white/10 bg-[#0b1019] px-3 py-2.5 text-sm text-slate-200 outline-none focus:border-cyan-400/50'

function ProjectManager() {
  const [projects, setProjects] = useState([])
  const [devices, setDevices] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [editing, setEditing] = useState(null)
  const [formOpen, setFormOpen] = useState(false)

  async function refresh() {
    setLoading(true)
    setError('')
    try {
      const [projectRows, deviceRows, readingRows] = await Promise.all([
        apiRequest('/projects'), apiRequest('/devices'), apiRequest('/sensors/readings?limit=500'),
      ])
      const projectByDevice = new Map(deviceRows.map((device) => [device.id, device.project_id]))
      const latestActivity = new Map()
      for (const reading of readingRows) {
        const projectId = projectByDevice.get(reading.device_id)
        if (projectId == null) continue
        const at = Date.parse(reading.recorded_at)
        if (at > (latestActivity.get(projectId) || 0)) latestActivity.set(projectId, at)
      }
      setDevices(deviceRows)
      setProjects(projectRows.map((project) => ({ ...project, latestActivity: latestActivity.get(project.id) || Date.parse(project.created_at) })))
    } catch (err) {
      setError(err.message || 'Project data API se load nahi ho saka.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    refresh()
    const onRegistryChange = () => refresh()
    window.addEventListener('nexlab:projects-changed', onRegistryChange)
    return () => window.removeEventListener('nexlab:projects-changed', onRegistryChange)
  }, [])

  async function save(event) {
    event.preventDefault()
    const values = new FormData(event.currentTarget)
    const body = { name: values.get('name'), description: values.get('description') || null }
    setSaving(true)
    setError('')
    try {
      if (editing) await apiRequest(`/projects/${editing.id}`, { method: 'PATCH', body: JSON.stringify(body) })
      else await apiRequest('/projects', { method: 'POST', body: JSON.stringify(body) })
      setFormOpen(false)
      setEditing(null)
      setNotice(editing ? 'Project update ho gaya.' : 'Project create ho gaya.')
      window.dispatchEvent(new Event('nexlab:projects-changed'))
      window.setTimeout(() => setNotice(''), 3500)
    } catch (err) {
      setError(err.message || 'Project save nahi ho saka.')
    } finally {
      setSaving(false)
    }
  }

  async function removeProject(project) {
    if (!window.confirm(`“${project.name}” project delete karein? Devices aur telemetry rahengi, sirf project association remove hogi.`)) return
    try {
      await apiRequest(`/projects/${project.id}`, { method: 'DELETE' })
      setNotice(`Project delete ho gaya; ${devices.filter((device) => device.project_id === project.id).length} device record(s) mehfooz hain.`)
      window.dispatchEvent(new Event('nexlab:projects-changed'))
    } catch (err) {
      setError(err.message || 'Project delete nahi ho saka.')
    }
  }

  const countByProject = new Map()
  for (const device of devices) if (device.project_id != null) countByProject.set(device.project_id, (countByProject.get(device.project_id) || 0) + 1)

  return <section id="projects" className="mt-10 scroll-mt-24">
    <div className="mb-5 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
      <div><p className="eyebrow"><FolderKanban size={13} /> PROJECT MANAGEMENT</p><h3 className="mt-1 text-2xl font-semibold tracking-tight text-white">Organize device projects</h3><p className="mt-1 max-w-2xl text-xs leading-5 text-slate-500">Projects aur device association local API/SQLite mein save hoti hai.</p></div>
      <div className="flex gap-2"><button type="button" aria-label="Refresh projects" onClick={refresh} disabled={loading} className="icon-button"><RefreshCw size={16} className={loading ? 'animate-spin' : ''} /></button><button type="button" onClick={() => { setEditing(null); setError(''); setFormOpen(true) }} className="inline-flex items-center gap-2 rounded-lg bg-cyan-400 px-3.5 py-2.5 text-xs font-semibold text-slate-950 hover:bg-cyan-300"><Plus size={15} />New project</button></div>
    </div>
    {notice && <p role="status" className="mb-3 rounded-lg border border-emerald-300/10 bg-emerald-300/[0.04] px-3 py-2 text-xs text-emerald-200">{notice}</p>}
    {error && <p role="alert" className="mb-3 rounded-lg border border-rose-300/15 bg-rose-300/[0.04] px-3 py-2 text-xs text-rose-200">{error}</p>}
    {loading && <div className="panel-card p-7 text-center text-xs text-slate-500">Projects API load ho rahi hai…</div>}
    {!loading && projects.length === 0 && <div className="panel-card p-7 text-center"><p className="text-sm text-slate-300">Abhi koi project nahi.</p><p className="mt-1 text-xs text-slate-500">Devices organize karne ke liye project banayein.</p></div>}
    {!loading && projects.length > 0 && <div className="grid gap-3 lg:grid-cols-2">{projects.map((project) => {
      const projectDevices = devices.filter((device) => device.project_id === project.id)
      const onlineCount = projectDevices.filter((device) => device.status === 'online').length
      const state = projectDevices.length === 0 ? 'Empty' : onlineCount === projectDevices.length ? 'All online' : onlineCount ? 'Partially online' : 'No devices online'
      return <article key={project.id} className="panel-card p-4 sm:p-5"><div className="flex items-start justify-between gap-3"><div className="min-w-0"><h4 className="truncate text-sm font-semibold text-white">{project.name}</h4><p className="mt-1 line-clamp-2 text-xs leading-5 text-slate-500">{project.description || 'No description yet.'}</p></div><span className="rounded-full border border-cyan-300/10 bg-cyan-300/[0.04] px-2.5 py-1 text-[10px] text-cyan-200">{state}</span></div><div className="mt-4 grid grid-cols-3 gap-2 border-t border-white/[0.055] pt-3"><Summary label="Devices" value={projectDevices.length} /><Summary label="Online" value={`${onlineCount} / ${projectDevices.length}`} /><Summary label="Created" value={new Date(project.created_at).toLocaleDateString()} /></div><p className="mt-3 text-[10px] text-slate-600">Latest telemetry: {project.latestActivity ? new Date(project.latestActivity).toLocaleString() : 'No activity yet'}</p><div className="mt-3 flex gap-3 border-t border-white/[0.055] pt-3"><button type="button" onClick={() => { setEditing(project); setError(''); setFormOpen(true) }} className="inline-flex items-center gap-1.5 text-xs text-cyan-200 hover:text-cyan-100"><Pencil size={13} />Edit project</button><button type="button" onClick={() => removeProject(project)} className="inline-flex items-center gap-1.5 text-xs text-rose-300 hover:text-rose-200"><Trash2 size={13} />Delete project</button></div></article>
    })}</div>}
    {formOpen && <div className="fixed inset-0 z-[70] grid place-items-center overflow-y-auto bg-black/75 p-4 backdrop-blur-sm" onMouseDown={(event) => { if (event.target === event.currentTarget) { setFormOpen(false); setEditing(null) } }}><section role="dialog" aria-modal="true" aria-labelledby="project-editor-title" className="w-full max-w-lg rounded-2xl border border-white/10 bg-[#0d121d] p-5 shadow-2xl sm:p-7"><div className="mb-5 flex justify-between"><div><p className="eyebrow">PROJECT MANAGEMENT</p><h4 id="project-editor-title" className="mt-1 text-lg font-semibold text-white">{editing ? 'Edit project' : 'Create project'}</h4></div><button type="button" aria-label="Close project form" className="icon-button" onClick={() => { setFormOpen(false); setEditing(null) }}><X size={17} /></button></div><form className="space-y-4" onSubmit={save}><label className="block text-xs text-slate-400">Project name *<input name="name" className={inputClass} defaultValue={editing?.name || ''} required minLength={2} maxLength={100} /></label><label className="block text-xs text-slate-400">Description<textarea name="description" className={`${inputClass} min-h-24 resize-y`} defaultValue={editing?.description || ''} maxLength={1000} /></label>{error && <p role="alert" className="text-xs text-rose-300">{error}</p>}<div className="flex justify-end gap-2 border-t border-white/[0.07] pt-4"><button type="button" onClick={() => { setFormOpen(false); setEditing(null) }} className="rounded-lg border border-white/10 px-4 py-2.5 text-sm text-slate-300">Cancel</button><button type="submit" disabled={saving} className="rounded-lg bg-cyan-400 px-4 py-2.5 text-sm font-semibold text-slate-950 disabled:opacity-60">{saving ? 'Saving…' : editing ? 'Save changes' : 'Create project'}</button></div></form></section></div>}
  </section>
}

function Summary({ label, value }) { return <div><p className="text-[9px] uppercase tracking-wider text-slate-600">{label}</p><p className="mt-1 truncate text-xs text-slate-300">{value}</p></div> }

export default ProjectManager
