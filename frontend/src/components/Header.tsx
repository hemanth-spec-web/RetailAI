import React from 'react';
import { Store, ShieldCheck, Activity, Bell, Sparkles, RefreshCw, Layers } from 'lucide-react';

interface HeaderProps {
  currentTab: string;
  isDemoMode: boolean;
  onToggleDemo: () => void;
  onOpenOnboarding: () => void;
  openActionCenterCount: number;
}

export const Header: React.FC<HeaderProps> = ({
  currentTab,
  isDemoMode,
  onToggleDemo,
  onOpenOnboarding,
  openActionCenterCount
}) => {
  return (
    <header className="h-16 border-b border-slate-800 bg-[#0c1220]/90 backdrop-blur-md px-6 flex items-center justify-between sticky top-0 z-30">
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-emerald-600 to-teal-400 flex items-center justify-center font-bold text-slate-950 shadow-lg shadow-emerald-500/20">
            <Layers className="w-5 h-5" />
          </div>
          <div>
            <span className="font-extrabold text-base tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-white via-slate-200 to-emerald-400">
              Retail AI
            </span>
            <span className="text-[10px] text-emerald-400 font-mono ml-2 px-1.5 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/20">
              v1.0 OS
            </span>
          </div>
        </div>

        <div className="h-4 w-px bg-slate-800 mx-1 hidden sm:block" />

        {/* Store Switcher */}
        <div className="hidden sm:flex items-center gap-2 bg-slate-900/80 border border-slate-800 px-3 py-1.5 rounded-lg text-xs">
          <Store className="w-3.5 h-3.5 text-emerald-400" />
          <span className="font-semibold text-slate-200">ABC Supermarket (Downtown)</span>
          <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-300 font-medium">OPEN</span>
        </div>
      </div>

      <div className="flex items-center gap-3">
        {/* DEMO DATA Badge / Switcher */}
        <div className="flex items-center gap-2 bg-amber-500/10 border border-amber-500/30 px-3 py-1 rounded-full text-xs font-semibold text-amber-300 shadow-sm">
          <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
          <span>DEMO SIMULATION ACTIVE</span>
        </div>

        {/* Live Telemetry Ping */}
        <div className="hidden md:flex items-center gap-2 text-xs text-slate-400 bg-slate-900 border border-slate-800 px-3 py-1 rounded-lg">
          <Activity className="w-3.5 h-3.5 text-emerald-400 animate-spin" />
          <span>Edge Sync: 24ms</span>
        </div>

        {/* Action Center Trigger Badge */}
        {openActionCenterCount > 0 && (
          <div className="flex items-center gap-1.5 bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs px-2.5 py-1 rounded-lg font-medium">
            <span className="w-2 h-2 rounded-full bg-rose-500" />
            <span>{openActionCenterCount} Urgent Actions</span>
          </div>
        )}

        <button
          onClick={onOpenOnboarding}
          className="text-xs bg-slate-800 hover:bg-slate-700 text-slate-300 px-3 py-1.5 rounded-lg border border-slate-700 transition"
        >
          Setup Wizard
        </button>

        {/* User Role Profile */}
        <div className="flex items-center gap-2 pl-2 border-l border-slate-800">
          <div className="w-7 h-7 rounded-full bg-emerald-500/20 border border-emerald-500/30 flex items-center justify-center text-emerald-300 text-xs font-bold">
            ER
          </div>
          <div className="hidden lg:block text-left text-xs">
            <p className="font-medium text-slate-200 leading-tight">Elena Rostova</p>
            <p className="text-[10px] text-slate-400">Store Manager</p>
          </div>
        </div>
      </div>
    </header>
  );
};
