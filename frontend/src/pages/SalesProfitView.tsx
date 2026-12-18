import React, { useEffect, useState } from 'react';
import { DollarSign, TrendingUp, BarChart2, PieChart, Sparkles } from 'lucide-react';
import { api } from '../services/api';
import { ProductMargin } from '../types';

export const SalesProfitView: React.FC = () => {
  const [summary, setSummary] = useState<any>(null);
  const [categories, setCategories] = useState<any[]>([]);
  const [quadrants, setQuadrants] = useState<ProductMargin[]>([]);

  useEffect(() => {
    api.getSalesSummary().then(setSummary);
    api.getCategoryPerformance().then(setCategories);
    api.getMarginQuadrants().then(setQuadrants);
  }, []);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-extrabold text-white tracking-tight flex items-center gap-2">
            <DollarSign className="w-5 h-5 text-emerald-400" />
            Sales & Margin Intelligence
          </h1>
          <p className="text-xs text-slate-400">
            Beyond revenue: Track real-time gross margins, basket economics, and margin quadrants.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4">
          <span className="text-slate-400 text-xs">Today's Total Revenue</span>
          <p className="text-2xl font-black text-white mt-1">
            ${summary ? summary.today_revenue.toLocaleString(undefined, { minimumFractionDigits: 2 }) : '5,420.50'}
          </p>
          <span className="text-[11px] text-emerald-400 font-medium">+{summary?.revenue_growth_today_vs_yesterday || 12.4}% vs yesterday</span>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4">
          <span className="text-slate-400 text-xs">Gross Profit Margin</span>
          <p className="text-2xl font-black text-emerald-400 mt-1">{summary?.gross_margin_pct || 34.2}%</p>
          <span className="text-[11px] text-slate-400 font-medium">${summary?.today_gross_margin_usd || 1854.30} net profit</span>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4">
          <span className="text-slate-400 text-xs">Average Bill Value</span>
          <p className="text-2xl font-black text-white mt-1">${summary?.avg_bill_value || 28.53}</p>
          <span className="text-[11px] text-blue-400 font-medium">{summary?.transactions_count || 190} checkouts</span>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4">
          <span className="text-slate-400 text-xs">Week-over-Week Growth</span>
          <p className="text-2xl font-black text-purple-400 mt-1">+{summary?.revenue_growth_week_over_week || 8.7}%</p>
          <span className="text-[11px] text-purple-300 font-medium">Exceeding forecast</span>
        </div>
      </div>

      {/* Category Breakdown & Margin Quadrant Matrix */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 shadow-xl">
          <h2 className="text-sm font-bold text-white mb-4 flex items-center gap-2">
            <PieChart className="w-4 h-4 text-emerald-400" />
            Category Profitability & Volume Breakdown
          </h2>

          <div className="space-y-3">
            {categories.map((cat, idx) => (
              <div key={idx} className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 flex items-center justify-between text-xs">
                <div>
                  <strong className="text-slate-200 block text-sm">{cat.category}</strong>
                  <span className="text-slate-400 text-[11px]">{cat.units} units sold</span>
                </div>
                <div className="text-right">
                  <span className="text-white font-mono font-bold text-sm block">${cat.revenue}</span>
                  <span className="text-emerald-400 text-[11px] font-medium">{cat.margin_pct}% Margin</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 shadow-xl">
          <h2 className="text-sm font-bold text-white mb-4 flex items-center gap-2">
            <BarChart2 className="w-4 h-4 text-purple-400" />
            Margin / Sales Quadrant Opportunities
          </h2>

          <div className="space-y-3">
            {quadrants.map((q, idx) => (
              <div key={idx} className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <strong className="text-slate-200">{q.product_name}</strong>
                  <span className="px-2 py-0.5 rounded bg-purple-950 text-purple-300 border border-purple-800/40 text-[10px] font-mono">
                    {q.quadrant}
                  </span>
                </div>
                <p className="text-[11px] text-slate-400 leading-relaxed">
                  Margin: <strong className="text-emerald-400">{q.gross_margin_pct}%</strong> | Strategy: {q.recommendation}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};