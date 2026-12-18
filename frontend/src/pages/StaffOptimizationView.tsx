import React, { useEffect, useState } from 'react';
import { UserCheck, Clock, Users, Zap, CheckCircle2 } from 'lucide-react';
import { api } from '../services/api';

export const StaffOptimizationView: React.FC = () => {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    api.getStaffRecommendations().then(setData);
  }, []);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-extrabold text-white tracking-tight flex items-center gap-2">
            <UserCheck className="w-5 h-5 text-emerald-400" />
            Staff & Counter Allocation Advisor
          </h1>
          <p className="text-xs text-slate-400">
            Workforce load optimization. Manager retains complete approval authority.
          </p>
        </div>
      </div>

      {/* Current Duty Allocation */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {data?.counter_allocation?.map((ca: any, idx: number) => (
          <div key={idx} className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-2">
            <div className="flex items-center justify-between">
              <strong className="text-white text-xs">{ca.counter}</strong>
              <span className={`text-[10px] px-2 py-0.5 rounded font-bold ${
                ca.status.includes('Urgent') ? 'bg-rose-500/20 text-rose-300 animate-pulse' : 'bg-emerald-500/20 text-emerald-300'
              }`}>
                {ca.status}
              </span>
            </div>
            <p className="text-xs text-slate-300">{ca.staff_assigned}</p>
          </div>
        ))}
      </div>

      {/* Hourly Shift Workload Advisor */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 shadow-xl space-y-3">
        <h2 className="text-sm font-bold text-white">Recommended Shift Staffing Roster</h2>
        <div className="space-y-2">
          {data?.hourly_roster_recommendations?.map((r: any, idx: number) => (
            <div key={idx} className="p-3 bg-slate-950/60 border border-slate-800 rounded-xl flex items-center justify-between text-xs">
              <div className="flex items-center gap-3">
                <Clock className="w-4 h-4 text-emerald-400" />
                <strong className="text-slate-200">{r.time_slot}</strong>
                <span className="text-slate-500">|</span>
                <span className="text-slate-400">Demand: <strong className="text-white">{r.demand_level}</strong></span>
              </div>
              <div className="flex items-center gap-4 text-slate-300">
                <span>Required Cashiers: <strong className="text-emerald-400">{r.required_cashiers}</strong></span>
                <span>Floor Support: <strong className="text-blue-400">{r.floor_staff}</strong></span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};