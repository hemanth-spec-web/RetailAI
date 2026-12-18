import React, { useEffect, useState } from 'react';
import { Building2, TrendingUp, CheckCircle2, AlertTriangle, ShieldCheck } from 'lucide-react';
import { api } from '../services/api';

export const MultiStoreView: React.FC = () => {
  const [stores, setStores] = useState<any[]>([]);

  useEffect(() => {
    api.getMultiStoreComparison().then(setStores);
  }, []);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-extrabold text-white tracking-tight flex items-center gap-2">
            <Building2 className="w-5 h-5 text-emerald-400" />
            Multi-Store Chain Management & Benchmarking
          </h1>
          <p className="text-xs text-slate-400">
            Compare store performance, compliance scores, and AI ROI across regional chains.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {stores.map(s => (
          <div key={s.store_id} className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 shadow-xl space-y-4">
            <div className="flex items-center justify-between">
              <strong className="text-base text-white">{s.name}</strong>
              <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 text-xs font-bold font-mono">
                {s.compliance_score}% Operational Score
              </span>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="p-3 bg-slate-950/60 rounded-xl border border-slate-800">
                <span className="text-slate-400 block text-[10px] uppercase">Today's Revenue</span>
                <strong className="text-white text-base font-black">${s.sales_today.toLocaleString()}</strong>
              </div>
              <div className="p-3 bg-slate-950/60 rounded-xl border border-slate-800">
                <span className="text-slate-400 block text-[10px] uppercase">Footfall & Conversion</span>
                <strong className="text-white text-base font-black">{s.visitors_today} ({s.conversion_rate}%)</strong>
              </div>
              <div className="p-3 bg-slate-950/60 rounded-xl border border-slate-800">
                <span className="text-slate-400 block text-[10px] uppercase">Avg Queue Latency</span>
                <strong className="text-amber-400 text-base font-black">{Math.floor(s.avg_queue_wait_sec / 60)}m {s.avg_queue_wait_sec % 60}s</strong>
              </div>
              <div className="p-3 bg-slate-950/60 rounded-xl border border-slate-800">
                <span className="text-slate-400 block text-[10px] uppercase">Estimated ROI Protected</span>
                <strong className="text-purple-300 text-base font-black">${s.roi_gain_usd.toLocaleString()}</strong>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};