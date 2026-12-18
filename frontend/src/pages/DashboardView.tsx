import React from 'react';
import { 
  Users, DollarSign, Clock, TrendingUp, Activity, ArrowUpRight, CheckCircle2, Zap, Sparkles, ArrowRight
} from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import { DashboardKPIs, HourlyTrafficPoint, AIInsight } from '../types';
import { CommercialDemoController } from '../components/CommercialDemoController';

interface DashboardViewProps {
  kpis: DashboardKPIs | null;
  hourlyTraffic: HourlyTrafficPoint[];
  topInsights: AIInsight[];
  onNavigateToActionCenter: () => void;
  onNavigateToTwin: () => void;
}

export const DashboardView: React.FC<DashboardViewProps> = ({
  kpis, hourlyTraffic, topInsights, onNavigateToActionCenter, onNavigateToTwin
}) => {
  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Commercial Demo Stepper */}
      <CommercialDemoController />
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-5 rounded-2xl bg-gradient-to-r from-emerald-950/40 via-slate-900 to-slate-900 border border-emerald-500/20 shadow-xl">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse" />
            <h1 className="text-xl font-extrabold text-white tracking-tight">How is my store doing right now?</h1>
          </div>
          <p className="text-xs text-slate-300">
            Store is <strong className="text-emerald-400">Open & Healthy</strong>. 
            Occupancy is <strong className="text-white">{kpis?.current_occupancy || 48} shoppers</strong> ({Math.round(((kpis?.current_occupancy || 48) / (kpis?.max_capacity || 150)) * 100)}% capacity). 
            2 actionable recommendations require manager attention.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            onClick={onNavigateToActionCenter}
            className="px-4 py-2 rounded-xl text-xs font-bold bg-rose-500 hover:bg-rose-400 text-white shadow-lg shadow-rose-500/20 flex items-center gap-1.5 transition"
          >
            <Zap className="w-3.5 h-3.5" /> View 2 Action Items
          </button>
          <button
            onClick={onNavigateToTwin}
            className="px-4 py-2 rounded-xl text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 flex items-center gap-1.5 transition"
          >
            <Activity className="w-3.5 h-3.5 text-emerald-400" /> Live 2D Twin
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 card-hover-effect">
          <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
            <span>Today's Sales</span>
            <div className="p-1.5 rounded-lg bg-emerald-500/10 text-emerald-400">
              <DollarSign className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-white">
            ${kpis ? kpis.today_sales.toLocaleString(undefined, { minimumFractionDigits: 2 }) : '5,420.50'}
          </div>
          <div className="flex items-center gap-1 text-[11px] text-emerald-400 mt-1 font-medium">
            <ArrowUpRight className="w-3.5 h-3.5" />
            <span>+{kpis?.sales_growth_pct || 12.4}% vs yesterday</span>
          </div>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 card-hover-effect">
          <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
            <span>Visitors & Footfall</span>
            <div className="p-1.5 rounded-lg bg-blue-500/10 text-blue-400">
              <Users className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-white">
            {kpis?.today_visitors || 412}
          </div>
          <div className="flex items-center gap-1 text-[11px] text-blue-400 mt-1 font-medium">
            <ArrowUpRight className="w-3.5 h-3.5" />
            <span>Conversion: {kpis?.conversion_rate_pct || 46.1}%</span>
          </div>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 card-hover-effect">
          <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
            <span>Average Queue Latency</span>
            <div className="p-1.5 rounded-lg bg-amber-500/10 text-amber-400">
              <Clock className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-white">
            {Math.floor((kpis?.avg_wait_time_sec || 185) / 60)}m {(kpis?.avg_wait_time_sec || 185) % 60}s
          </div>
          <div className="flex items-center gap-1 text-[11px] text-amber-400 mt-1 font-medium">
            <span>Counter 2 building queue</span>
          </div>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 card-hover-effect">
          <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
            <span>Estimated ROI Gain</span>
            <div className="p-1.5 rounded-lg bg-purple-500/10 text-purple-400">
              <Sparkles className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-purple-300">
            ${kpis ? kpis.estimated_roi_gain.toLocaleString(undefined, { minimumFractionDigits: 2 }) : '3,420.00'}
          </div>
          <div className="flex items-center gap-1 text-[11px] text-purple-400 mt-1 font-medium">
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>14 actions measured</span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-slate-900/80 border border-slate-800 rounded-2xl p-5 shadow-xl">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-white flex items-center gap-2">
                <TrendingUp className="w-4 h-4 text-emerald-400" />
                Hourly Customer Traffic vs Baseline & Forecast
              </h2>
              <p className="text-[11px] text-slate-400">Comparing Today vs Yesterday vs Last Week with AI Evening Surge Prediction</p>
            </div>
            <div className="flex items-center gap-3 text-[11px]">
              <span className="flex items-center gap-1 text-emerald-400 font-medium">
                <span className="w-2 h-2 rounded-full bg-emerald-400" /> Today
              </span>
              <span className="flex items-center gap-1 text-slate-400">
                <span className="w-2 h-2 rounded-full bg-slate-500" /> Yesterday
              </span>
              <span className="flex items-center gap-1 text-purple-400">
                <span className="w-2 h-2 rounded-full bg-purple-400" /> Predicted
              </span>
            </div>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={hourlyTraffic} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <defs>
                  <linearGradient id="todayGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.4}/>
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0}/>
                  </linearGradient>
                  <linearGradient id="predGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#a855f7" stopOpacity={0.3}/>
                    <stop offset="95%" stopColor="#a855f7" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="hour" stroke="#64748b" fontSize={10} />
                <YAxis stroke="#64748b" fontSize={10} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', fontSize: '12px' }} />
                <Area type="monotone" dataKey="yesterday" stroke="#64748b" strokeWidth={1.5} fill="none" strokeDasharray="3 3" />
                <Area type="monotone" dataKey="today" stroke="#10b981" strokeWidth={2.5} fillOpacity={1} fill="url(#todayGrad)" />
                <Area type="monotone" dataKey="predicted" stroke="#a855f7" strokeWidth={1.5} fillOpacity={1} fill="url(#predGrad)" strokeDasharray="4 4" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 flex flex-col justify-between shadow-xl">
          <div>
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-bold text-white flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-emerald-400" />
                Top AI Store Insights
              </h2>
              <span className="text-[10px] text-slate-400 uppercase font-mono">Ranked by Impact</span>
            </div>

            <div className="space-y-3">
              {topInsights.slice(0, 3).map((ins) => (
                <div key={ins.id} className="p-3 rounded-xl bg-slate-950/60 border border-slate-800/80 hover:border-slate-700 transition">
                  <div className="flex items-center gap-2 mb-1">
                    <span className={`w-2 h-2 rounded-full ${
                      ins.severity === 'critical' ? 'bg-rose-500 animate-ping' : (ins.severity === 'high' ? 'bg-amber-500' : 'bg-emerald-400')
                    }`} />
                    <p className="text-xs font-bold text-slate-200 truncate">{ins.title}</p>
                  </div>
                  <p className="text-[11px] text-slate-400 line-clamp-2 leading-relaxed">{ins.explanation}</p>
                  <div className="mt-2 pt-2 border-t border-slate-800/60 flex items-center justify-between text-[10px]">
                    <span className="text-emerald-400 font-medium">{ins.expected_impact}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <button
            onClick={onNavigateToActionCenter}
            className="w-full mt-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold flex items-center justify-center gap-1.5 transition border border-slate-700"
          >
            <span>Open Dedicated Action Center</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
};