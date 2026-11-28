import { Fan, Lightbulb, LockKeyhole, Power, Thermometer, Zap } from 'lucide-react'

const controlsList = [
  { id: 'climate', name: 'Climate system', detail: 'Thermostat · 22°C', icon: Thermometer },
  { id: 'growLights', name: 'Grow lights', detail: 'Greenhouse · Schedule', icon: Lightbulb },
  { id: 'ventilation', name: 'Ventilation', detail: 'Air circulation · Auto', icon: Fan },
  { id: 'mainPower', name: 'Main power', detail: 'Workshop · Circuit 01', icon: Zap },
]

function ControlPanel({ controls, onToggle }) {
  return (
    <article className="panel-card control-card">
      <div className="section-heading mb-1"><div><p className="eyebrow">LOCAL DEMO CONTROLS</p><h3>Device control</h3></div><span className="lock-badge"><LockKeyhole size={12} /> Simulated</span></div>
      <p className="mb-3 text-[11px] leading-5 text-slate-500">Switches only change their local preview state. No device commands are sent.</p>
      <div className="divide-y divide-white/[0.055]">
        {controlsList.map(({ id, name, detail, icon: Icon }) => <div key={id} className="control-row">
          <span className="control-icon"><Icon size={16} /></span><div className="min-w-0 flex-1"><p className="truncate text-[12px] font-medium text-slate-200">{name}</p><p className="mt-1 truncate text-[10px] text-slate-600">{detail}</p></div>
          <button type="button" role="switch" aria-checked={controls[id]} aria-label={name + ' demo switch'} onClick={() => onToggle(id)} className={'switch ' + (controls[id] ? 'switch-on' : '')}><span /></button>
        </div>)}
      </div>
      <div className="demo-note mt-3"><Power size={13} /><span>Demo panel — no hardware connected</span></div>
    </article>
  )
}

export default ControlPanel
