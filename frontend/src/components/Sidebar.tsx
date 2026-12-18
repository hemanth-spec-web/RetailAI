import React from 'react';
import {
  LayoutDashboard,
  Zap,
  Users,
  Clock,
  Flame,
  DollarSign,
  Boxes,
  TrendingUp,
  UserCheck,
  Cpu,
  ShieldAlert,
  Bot,
  Building2,
  FileSpreadsheet,
  Link2,
  HeartPulse,
  Compass,
  Home,
  Scale,
  Server
} from 'lucide-react';

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  urgentCount: number;
}

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, setActiveTab, urgentCount }) => {
  const navSections = [
    {
      group: 'Overview',
      items: [
        { id: 'landing', label: 'Landing Page', icon: Home },
        { id: 'dashboard', label: 'Executive Pulse', icon: LayoutDashboard },
        { id: 'pilot-control-center', label: 'Pilot Control Center', icon: Compass, isSparkle: true },
        { id: 'revenue-intelligence', label: 'Revenue Intelligence', icon: TrendingUp },
        { id: 'pilot-validation', label: 'Pilot Validation V1', icon: Scale },
        { id: 'action-center', label: 'Action Center', icon: Zap, badge: urgentCount > 0 ? String(urgentCount) : undefined }
      ]
    },
    {
      group: 'Store Intelligence',
      items: [
        { id: 'customers', label: 'Customer Traffic', icon: Users },
        { id: 'queues', label: 'Queue Intelligence', icon: Clock },
        { id: 'digital-twin', label: '2D Floor Twin & Heatmaps', icon: Flame },
        { id: 'sales', label: 'Sales & Margins', icon: DollarSign },
        { id: 'inventory', label: 'Inventory & Expiry', icon: Boxes },
        { id: 'forecast', label: 'Demand Forecasting', icon: TrendingUp },
        { id: 'staff', label: 'Staff Optimization', icon: UserCheck }
      ]
    },
    {
      group: 'Operations & IoT',
      items: [
        { id: 'iot', label: 'IoT & Refrigeration', icon: Cpu },
        { id: 'safety', label: 'Loss & Safety Hazards', icon: ShieldAlert },
        { id: 'ai-assistant', label: 'AI Business Advisor', icon: Bot, isSparkle: true }
      ]
    },
    {
      group: 'Enterprise & Tools',
      items: [
        { id: 'multi-store', label: 'Multi-Store Chain', icon: Building2 },
        { id: 'reports', label: 'ROI Engine & Reports', icon: FileSpreadsheet },
        { id: 'integrations', label: 'Integrations Hub', icon: Link2 },
        { id: 'health', label: 'System Health', icon: HeartPulse },
        { id: 'onboarding', label: 'Store Setup (Wizard)', icon: Compass },
        { id: 'admin-setup', label: 'Deployment Setup (Admin)', icon: Server }
      ]
    }
  ];

  return (
    <aside className="w-64 bg-[#090d16] border-r border-slate-800/80 flex flex-col h-full sticky top-16 select-none overflow-y-auto">
      <div className="p-3 space-y-6">
        {navSections.map((sec, idx) => (
          <div key={idx}>
            <p className="px-3 text-[11px] font-bold uppercase tracking-wider text-slate-400 mb-2 font-mono">
              {sec.group}
            </p>
            <div className="space-y-0.5">
              {sec.items.map(item => {
                const Icon = item.icon;
                const isActive = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => setActiveTab(item.id)}
                    className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-all ${
                      isActive
                        ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-semibold'
                        : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/60'
                    }`}
                  >
                    <div className="flex items-center gap-2.5">
                      <Icon className={`w-4 h-4 ${isActive ? 'text-emerald-400' : 'text-slate-400'}`} />
                      <span>{item.label}</span>
                    </div>

                    {item.badge && (
                      <span className="text-[10px] px-1.5 py-0.2 rounded-full text-white font-bold bg-rose-500">
                        {item.badge}
                      </span>
                    )}
                    {item.isSparkle && !isActive && (
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-ping" />
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      <div className="mt-auto p-4 border-t border-slate-800/60 bg-slate-950/40">
        <div className="rounded-lg bg-emerald-950/30 border border-emerald-800/30 p-3">
          <div className="flex items-center gap-2 text-emerald-400 font-semibold text-xs mb-1">
            <Bot className="w-4 h-4" />
            <span>AI Store OS Active</span>
          </div>
          <p className="text-[11px] text-slate-400 leading-relaxed">
            Continuous loop: Observe → Predict → Recommend → Measure.
          </p>
        </div>
      </div>
    </aside>
  );
};
