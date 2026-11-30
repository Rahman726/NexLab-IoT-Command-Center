import { BatteryWarning, CircleAlert, Thermometer, WifiOff } from 'lucide-react'

const icons = { temperature: Thermometer, offline: WifiOff, battery: BatteryWarning }

function AlertsPanel({ alerts = [], loading = false, error = '' }) {
  const counts = alerts.reduce((summary, alert) => { summary[alert.severity] = (summary[alert.severity] || 0) + 1; return summary }, {})
  return (
    <article className="panel-card alerts-card">
      <div className="section-heading mb-3"><div><p className="eyebrow">ATTENTION REQUIRED · API</p><h3>Recent alerts <span className="count-badge count-alert">{alerts.length}</span></h3></div></div>
      <div className="space-y-1">
        {loading && <p className="py-4 text-xs text-slate-500">Loading alerts…</p>}
        {error && <p role="alert" className="py-3 text-xs text-rose-300">Alerts unavailable: {error}</p>}
        {!loading && !error && alerts.map((alert) => {
          const Icon = alert.severity === 'critical' ? WifiOff : alert.severity === 'warning' ? Thermometer : CircleAlert
          return <div className="alert-row" key={alert.id}><span className={'alert-icon alert-' + alert.severity}><Icon size={15} /></span><div className="min-w-0 flex-1"><div className="flex items-center justify-between gap-2"><p className="truncate text-[11px] font-semibold text-slate-200">{alert.title}</p><span className="shrink-0 text-[9px] text-slate-600">{new Date(alert.created_at).toLocaleString()}</span></div><p className="mt-1 truncate text-[10px] text-slate-500">{alert.message} · {alert.status}</p></div></div>
        })}
        {!loading && !error && alerts.length === 0 && <p className="py-4 text-xs text-slate-500">No alerts returned by the API.</p>}
      </div>
      <div className="alert-summary mt-3"><span className="flex items-center gap-1.5 text-[10px] text-slate-500"><CircleAlert size={13} /> {counts.critical || 0} critical · {counts.warning || 0} warning · {counts.info || 0} info</span><span className="text-[9px] text-slate-600">Stored API data · actions unavailable</span></div>
    </article>
  )
}

export default AlertsPanel
