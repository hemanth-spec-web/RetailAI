import React, { useEffect, useState } from 'react';
import { ShieldAlert, AlertOctagon, Eye, CheckCircle2, Shield } from 'lucide-react';
import { api } from '../services/api';

export const LossSafetyView: React.FC = () => {
  const [events, setEvents] = useState<any[]>([]);

  useEffect(() => {
    api.getSafetyEvents().then(setEvents);
  }, []);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-extrabold text-white tracking-tight flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-amber-400" />
            Safety Hazards & Privacy-Preserving Security
          </h1>
          <p className="text-xs text-slate-400">
            Automated CV detection of blocked exits, spills, and unusual after-hours events. Zero biometric profiling.
          </p>
        </div>

        <div className="flex items-center gap-2 bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 px-3 py-1 rounded-full text-xs font-medium">
          <Shield className="w-3.5 h-3.5" />
          <span>Strictly Non-Biometric Safety CV</span>
        </div>
      </div>

      <div className="space-y-4">
        {events.map((ev, idx) => (
          <div key={idx} className="p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-amber-400 uppercase font-mono">{ev.type}</span>
              <span className="text-[11px] text-slate-500">{ev.detected_at}</span>
            </div>

            <h3 className="text-sm font-bold text-white">{ev.zone}</h3>
            <p className="text-xs text-slate-300">{ev.description}</p>

            <div className="pt-2 border-t border-slate-800 flex items-center justify-between text-[11px]">
              <span className="text-emerald-400 font-medium">Action: {ev.action_taken}</span>
              <span className="text-slate-500 font-mono text-[10px]">{ev.privacy_mode}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};