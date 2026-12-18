import React, { useEffect, useState } from 'react';
import { Boxes, AlertTriangle, Clock, RefreshCw, Sparkles, CheckCircle2 } from 'lucide-react';
import { api } from '../services/api';
import { InventoryItem } from '../types';

export const InventoryView: React.FC = () => {
  const [items, setItems] = useState<InventoryItem[]>([]);
  const [expiryAlerts, setExpiryAlerts] = useState<any[]>([]);

  useEffect(() => {
    api.getInventoryItems().then(setItems);
    api.getExpiryAlerts().then(setExpiryAlerts);
  }, []);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-extrabold text-white tracking-tight flex items-center gap-2">
            <Boxes className="w-5 h-5 text-emerald-400" />
            Inventory & Expiry Intelligence
          </h1>
          <p className="text-xs text-slate-400">
            Real-time stock velocity, stockout countdown radar, and explainable reorder suggestions.
          </p>
        </div>

        <div className="flex items-center gap-2 bg-rose-500/10 border border-rose-500/30 text-rose-300 px-3 py-1 rounded-full text-xs font-semibold">
          <span className="w-2 h-2 rounded-full bg-rose-500 animate-ping" />
          <span>Milk 1L Stockout Predicted in 3.2 Hours</span>
        </div>
      </div>

      {/* Expiry Alerts Header Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {expiryAlerts.map((exp, idx) => (
          <div key={idx} className="p-4 rounded-2xl bg-slate-900 border border-slate-800 flex items-start justify-between gap-3">
            <div className="space-y-1">
              <span className="text-[10px] uppercase font-bold text-rose-400 bg-rose-950/60 px-2 py-0.5 rounded border border-rose-800/30">
                Expires in {exp.days_left} {exp.days_left === 1 ? 'Day' : 'Days'}
              </span>
              <h4 className="text-xs font-bold text-white mt-1">{exp.product_name}</h4>
              <p className="text-[11px] text-slate-400">{exp.action}</p>
            </div>
            <span className="text-sm font-mono font-bold text-white bg-slate-800 px-2 py-1 rounded-lg">
              {exp.qty} units
            </span>
          </div>
        ))}
      </div>

      {/* Inventory Master Table */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-2xl overflow-hidden shadow-xl">
        <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between">
          <h2 className="text-sm font-bold text-white">Live Shelf Stock & AI Reorder Predictions</h2>
          <span className="text-xs text-slate-400">6 Monitored SKUs</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950/60 text-slate-400 uppercase font-mono text-[10px] border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Product / SKU</th>
                <th className="py-3 px-4">Category</th>
                <th className="py-3 px-4">Current Stock</th>
                <th className="py-3 px-4">Stockout Risk</th>
                <th className="py-3 px-4">AI Recommended Order</th>
                <th className="py-3 px-4">Reasoning</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 text-slate-300">
              {items.map(item => {
                const isCritical = item.stockout_risk === 'critical';
                return (
                  <tr key={item.product_id} className="hover:bg-slate-800/40 transition">
                    <td className="py-3 px-4">
                      <strong className="text-white block">{item.name}</strong>
                      <span className="text-[10px] text-slate-500 font-mono">{item.sku} • {item.location_zone}</span>
                    </td>
                    <td className="py-3 px-4">{item.category}</td>
                    <td className="py-3 px-4 font-mono font-bold text-white">
                      {item.current_stock} / {item.max_stock_level}
                    </td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                        isCritical
                          ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30 animate-pulse'
                          : 'bg-emerald-500/10 text-emerald-400'
                      }`}>
                        {isCritical ? `${item.predicted_stockout_hours}h remaining` : 'Optimal'}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-bold text-emerald-400 font-mono">
                      {item.recommended_reorder_qty > 0 ? `+${item.recommended_reorder_qty} units` : 'None required'}
                    </td>
                    <td className="py-3 px-4 text-[11px] text-slate-400 max-w-xs">{item.reasoning}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};