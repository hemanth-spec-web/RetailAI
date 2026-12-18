import React, { useEffect, useState } from 'react';
import { TrendingUp, CloudSun, Calendar, Sparkles } from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import { api } from '../services/api';

export const DemandForecastView: React.FC = () => {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    api.getDemandForecast('Fresh Whole Milk 1L').then(setData);
  }, []);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-extrabold text-white tracking-tight flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-emerald-400" />
            AI Demand Forecasting
          </h1>
          <p className="text-xs text-slate-400">
            Uncertainty confidence bands, day-of-week seasonality, and weather-driven demand projections.
          </p>
        </div>
      </div>

      {/* Forecast Chart */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 shadow-xl space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h2 className="text-sm font-bold text-white">7-Day Projected Demand Curve: Fresh Whole Milk 1L</h2>
            <p className="text-[11px] text-slate-400">Projected demand with 90% confidence boundary intervals</p>
          </div>
          <div className="flex items-center gap-3 text-xs">
            <span className="flex items-center gap-1 text-emerald-400">
              <span className="w-2 h-2 rounded-full bg-emerald-400" /> Projected Demand
            </span>
            <span className="flex items-center gap-1 text-purple-400">
              <span className="w-2 h-2 rounded-full bg-purple-400" /> Uncertainty Range
            </span>
          </div>
        </div>

        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data?.forecast_points || []} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
              <defs>
                <linearGradient id="foreGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10b981" stopOpacity={0.4}/>
                  <stop offset="95%" stopColor="#10b981" stopOpacity={0}/>
                </linearGradient>
                <linearGradient id="boundGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#a855f7" stopOpacity={0.2}/>
                  <stop offset="95%" stopColor="#a855f7" stopOpacity={0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="date" stroke="#64748b" fontSize={10} />
              <YAxis stroke="#64748b" fontSize={10} />
              <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', fontSize: '12px' }} />
              <Area type="monotone" dataKey="upper_bound" stroke="#a855f7" strokeWidth={1} fillOpacity={1} fill="url(#boundGrad)" />
              <Area type="monotone" dataKey="forecast_demand" stroke="#10b981" strokeWidth={2.5} fillOpacity={1} fill="url(#foreGrad)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* External Demand Drivers */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
          <div className="flex items-center gap-2 text-amber-400 text-xs font-bold">
            <CloudSun className="w-4 h-4" /> Weather Impact Factor
          </div>
          <p className="text-white text-xs font-semibold mt-1">Sunny & Warm (22°C)</p>
          <p className="text-[11px] text-slate-400">+18% beverage and ice cream sales velocity</p>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
          <div className="flex items-center gap-2 text-blue-400 text-xs font-bold">
            <Calendar className="w-4 h-4" /> Weekend Surge Factor
          </div>
          <p className="text-white text-xs font-semibold mt-1">Saturday +35% Volume Multiplier</p>
          <p className="text-[11px] text-slate-400">Automated pre-buffer calculated into Friday reorders</p>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
          <div className="flex items-center gap-2 text-emerald-400 text-xs font-bold">
            <Sparkles className="w-4 h-4" /> Model Confidence
          </div>
          <p className="text-white text-xs font-semibold mt-1">89.4% Historical Accuracy</p>
          <p className="text-[11px] text-slate-400">Trained on 14 months of POS transactions</p>
        </div>
      </div>
    </div>
  );
};