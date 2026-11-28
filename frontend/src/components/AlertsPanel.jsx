import { BatteryWarning, CircleAlert, Thermometer, WifiOff } from 'lucide-react'

const icons = { temperature: Thermometer, offline: WifiOff, battery: BatteryWarning }

function AlertsPanel({ alerts }) {
  return (
    <article className="panel-card alerts-card">
      <div className="section-heading mb-3"><div><p className="eyebrow">ATTENTION REQUIRED</p><h3>Recent alerts <span className="count-badge count-alert">{alerts.length}</span></h3></div><span className="text-link">All alerts ↗</span></div>
      <div className="space-y-1">
        {alerts.map((alert) => {
          const Icon = icons[alert.icon] || CircleAlert
          return <div className="alert-row" key={alert.id}><span className={'alert-icon alert-' + alert.level}><Icon size={15} /></span><div className="min-w-0 flex-1"><div className="flex items-center justify-between gap-2"><p className="truncate text-[11px] font-semibold text-slate-200">{alert.title}</p><span className="shrink-0 text-[9px] text-slate-600">{alert.time}</span></div><p className="mt-1 truncate text-[10px] text-slate-500">{alert.detail}</p></div></div>
        })}
      </div>
      <div className="alert-summary mt-3"><span className="flex items-center gap-1.5 text-[10px] text-slate-500"><CircleAlert size={13} /> 1 critical · 1 warning · 1 info</span><span className="text-[9px] text-slate-600">Demo data</span></div>
    </article>
  )
}

export default AlertsPanel
