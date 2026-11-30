import { Activity, CircleAlert, CircleHelp, Cpu, Droplets, Server, Thermometer, TrendingUp, WifiOff } from 'lucide-react'
import { motion } from 'framer-motion'

const iconMap = { devices: Cpu, online: Activity, offline: WifiOff, unknown: CircleHelp, alerts: CircleAlert, backend: Server, temperature: Thermometer, humidity: Droplets }

function MetricCard({ label, value, unit, change, icon, tone }) {
  const Icon = iconMap[icon] || Activity
  return (
    <motion.article layout className="metric-card" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.35 }}>
      <div className="flex items-start justify-between gap-3">
        <div><p className="metric-label">{label}</p><div className="mt-3 flex items-baseline gap-1.5"><span className="metric-value">{value}</span><span className="metric-unit">{unit}</span></div></div>
        <span className={'metric-icon metric-' + tone}><Icon size={18} /></span>
      </div>
      <div className="mt-4 flex items-center gap-2 border-t border-white/[0.06] pt-3 text-[11px] text-slate-500"><span className="trend-chip"><TrendingUp size={12} /></span>{change}</div>
    </motion.article>
  )
}

export default MetricCard
