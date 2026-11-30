import { Activity, Bell, ChartNoAxesCombined, Cpu, FolderKanban, History, LayoutDashboard, Network, Settings2, X } from 'lucide-react'

const items = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard, target: 'dashboard' },
  { id: 'devices', label: 'Devices', icon: Cpu, target: 'devices' },
  { id: 'projects', label: 'Projects', icon: FolderKanban, target: 'projects' },
  { id: 'registry', label: 'Device Registry', icon: Network, target: 'registry' },
  { id: 'analytics', label: 'Analytics', icon: ChartNoAxesCombined, target: 'analytics-page' },
  { id: 'activity', label: 'Activity History', icon: History, target: 'activity-page' },
  { id: 'alerts', label: 'Alerts', icon: Bell, target: 'alerts' },
  { id: 'settings', label: 'Settings', icon: Settings2, target: 'settings' },
]

function Sidebar({ activeNav, onNavigate, mobileOpen, onClose }) {
  const mobileClass = mobileOpen ? 'translate-x-0' : '-translate-x-full'
  return (
    <aside className={'sidebar fixed inset-y-0 left-0 z-50 flex w-[252px] flex-col px-4 pb-4 pt-5 transition-transform duration-300 lg:translate-x-0 ' + mobileClass}>
      <div className="mb-9 flex items-center justify-between px-2">
        <a href="#dashboard" className="flex items-center gap-3" onClick={() => onNavigate('dashboard')}>
          <span className="brand-mark"><Activity size={19} strokeWidth={2.5} /></span>
          <span className="leading-tight"><strong className="block text-[15px] font-bold tracking-[0.08em] text-white">NEXLAB</strong><small className="mt-1 block text-[9px] font-semibold tracking-[0.2em] text-cyan-400/80">IOT COMMAND</small></span>
        </a>
        <button className="icon-button lg:hidden" aria-label="Close navigation" onClick={onClose}><X size={18} /></button>
      </div>
      <div className="sidebar-label px-3">WORKSPACE</div>
      <nav className="mt-2 space-y-1" aria-label="Main navigation">
        {items.map(({ id, label, icon: Icon, target }) => {
          const active = activeNav === id
          return <a key={id} href={'#' + target} onClick={() => onNavigate(id)} className={'nav-link ' + (active ? 'nav-link-active' : '')} aria-current={active ? 'page' : undefined}>
            <Icon size={17} strokeWidth={active ? 2.2 : 1.8} /><span>{label}</span>{id === 'alerts' && <span className="nav-count">3</span>}
          </a>
        })}
      </nav>
      <div className="sidebar-spacer" />
      <div className="upgrade-card mb-4">
        <div className="upgrade-orb"><Activity size={16} /></div>
        <p className="text-[12px] font-semibold text-white">Simulation mode</p>
        <p className="mt-1 text-[11px] leading-5 text-slate-500">Dashboard readings come from the local API. Switches below remain preview-only.</p>
        <span className="mt-3 inline-flex items-center gap-1.5 text-[10px] font-semibold tracking-wide text-cyan-300"><span className="pulse-dot" /> API DATA · MQTT OPTIONAL</span>
      </div>
      <div className="sidebar-footer flex items-center justify-between border-t border-white/[0.06] px-2 pt-4 text-[10px] text-slate-600"><span>v0.3.0 · Phase 3</span><span>●●●</span></div>
    </aside>
  )
}

export default Sidebar
