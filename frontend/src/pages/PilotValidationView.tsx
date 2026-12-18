import React, { useEffect, useState } from 'react';
import {
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  AlertCircle,
  TrendingUp,
  Clock,
  DollarSign,
  Users,
  Activity,
  Sparkles,
  ArrowRight,
  RefreshCw,
  Scale,
  FileCheck,
  Layers,
  BarChart3,
  Calendar
} from 'lucide-react';
import { api } from '../services/api';
import { PilotValidationResponse, ClassifiedMetric } from '../types';

export const PilotValidationView: React.FC = () => {
  const [data, setData] = useState<PilotValidationResponse | null>(null);
  const [baselineHours, setBaselineHours] = useState<number>(24);
  const [interventionHours, setInterventionHours] = useState<number>(12);
  const [minQueueSamples, setMinQueueSamples] = useState<number>(5);
  const [minTxSamples, setMinTxSamples] = useState<number>(10);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isSeeding, setIsSeeding] = useState<boolean>(false);
  const [notification, setNotification] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const res = await api.getPilotValidation(
        baselineHours,
        interventionHours,
        minQueueSamples,
        minTxSamples
      );
      setData(res);
    } catch (e: any) {
      console.error('Failed to load pilot validation telemetry:', e);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 15000);
    return () => clearInterval(interval);
  }, [baselineHours, interventionHours, minQueueSamples, minTxSamples]);

  const handleSeedScenario = async () => {
    setIsSeeding(true);
    try {
      const res = await api.seedPilotScenario();
      await loadData();
      setNotification({
        type: 'success',
        message: res.message || 'Controlled pilot baseline & intervention dataset seeded.'
      });
    } catch (err: any) {
      setNotification({ type: 'error', message: err?.message || 'Failed to seed pilot scenario.' });
    } finally {
      setIsSeeding(false);
      setTimeout(() => setNotification(null), 4000);
    }
  };

  const renderBadge = (classification?: string) => {
    if (!classification) return null;
    switch (classification) {
      case 'OBSERVED FACT':
        return (
          <span className="px-2 py-0.5 rounded-full bg-blue-500/15 border border-blue-500/40 text-blue-400 text-[9px] font-black uppercase tracking-wider">
            OBSERVED FACT
          </span>
        );
      case 'CALCULATED ESTIMATE':
        return (
          <span className="px-2 py-0.5 rounded-full bg-purple-500/15 border border-purple-500/40 text-purple-400 text-[9px] font-black uppercase tracking-wider">
            CALCULATED ESTIMATE
          </span>
        );
      case 'OBSERVED CORRELATION':
        return (
          <span className="px-2 py-0.5 rounded-full bg-indigo-500/15 border border-indigo-500/40 text-indigo-400 text-[9px] font-black uppercase tracking-wider">
            OBSERVED CORRELATION
          </span>
        );
      case 'FORECAST':
        return (
          <span className="px-2 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/40 text-emerald-400 text-[9px] font-black uppercase tracking-wider">
            FORECAST
          </span>
        );
      case 'DEMO DATA':
      default:
        return (
          <span className="px-2 py-0.5 rounded-full bg-amber-500/15 border border-amber-500/40 text-amber-400 text-[9px] font-black uppercase tracking-wider">
            DEMO DATA
          </span>
        );
    }
  };

  const qm = data?.queue_metrics;
  const tm = data?.transaction_metrics;
  const fm = data?.financial_metrics;
  const dq = data?.data_quality;
  const attr = data?.attribution;

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto animate-fadeIn text-slate-100">
      {/* Toast Notification */}
      {notification && (
        <div
          className={`p-4 rounded-2xl flex items-center justify-between border ${
            notification.type === 'success'
              ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
              : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
          }`}
        >
          <div className="flex items-center gap-2 text-xs font-semibold">
            {notification.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4" />
            ) : (
              <AlertCircle className="w-4 h-4" />
            )}
            {notification.message}
          </div>
          <button onClick={() => setNotification(null)} className="text-xs opacity-70 hover:opacity-100">
            Dismiss
          </button>
        </div>
      )}

      {/* Main Header Banner */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 bg-slate-900/90 border border-slate-800 p-6 rounded-3xl backdrop-blur-md">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
              <Scale className="w-6 h-6 text-indigo-400" />
              Pilot Validation & Business Case Verifier
            </h1>
            {data?.is_demo ? (
              <span className="px-3 py-1 rounded-full bg-amber-500/15 border border-amber-500/40 text-amber-400 text-xs font-extrabold tracking-wider uppercase flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5" />
                DEMO PILOT DATA
              </span>
            ) : (
              <span className="px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/40 text-emerald-400 text-xs font-extrabold tracking-wider uppercase flex items-center gap-1.5">
                <ShieldCheck className="w-3.5 h-3.5" />
                LIVE PILOT OBSERVATIONS
              </span>
            )}
          </div>
          <p className="text-xs text-slate-400 mt-1 max-w-3xl">
            Controlled before-vs-after pilot validation: evaluates queue relief, transaction velocity, and realized ROI
            with explicit metric classifications and non-causal attribution transparency.
          </p>
        </div>

        {/* Action Controls */}
        <div className="flex items-center gap-2.5 flex-wrap">
          <button
            onClick={handleSeedScenario}
            disabled={isSeeding}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-bold text-xs flex items-center gap-1.5 shadow-lg shadow-indigo-600/25 transition"
          >
            <Sparkles className="w-4 h-4" />
            Seed Controlled Pilot Dataset
          </button>
          <button
            onClick={loadData}
            disabled={isLoading}
            className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-slate-200 font-semibold text-xs flex items-center gap-1.5 border border-slate-700 transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            Refresh Telemetry
          </button>
        </div>
      </div>

      {/* Mandatory Metric Classification Legend */}
      <div className="p-4 rounded-2xl bg-slate-950/80 border border-slate-800/80 flex flex-wrap items-center gap-3 text-xs">
        <span className="font-bold text-slate-400 text-[10px] uppercase tracking-wider mr-2">
          Metric Governance:
        </span>
        <div className="flex items-center gap-1.5">
          {renderBadge('OBSERVED FACT')}
          <span className="text-[11px] text-slate-400">Directly Measured Telemetry</span>
        </div>
        <div className="flex items-center gap-1.5">
          {renderBadge('CALCULATED ESTIMATE')}
          <span className="text-[11px] text-slate-400">Model-Estimated Impact</span>
        </div>
        <div className="flex items-center gap-1.5">
          {renderBadge('OBSERVED CORRELATION')}
          <span className="text-[11px] text-slate-400">Statistical Association</span>
        </div>
        <div className="flex items-center gap-1.5">
          {renderBadge('FORECAST')}
          <span className="text-[11px] text-slate-400">Projected Run Rate</span>
        </div>
      </div>

      {/* Period Timeline Card */}
      <div className="p-5 rounded-3xl bg-slate-900 border border-slate-800 grid grid-cols-1 md:grid-cols-3 gap-4 items-center">
        <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800/80 space-y-1">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">
              Baseline Period ($T_0$)
            </span>
            {renderBadge(data?.periods?.baseline_period?.duration_hours?.classification)}
          </div>
          <strong className="text-sm text-white block">
            {data?.periods?.baseline_period?.duration_hours?.value} Hours Reference Window
          </strong>
          <span className="text-[10px] text-slate-400 font-mono block">
            {data?.periods?.baseline_period?.start
              ? new Date(data.periods.baseline_period.start).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
              : 'T-24h'}{' '}
            &rarr;{' '}
            {data?.periods?.baseline_period?.end
              ? new Date(data.periods.baseline_period.end).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
              : 'T-12h'}
          </span>
        </div>

        <div className="flex flex-col items-center justify-center p-2 text-center space-y-1">
          <div className="p-2 rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/30">
            <ArrowRight className="w-5 h-5" />
          </div>
          <span className="text-[10px] font-bold text-indigo-300 uppercase tracking-wide">
            Manager Intervention Deployed
          </span>
          <span className="text-[10px] text-slate-500">
            {attr?.manager_actions_in_window?.[0]?.title || 'Auxiliary Counter Opened'}
          </span>
        </div>

        <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800/80 space-y-1">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">
              Intervention Period ($T_1$)
            </span>
            {renderBadge(data?.periods?.intervention_period?.duration_hours?.classification)}
          </div>
          <strong className="text-sm text-white block">
            {data?.periods?.intervention_period?.duration_hours?.value} Hours Active Evaluation
          </strong>
          <span className="text-[10px] text-slate-400 font-mono block">
            {data?.periods?.intervention_period?.start
              ? new Date(data.periods.intervention_period.start).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
              : 'T-12h'}{' '}
            &rarr;{' '}
            {data?.periods?.intervention_period?.end
              ? new Date(data.periods.intervention_period.end).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
              : 'Now'}
          </span>
        </div>
      </div>

      {/* Core Outcome KPI Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Card 1: Queue Wait Time */}
        <div className="p-5 rounded-3xl bg-slate-900 border border-slate-800 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Queue Wait Time</span>
            {renderBadge(qm?.wait_time_reduction_pct?.classification)}
          </div>
          <div className="flex items-baseline gap-2">
            <strong className="text-2xl font-black text-emerald-400">
              {qm?.intervention_avg_wait_time_min?.value} min
            </strong>
            <span className="text-xs text-slate-500 line-through">
              {qm?.baseline_avg_wait_time_min?.value} min
            </span>
          </div>
          <div className="flex items-center justify-between text-[11px] pt-1 border-t border-slate-800/80">
            <span className="text-slate-400">Relative Reduction:</span>
            <span className="font-extrabold text-emerald-400">
              -{qm?.wait_time_reduction_pct?.value}%
            </span>
          </div>
        </div>

        {/* Card 2: Queue Depth */}
        <div className="p-5 rounded-3xl bg-slate-900 border border-slate-800 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Average Queue Length</span>
            {renderBadge(qm?.intervention_avg_queue_len?.classification)}
          </div>
          <div className="flex items-baseline gap-2">
            <strong className="text-2xl font-black text-white">
              {qm?.intervention_avg_queue_len?.value} people
            </strong>
            <span className="text-xs text-slate-500 line-through">
              {qm?.baseline_avg_queue_len?.value} people
            </span>
          </div>
          <div className="flex items-center justify-between text-[11px] pt-1 border-t border-slate-800/80">
            <span className="text-slate-400">Samples Evaluated:</span>
            <span className="font-mono text-slate-300">
              {qm?.baseline_samples_count?.value} base / {qm?.intervention_samples_count?.value} interv
            </span>
          </div>
        </div>

        {/* Card 3: Transaction Velocity */}
        <div className="p-5 rounded-3xl bg-slate-900 border border-slate-800 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Transaction Velocity</span>
            {renderBadge(tm?.velocity_change_pct?.classification)}
          </div>
          <div className="flex items-baseline gap-2">
            <strong className="text-2xl font-black text-indigo-400">
              {tm?.intervention_velocity_per_hr?.value} tx/hr
            </strong>
            <span className="text-xs text-slate-500">
              from {tm?.baseline_velocity_per_hr?.value} tx/hr
            </span>
          </div>
          <div className="flex items-center justify-between text-[11px] pt-1 border-t border-slate-800/80">
            <span className="text-slate-400">Throughput Velocity Gain:</span>
            <span className="font-extrabold text-indigo-400">
              +{tm?.velocity_change_pct?.value}%
            </span>
          </div>
        </div>

        {/* Card 4: Value Protected */}
        <div className="p-5 rounded-3xl bg-slate-900 border border-slate-800 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Estimated Value Protected</span>
            {renderBadge(fm?.estimated_value_protected?.classification)}
          </div>
          <div className="flex items-baseline gap-2">
            <strong className="text-2xl font-black text-emerald-400">
              ${fm?.estimated_value_protected?.value?.toFixed(2)}
            </strong>
            <span className="text-xs text-slate-500">
              ROI: {fm?.realized_roi_multiple?.value}x
            </span>
          </div>
          <div className="flex items-center justify-between text-[11px] pt-1 border-t border-slate-800/80">
            <span className="text-slate-400">Annual Run-Rate Forecast:</span>
            <span className="font-extrabold text-emerald-400">
              ${fm?.annualized_run_rate_forecast?.value?.toLocaleString()}
            </span>
          </div>
        </div>
      </div>

      {/* Detailed Before-vs-After Comparison Matrix */}
      <div className="p-6 rounded-3xl bg-slate-900 border border-slate-800 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <BarChart3 className="w-4 h-4 text-indigo-400" />
              Pilot Outcome Verification Matrix (Before vs After)
            </h3>
            <p className="text-[11px] text-slate-400">
              Comprehensive empirical breakdown across CV queue dynamics, POS transaction volume, and financial protection.
            </p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-950/60 text-slate-400 font-bold uppercase text-[10px] tracking-wider border-b border-slate-800">
              <tr>
                <th className="p-3">Performance Dimension</th>
                <th className="p-3">Baseline Period ($T_0$)</th>
                <th className="p-3">Intervention Period ($T_1$)</th>
                <th className="p-3">Observed Change</th>
                <th className="p-3">Governance Classification</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-mono text-[11px]">
              {/* Row: Wait Time (Minutes) */}
              <tr className="hover:bg-slate-800/40 transition">
                <td className="p-3 font-sans font-semibold text-white">Average Queue Wait Time</td>
                <td className="p-3 text-rose-400 font-bold">{qm?.baseline_avg_wait_time_min?.value} min</td>
                <td className="p-3 text-emerald-400 font-bold">{qm?.intervention_avg_wait_time_min?.value} min</td>
                <td className="p-3 font-extrabold text-emerald-400">-{qm?.wait_time_reduction_pct?.value}%</td>
                <td className="p-3 font-sans">{renderBadge(qm?.wait_time_reduction_pct?.classification)}</td>
              </tr>

              {/* Row: Queue Wait Duration (Seconds) */}
              <tr className="hover:bg-slate-800/40 transition">
                <td className="p-3 font-sans font-semibold text-white">Queue Dwell Duration (Sec)</td>
                <td className="p-3 text-slate-300">{qm?.baseline_avg_wait_time_sec?.value}s</td>
                <td className="p-3 text-slate-300">{qm?.intervention_avg_wait_time_sec?.value}s</td>
                <td className="p-3 text-emerald-400">{qm?.wait_time_change_sec?.value}s</td>
                <td className="p-3 font-sans">{renderBadge(qm?.wait_time_change_sec?.classification)}</td>
              </tr>

              {/* Row: Queue Depth */}
              <tr className="hover:bg-slate-800/40 transition">
                <td className="p-3 font-sans font-semibold text-white">Average Queue Depth</td>
                <td className="p-3 text-slate-300">{qm?.baseline_avg_queue_len?.value} people</td>
                <td className="p-3 text-slate-300">{qm?.intervention_avg_queue_len?.value} people</td>
                <td className="p-3 text-emerald-400">
                  {((qm?.intervention_avg_queue_len?.value ?? 0) - (qm?.baseline_avg_queue_len?.value ?? 0)).toFixed(1)} people
                </td>
                <td className="p-3 font-sans">{renderBadge(qm?.intervention_avg_queue_len?.classification)}</td>
              </tr>

              {/* Row: Completed Transactions */}
              <tr className="hover:bg-slate-800/40 transition">
                <td className="p-3 font-sans font-semibold text-white">Completed POS Transactions</td>
                <td className="p-3 text-slate-300">{tm?.baseline_transactions_count?.value} tx</td>
                <td className="p-3 text-slate-300">{tm?.intervention_transactions_count?.value} tx</td>
                <td className="p-3 text-indigo-400 font-bold">
                  +{((tm?.intervention_transactions_count?.value ?? 0) - (tm?.baseline_transactions_count?.value ?? 0))} tx
                </td>
                <td className="p-3 font-sans">{renderBadge(tm?.intervention_transactions_count?.classification)}</td>
              </tr>

              {/* Row: Sales Revenue */}
              <tr className="hover:bg-slate-800/40 transition">
                <td className="p-3 font-sans font-semibold text-white">Total Gross Sales Volume</td>
                <td className="p-3 text-slate-300">${tm?.baseline_sales_volume?.value?.toFixed(2)}</td>
                <td className="p-3 text-slate-300">${tm?.intervention_sales_volume?.value?.toFixed(2)}</td>
                <td className="p-3 text-emerald-400 font-bold">
                  +${((tm?.intervention_sales_volume?.value ?? 0) - (tm?.baseline_sales_volume?.value ?? 0)).toFixed(2)}
                </td>
                <td className="p-3 font-sans">{renderBadge(tm?.intervention_sales_volume?.classification)}</td>
              </tr>

              {/* Row: Average Basket Value */}
              <tr className="hover:bg-slate-800/40 transition">
                <td className="p-3 font-sans font-semibold text-white">Average Basket Value (AOV)</td>
                <td className="p-3 text-slate-300">${tm?.baseline_average_basket?.value?.toFixed(2)}</td>
                <td className="p-3 text-slate-300">${tm?.intervention_average_basket?.value?.toFixed(2)}</td>
                <td className="p-3 text-slate-300">
                  ${((tm?.intervention_average_basket?.value ?? 0) - (tm?.baseline_average_basket?.value ?? 0)).toFixed(2)}
                </td>
                <td className="p-3 font-sans">{renderBadge(tm?.intervention_average_basket?.classification)}</td>
              </tr>

              {/* Row: Transaction Rate Velocity */}
              <tr className="hover:bg-slate-800/40 transition">
                <td className="p-3 font-sans font-semibold text-white">Hourly Transaction Velocity</td>
                <td className="p-3 text-slate-300">{tm?.baseline_velocity_per_hr?.value} tx/hr</td>
                <td className="p-3 text-slate-300">{tm?.intervention_velocity_per_hr?.value} tx/hr</td>
                <td className="p-3 text-indigo-400 font-extrabold">+{tm?.velocity_change_pct?.value}%</td>
                <td className="p-3 font-sans">{renderBadge(tm?.velocity_change_pct?.classification)}</td>
              </tr>

              {/* Row: Revenue At Risk */}
              <tr className="hover:bg-slate-800/40 transition">
                <td className="p-3 font-sans font-semibold text-white">Estimated Revenue at Risk</td>
                <td className="p-3 text-rose-400 font-bold">${fm?.estimated_revenue_at_risk?.value?.toFixed(2)}</td>
                <td className="p-3 text-emerald-400 font-bold">$0.00 (Mitigated)</td>
                <td className="p-3 text-emerald-400 font-bold">100% Mitigated</td>
                <td className="p-3 font-sans">{renderBadge(fm?.estimated_revenue_at_risk?.classification)}</td>
              </tr>

              {/* Row: Value Protected */}
              <tr className="hover:bg-slate-800/40 transition">
                <td className="p-3 font-sans font-semibold text-white">Realized Value Protected</td>
                <td className="p-3 text-slate-500">-</td>
                <td className="p-3 text-emerald-400 font-bold">${fm?.estimated_value_protected?.value?.toFixed(2)}</td>
                <td className="p-3 text-emerald-400 font-extrabold">+${fm?.estimated_value_protected?.value?.toFixed(2)}</td>
                <td className="p-3 font-sans">{renderBadge(fm?.estimated_value_protected?.classification)}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {/* Two Column Section: Data Quality Guardrails & Non-Causal Attribution */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: Sample Size & Data Quality Guardrails */}
        <div className="p-6 rounded-3xl bg-slate-900 border border-slate-800 space-y-4 flex flex-col justify-between">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <FileCheck className="w-4 h-4 text-emerald-400" />
                Sample Size & Data Quality Guardrails
              </h3>
              <span
                className={`px-2.5 py-0.5 rounded-full text-[10px] font-black uppercase ${
                  (dq?.quality_score ?? 0) >= 80
                    ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30'
                    : 'bg-amber-500/15 text-amber-400 border border-amber-500/30'
                }`}
              >
                Quality Score: {dq?.quality_score ?? 0}% ({dq?.quality_tier})
              </span>
            </div>

            <div className="grid grid-cols-2 gap-3 pt-1">
              <div className="p-3 rounded-2xl bg-slate-950 border border-slate-800/80">
                <span className="text-[10px] font-bold text-slate-500 uppercase block">Queue Samples (Min: {dq?.min_queue_samples_threshold})</span>
                <strong className="text-sm text-slate-200">
                  {dq?.baseline_queue_samples} base / {dq?.intervention_queue_samples} interv
                </strong>
              </div>
              <div className="p-3 rounded-2xl bg-slate-950 border border-slate-800/80">
                <span className="text-[10px] font-bold text-slate-500 uppercase block">Tx Samples (Min: {dq?.min_tx_samples_threshold})</span>
                <strong className="text-sm text-slate-200">
                  {dq?.baseline_tx_samples} base / {dq?.intervention_tx_samples} interv
                </strong>
              </div>
            </div>

            {/* Quality Warnings List */}
            {dq?.warnings && dq.warnings.length > 0 ? (
              <div className="space-y-1.5 border border-slate-800 rounded-2xl p-3 bg-slate-950/60 text-[11px]">
                <span className="font-bold text-amber-400 text-[10px] uppercase tracking-wider block">
                  Active Quality & Sample Size Advisories:
                </span>
                {dq.warnings.map((w, idx) => (
                  <div key={idx} className="flex items-start gap-2 text-slate-300">
                    <AlertTriangle className="w-3.5 h-3.5 text-amber-400 shrink-0 mt-0.5" />
                    <span>{w}</span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="p-3 rounded-2xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>Telemetry exceeds minimum statistical sample size criteria.</span>
              </div>
            )}
          </div>
        </div>

        {/* Right: Non-Causal Attribution & Statistical Governance */}
        <div className="p-6 rounded-3xl bg-slate-900 border border-slate-800 space-y-4 flex flex-col justify-between">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-indigo-400" />
                Attribution & Non-Causal Governance
              </h3>
              <span className="px-2.5 py-0.5 rounded-full bg-indigo-500/15 text-indigo-400 border border-indigo-500/30 text-[10px] font-black uppercase">
                {attr?.confidence_level?.toUpperCase()} CONFIDENCE
              </span>
            </div>

            <div className="p-3.5 rounded-2xl bg-slate-950 border border-slate-800/80 space-y-1">
              <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">
                Attribution Evaluation:
              </span>
              <strong className="text-xs font-semibold text-white block">{attr?.confidence_label}</strong>
              <p className="text-[11px] text-slate-400 leading-relaxed pt-1">{attr?.causality_disclaimer}</p>
            </div>

            {/* Documented Manager Action */}
            <div className="p-3 rounded-2xl bg-slate-950/60 border border-slate-800/80 space-y-1.5 text-xs">
              <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">
                Associated Manager Intervention:
              </span>
              {attr?.manager_actions_in_window && attr.manager_actions_in_window.length > 0 ? (
                attr.manager_actions_in_window.map(act => (
                  <div key={act.action_id} className="flex items-center justify-between font-mono text-[11px]">
                    <span className="text-slate-200 font-sans font-medium">{act.title}</span>
                    <span className="text-emerald-400 uppercase font-bold text-[10px]">[{act.status}]</span>
                  </div>
                ))
              ) : (
                <span className="text-slate-500">No explicit manager action logged in evaluation window.</span>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
