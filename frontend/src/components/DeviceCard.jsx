import { Activity, BatteryMedium, Droplets, Fan, Leaf, MoreHorizontal, Radio, Server, Signal, Thermometer, Wifi, WifiOff } from 'lucide-react'
import { motion } from 'framer-motion'

const deviceIcons = { hub: Radio, plant: Leaf, workshop: Fan, server: Server }

function DeviceCard({ device, index }) {
  const Icon = deviceIcons[device.type] || Activity
  return (
    <motion.article layout className="panel-card device-card" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, scale: 0.97 }} transition={{ duration: 0.25, delay: index * 0.04 }}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3"><span className={'device-icon device-' + device.type}><Icon size={19} /></span><div className="min-w-0"><h4 className="truncate text-sm font-semibold text-white">{device.name}</h4><p className="mt-1 truncate text-[11px] text-slate-500">{device.location}</p></div></div>
        <span className="icon-button subtle !h-8 !w-8" aria-hidden="true"><MoreHorizontal size={17} /></span>
      </div>
      <div className="mt-4 flex items-center justify-between border-y border-white/[0.055] py-3">
        <span className={'status-pill ' + (device.online ? 'status-online' : 'status-offline')}>{device.online ? <Wifi size={12} /> : <WifiOff size={12} />}{device.online ? 'Online' : 'Offline'}</span>
        <span className="flex items-center gap-1.5 text-[10px] text-slate-500"><Signal size={13} className={device.online ? 'text-emerald-400' : 'text-slate-700'} />{device.online ? (device.signal == null ? 'Status reported' : device.signal + '% signal') : 'Offline'}</span>
      </div>
      <div className="mt-3 grid grid-cols-3 gap-2">
        <div className="device-reading"><span><Thermometer size={13} />Temp</span><strong>{device.temperature == null ? '—' : device.temperature.toFixed(1)}<small>{device.temperature == null ? '' : '°C'}</small></strong></div>
        <div className="device-reading"><span><Droplets size={13} />Humidity</span><strong>{device.humidity == null ? '—' : device.humidity.toFixed(0)}<small>{device.humidity == null ? '' : '%'}</small></strong></div>
        <div className="device-reading"><span><BatteryMedium size={13} />Battery</span><strong>{device.battery == null ? '—' : device.battery}<small>{device.battery == null ? '' : '%'}</small></strong></div>
      </div>
    </motion.article>
  )
}

export default DeviceCard
