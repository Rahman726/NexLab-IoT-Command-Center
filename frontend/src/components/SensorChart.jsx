import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Droplets, Thermometer } from 'lucide-react'

function ChartTooltip({ active, payload, label, unit }) {
  if (!active || !payload?.length) return null
  return <div className="chart-tooltip"><p className="text-[10px] text-slate-500">{label}</p><p className="mt-1 text-sm font-semibold text-white">{payload[0].value}{unit}</p></div>
}

function SensorChart({ title, subtitle, unit, dataKey, data, color, gradientId, icon }) {
  const Icon = icon === 'temperature' ? Thermometer : Droplets
  const latest = [...data].reverse().find((item) => item[dataKey] !== undefined)?.[dataKey]
  const latestSource = [...data].reverse().find((item) => item[dataKey] !== undefined)?.[`${dataKey}_source`]
  return (
    <article className="panel-card chart-card">
      <div className="mb-1 flex items-start justify-between">
        <div className="flex items-center gap-3"><span className="chart-icon" style={{ color, backgroundColor: color + '12', borderColor: color + '22' }}><Icon size={17} /></span><div><h4 className="card-title">{title}</h4><p className="card-subtitle">{subtitle}</p></div></div>
        <span className="icon-button subtle" aria-hidden="true"><span className="text-[16px] leading-none">···</span></span>
      </div>
      <div className="chart-current"><span className="text-[28px] font-semibold tracking-[-0.05em] text-white">{latest}</span><span className="mb-1 text-sm text-slate-500">{unit}</span><span className="ml-auto inline-flex items-center gap-1 text-[10px] text-emerald-300"><span className="pulse-dot" /> {latestSource === 'mixed' ? 'Mixed sources' : latestSource === 'mqtt' ? 'MQTT' : 'API'}</span></div>
      <div className="chart-wrap" role="img" aria-label={title + ' readings trend from backend history'}>
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 8, right: 8, left: -22, bottom: 0 }}>
            <defs><linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={color} stopOpacity={0.26} /><stop offset="96%" stopColor={color} stopOpacity={0} /></linearGradient></defs>
            <CartesianGrid stroke="rgba(148,163,184,0.08)" vertical={false} />
            <XAxis dataKey="time" tickLine={false} axisLine={false} tick={{ fill: '#64748b', fontSize: 10 }} interval={2} dy={8} />
            <YAxis tickLine={false} axisLine={false} tick={{ fill: '#64748b', fontSize: 10 }} width={34} />
            <Tooltip content={<ChartTooltip unit={unit} />} cursor={{ stroke: 'rgba(148,163,184,0.22)', strokeDasharray: '4 4' }} />
            <Area type="monotone" dataKey={dataKey} stroke={color} strokeWidth={2.3} fill={'url(#' + gradientId + ')'} activeDot={{ r: 4, strokeWidth: 0, fill: color }} animationDuration={500} />
          </AreaChart>
        </ResponsiveContainer>
      </div>
      <div className="flex items-center justify-between pt-1 text-[10px] text-slate-600"><span>Oldest</span><span>Backend stored readings</span><span>Latest</span></div>
    </article>
  )
}

export default SensorChart
