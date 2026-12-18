import React, { useState, useEffect } from 'react';
import {
  TrendingUp,
  AlertTriangle,
  ShieldCheck,
  Zap,
  DollarSign,
  HelpCircle,
  Clock,
  ArrowRight,
  CheckCircle2,
  Building2,
  ChevronRight,
  RefreshCw,
  Info,
  Sliders,
  Layers,
  Sparkles,
  ExternalLink,
  X
} from 'lucide-react';
import { api } from '../services/api';
import {
  Opportunity,
  RevenueIntelligenceSummary,
  ValueProtectedRecord,
  StoreRankingItem,
  FinancialImpact
} from '../types';
import { CommercialDemoController } from '../components/CommercialDemoController';

export const RevenueIntelligenceView: React.FC = () => {
  const [summary, setSummary] = useState<RevenueIntelligenceSummary | null>(null);
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [valueProtectedData, setValueProtectedData] = useState<any>(null);
  const [storeRanking, setStoreRanking] = useState<StoreRankingItem[]>([]);
  const [selectedFilter, setSelectedFilter] = useState<string>('all');
  const [selectedOppForModal, setSelectedOppForModal] = useState<Opportunity | null>(null);
  const [deployingId, setDeployingId] = useState<string | null>(null);
  const [evaluatingId, setEvaluatingId] = useState<string | null>(null);
  const [actionSuccessMsg, setActionSuccessMsg] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const loadAllIntelligence = async () => {
    setIsLoading(true);
    try {
      const [sumRes, oppsRes, valRes, rankRes] = await Promise.all([
        api.getIntelligenceSummary(),
        api.getOpportunities(),
        api.getValueProtected(),
        api.getStoreRanking()
      ]);
      setSummary(sumRes);
      setOpportunities(oppsRes);
      setValueProtectedData(valRes);
      setStoreRanking(rankRes);
    } catch (err) {
      console.error('Failed to load revenue intelligence:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadAllIntelligence();
    const interval = setInterval(loadAllIntelligence, 10000);
    return () => clearInterval(interval);
  }, []);

  const handleDeploy = async (opp: Opportunity) => {
    setDeployingId(opp.id);
    try {
      const res = await api.deployOpportunity(opp.id, {
        assigned_to: 'Frontline Staff / Shift Lead',
        custom_notes: 'Deployed via Revenue Intelligence Dashboard'
      });
      if (res.success) {
        setActionSuccessMsg(`Action deployed for "${opp.title}". Telemetry baseline recorded.`);
        setTimeout(() => setActionSuccessMsg(null), 6000);
        loadAllIntelligence();
      }
    } catch (err) {
      console.error('Failed to deploy action:', err);
    } finally {
      setDeployingId(null);
    }
  };

  const handleEvaluateOutcome = async (actionId: string) => {
    setEvaluatingId(actionId);
    try {
      const res = await api.evaluateOpportunity(actionId, {
        feedback_notes: 'Closed-loop evaluation verified via live observation.'
      });
      if (res.success) {
        setActionSuccessMsg(`Outcome verified: ${res.improvement_percentage}% improvement. ${res.currency}${res.estimated_value_protected?.toLocaleString()} value protected!`);
        setTimeout(() => setActionSuccessMsg(null), 6000);
        loadAllIntelligence();
      }
    } catch (err) {
      console.error('Failed to evaluate outcome:', err);
    } finally {
      setEvaluatingId(null);
    }
  };

  const filteredOpps = opportunities.filter(o => {
    if (selectedFilter === 'all') return true;
    if (selectedFilter === 'critical') return o.severity === 'critical';
    if (selectedFilter === 'high') return o.severity === 'high';
    if (selectedFilter === 'queue') return o.type === 'QUEUE_CONGESTION';
    if (selectedFilter === 'stockout') return o.type === 'STOCKOUT_RISK';
    if (selectedFilter === 'expiry') return o.type === 'EXPIRY_RISK';
    if (selectedFilter === 'margin') return o.type.includes('MARGIN');
    return true;
  });

  const currency = summary?.currency || '₹';

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <TrendingUp className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-extrabold text-white tracking-tight">Revenue Intelligence & ROI Engine</h1>
                <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                  Closed-Loop Active
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                Converts real-time CV vision, POS transactions, and inventory telemetry into quantified revenue opportunities and measured ROI.
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={loadAllIntelligence}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-800 text-xs font-semibold text-slate-300 hover:text-white hover:bg-slate-800 transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            Refresh Telemetry
          </button>
        </div>
      </div>

      {/* Success Notification Banner */}
      {actionSuccessMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-950/70 border border-emerald-500/40 text-emerald-300 text-xs flex items-center justify-between shadow-lg shadow-emerald-950/30 animate-in fade-in">
          <div className="flex items-center gap-2.5">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
            <span className="font-semibold">{actionSuccessMsg}</span>
          </div>
          <button onClick={() => setActionSuccessMsg(null)} className="text-emerald-400 hover:text-white">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Commercial Demo Controller */}
      <CommercialDemoController onScenarioStep={loadAllIntelligence} />

      {/* Top 4 KPI Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* 1. Today's Opportunities */}
        <div className="p-5 rounded-2xl bg-slate-900/90 border border-slate-800/90 shadow-xl space-y-3">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium font-mono uppercase tracking-wider">Today's Opportunities</span>
            <Zap className="w-4 h-4 text-amber-400" />
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-3xl font-black text-white">{summary?.total_opportunities ?? 0}</span>
            <span className="text-xs text-slate-400">active operational levers</span>
          </div>
          <div className="flex items-center gap-1.5 pt-1">
            <span className="text-[10px] px-2 py-0.5 rounded-md bg-rose-500/20 text-rose-300 font-bold border border-rose-500/30">
              {summary?.critical_count ?? 0} Critical
            </span>
            <span className="text-[10px] px-2 py-0.5 rounded-md bg-amber-500/20 text-amber-300 font-bold border border-amber-500/30">
              {summary?.high_count ?? 0} High
            </span>
            <span className="text-[10px] px-2 py-0.5 rounded-md bg-blue-500/20 text-blue-300 font-bold border border-blue-500/30">
              {summary?.medium_count ?? 0} Medium
            </span>
          </div>
        </div>

        {/* 2. Estimated Total Revenue at Risk */}
        <div className="p-5 rounded-2xl bg-gradient-to-br from-rose-950/30 via-slate-900 to-slate-900 border border-rose-500/30 shadow-xl shadow-rose-950/20 space-y-3">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium font-mono uppercase tracking-wider text-rose-300">Revenue at Risk</span>
            <AlertTriangle className="w-4 h-4 text-rose-400" />
          </div>
          <div className="flex items-baseline gap-1.5">
            <span className="text-3xl font-black text-rose-400">
              {currency}{summary?.estimated_total_revenue_at_risk?.toLocaleString() ?? '0'}
            </span>
          </div>
          <p className="text-[11px] text-slate-400 leading-tight">
            Estimated exposure across queue delays, stockouts & perishables.
          </p>
        </div>

        {/* 3. Measured Value Protected */}
        <div className="p-5 rounded-2xl bg-gradient-to-br from-emerald-950/30 via-slate-900 to-slate-900 border border-emerald-500/30 shadow-xl shadow-emerald-950/20 space-y-3">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium font-mono uppercase tracking-wider text-emerald-300">Value Protected</span>
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="flex items-baseline gap-1.5">
            <span className="text-3xl font-black text-emerald-400">
              {currency}{summary?.measured_value_protected?.toLocaleString() ?? '0'}
            </span>
          </div>
          <div className="flex items-center gap-1.5 text-[11px] text-emerald-400 font-semibold">
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>{summary?.total_actions_completed ?? 0} closed-loop actions resolved</span>
          </div>
        </div>

        {/* 4. Top Opportunity */}
        <div className="p-5 rounded-2xl bg-slate-900/90 border border-slate-800/90 shadow-xl space-y-2.5">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium font-mono uppercase tracking-wider">Top Priority Opportunity</span>
            <Sparkles className="w-4 h-4 text-purple-400" />
          </div>
          <div>
            <h4 className="text-xs font-bold text-white line-clamp-1">
              {summary?.top_opportunity?.title || 'Checkout Queue Optimization'}
            </h4>
            <span className="text-base font-extrabold text-amber-400">
              {summary?.top_opportunity?.predicted_impact || `${currency}1,850 Estimated Risk`}
            </span>
          </div>
          <p className="text-[10px] text-slate-400 line-clamp-2">
            {summary?.top_opportunity?.recommended_action || 'Open backup register to recover walkout risk.'}
          </p>
        </div>
      </div>

      {/* Main Section: Opportunity Stream & Filter Tabs */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-3">
          <div className="flex items-center gap-2">
            <h2 className="text-base font-bold text-white">Active Operational Opportunities</h2>
            <span className="text-xs px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 font-mono">
              {filteredOpps.length} Available
            </span>
          </div>

          <div className="flex items-center gap-1 overflow-x-auto pb-1 text-xs">
            {[
              { id: 'all', label: 'All Levers' },
              { id: 'critical', label: 'Critical' },
              { id: 'high', label: 'High Priority' },
              { id: 'queue', label: 'Queue' },
              { id: 'stockout', label: 'Stockout' },
              { id: 'expiry', label: 'Expiry' },
              { id: 'margin', label: 'Margins' }
            ].map(tab => (
              <button
                key={tab.id}
                onClick={() => setSelectedFilter(tab.id)}
                className={`px-3 py-1.5 rounded-xl font-medium whitespace-nowrap transition ${
                  selectedFilter === tab.id
                    ? 'bg-emerald-500 text-slate-950 font-bold shadow-md'
                    : 'text-slate-400 hover:text-white bg-slate-900 border border-slate-800'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        {/* Opportunity Cards List */}
        <div className="space-y-4">
          {filteredOpps.map(opp => {
            const isCritical = opp.severity === 'critical';
            const fin = opp.financial_impact;

            return (
              <div
                key={opp.id}
                className={`p-5 rounded-2xl border transition-all ${
                  isCritical
                    ? 'bg-gradient-to-r from-rose-950/20 via-slate-900 to-slate-900 border-rose-500/40 shadow-lg shadow-rose-950/20'
                    : 'bg-slate-900/90 border-slate-800 shadow-md hover:border-slate-700'
                }`}
              >
                <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-4">
                  <div className="space-y-3 flex-1">
                    {/* Badges row */}
                    <div className="flex flex-wrap items-center gap-2">
                      <span className={`text-[10px] uppercase font-bold px-2.5 py-0.5 rounded-full ${
                        isCritical
                          ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                          : opp.severity === 'high'
                          ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                          : 'bg-blue-500/20 text-blue-300 border border-blue-500/30'
                      }`}>
                        {opp.severity} Severity
                      </span>

                      <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded-md bg-slate-800 text-slate-300">
                        {opp.type.replace(/_/g, ' ')}
                      </span>

                      <span className="text-xs text-slate-500">|</span>

                      <span className="text-xs text-slate-400 font-mono flex items-center gap-1">
                        <Clock className="w-3.5 h-3.5 text-slate-500" />
                        Confidence: <strong>{Math.round((opp.confidence || 0.9) * 100)}%</strong>
                      </span>
                    </div>

                    {/* Title & Estimated Impact */}
                    <div>
                      <h3 className="text-base font-extrabold text-white">{opp.title}</h3>
                      <div className="flex items-center gap-2 mt-1">
                        <span className="text-xs text-slate-400 font-medium">Financial Impact:</span>
                        <span className="text-sm font-black text-rose-400 bg-rose-500/10 px-2 py-0.5 rounded-md border border-rose-500/20">
                          {opp.predicted_impact}
                        </span>
                      </div>
                    </div>

                    {/* Why it Matters */}
                    {opp.why_it_matters && (
                      <p className="text-xs text-slate-300 italic bg-slate-950/40 p-2.5 rounded-xl border border-slate-800/80">
                        <strong>Why it matters:</strong> {opp.why_it_matters}
                      </p>
                    )}

                    {/* Evidence & Expected Outcome Split Grid */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-1">
                      <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800/80 text-xs">
                        <span className="text-[10px] font-mono uppercase text-slate-400 block mb-1">
                          Database & Telemetry Evidence
                        </span>
                        <p className="text-slate-300 text-[11px] leading-relaxed">{opp.evidence}</p>
                      </div>

                      <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800/80 text-xs">
                        <span className="text-[10px] font-mono uppercase text-emerald-400 block mb-1">
                          Expected Operational Outcome
                        </span>
                        <p className="text-emerald-300 text-[11px] leading-relaxed font-medium">{opp.expected_outcome}</p>
                      </div>
                    </div>

                    {/* Recommended Action */}
                    <div className="p-3 rounded-xl bg-emerald-950/30 border border-emerald-500/30 text-xs flex items-center justify-between">
                      <div>
                        <span className="text-[10px] font-bold uppercase text-emerald-400 block mb-0.5">
                          Recommended Store Action
                        </span>
                        <p className="text-white text-xs font-semibold">{opp.recommended_action}</p>
                      </div>
                    </div>
                  </div>

                  {/* Actions Column */}
                  <div className="flex flex-col sm:flex-row lg:flex-col gap-2 shrink-0 justify-start lg:w-48 pt-1">
                    <button
                      onClick={() => handleDeploy(opp)}
                      disabled={deployingId === opp.id}
                      className="w-full flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-extrabold shadow-lg shadow-emerald-500/20 transition disabled:opacity-50"
                    >
                      <Zap className="w-3.5 h-3.5" />
                      {deployingId === opp.id ? 'Deploying...' : 'Deploy Action'}
                    </button>

                    <button
                      onClick={() => setSelectedOppForModal(opp)}
                      className="w-full flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition"
                    >
                      <Info className="w-3.5 h-3.5 text-blue-400" />
                      View Assumptions
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Closed-Loop Opportunity Timeline & Measured ROI Outcomes */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 pt-4">
        {/* Left 2 Cols: Closed-Loop Lifecycle Timeline */}
        <div className="lg:col-span-2 p-6 rounded-2xl bg-slate-900/90 border border-slate-800 shadow-xl space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-5 h-5 text-emerald-400" />
              <div>
                <h3 className="text-sm font-extrabold text-white">Closed-Loop ROI Timeline</h3>
                <p className="text-[11px] text-slate-400">
                  Telemetry Snapshot $\to$ Manager Action $\to$ Measured Observation $\to$ Value Protected
                </p>
              </div>
            </div>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              Zero Guesswork
            </span>
          </div>

          <div className="space-y-3">
            {valueProtectedData?.recent_outcomes?.map((rec: ValueProtectedRecord, idx: number) => (
              <div
                key={rec.action_id || idx}
                className="p-4 rounded-xl bg-slate-950/70 border border-slate-800/90 space-y-2.5"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h4 className="text-xs font-bold text-white">{rec.title}</h4>
                    <span className="text-[10px] font-mono text-slate-400">
                      Metric: <strong>{rec.metric}</strong> | Baseline: {rec.baseline} $\to$ Post-Action: {rec.post_action}
                    </span>
                  </div>

                  <span className="text-xs font-extrabold text-emerald-400 bg-emerald-500/10 px-2.5 py-1 rounded-lg border border-emerald-500/20 whitespace-nowrap">
                    +{currency}{rec.value_protected?.toLocaleString()} Protected
                  </span>
                </div>

                <div className="flex items-center justify-between text-[11px] text-slate-300 pt-1 border-t border-slate-850">
                  <div className="flex items-center gap-1.5 text-emerald-400 font-semibold">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>{rec.roi_summary}</span>
                  </div>

                  <span className="text-[10px] font-mono text-slate-500">
                    Attribution: Verified Temporal
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right 1 Col: Multi-Store Ranking (for Chain/Org Owners) */}
        <div className="p-6 rounded-2xl bg-slate-900/90 border border-slate-800 shadow-xl space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <Building2 className="w-5 h-5 text-blue-400" />
              <div>
                <h3 className="text-sm font-extrabold text-white">Chain Store Ranking</h3>
                <p className="text-[11px] text-slate-400">Ranked by revenue risk & value protected</p>
              </div>
            </div>
          </div>

          <div className="space-y-3">
            {storeRanking.map((s, idx) => (
              <div
                key={s.store_id || idx}
                className="p-3.5 rounded-xl bg-slate-950/60 border border-slate-800 space-y-2"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="w-5 h-5 rounded-full bg-slate-800 text-slate-300 text-[10px] font-bold flex items-center justify-center font-mono">
                      #{idx + 1}
                    </span>
                    <div>
                      <h5 className="text-xs font-bold text-white">{s.store_name}</h5>
                      <span className="text-[10px] text-slate-400 font-mono">{s.city}</span>
                    </div>
                  </div>

                  <div className="text-right">
                    <span className="text-xs font-extrabold text-rose-400 block">
                      {s.currency}{s.estimated_revenue_at_risk?.toLocaleString()} Risk
                    </span>
                    <span className="text-[10px] text-emerald-400 font-semibold">
                      +{s.currency}{s.measured_value_protected?.toLocaleString()} Protected
                    </span>
                  </div>
                </div>

                <div className="flex items-center justify-between text-[10px] text-slate-400 pt-1 border-t border-slate-900">
                  <span>{s.active_opportunities} Active Opportunities</span>
                  <span>{s.actions_completed} Actions Taken</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Explainability & Assumptions Modal */}
      {selectedOppForModal && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-2xl max-w-2xl w-full p-6 space-y-5 shadow-2xl animate-in zoom-in-95">
            <div className="flex items-start justify-between border-b border-slate-800 pb-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-blue-500/20 text-blue-400 border border-blue-500/30">
                    Transparent Financial Explainability
                  </span>
                  <span className="text-xs text-slate-400">
                    Confidence: <strong>{Math.round((selectedOppForModal.confidence || 0.9) * 100)}%</strong>
                  </span>
                </div>
                <h3 className="text-lg font-bold text-white mt-1">{selectedOppForModal.title}</h3>
              </div>
              <button
                onClick={() => setSelectedOppForModal(null)}
                className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Formula Breakdown */}
            <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-2">
              <span className="text-[10px] font-mono uppercase text-emerald-400 font-bold block">
                Mathematical Formula & Calculation
              </span>
              <p className="text-xs font-mono text-slate-200 bg-slate-900/90 p-3 rounded-lg border border-slate-800">
                {selectedOppForModal.financial_impact?.formula || 'Formula breakdown derived from database telemetry.'}
              </p>
              <div className="flex items-center justify-between text-xs pt-1">
                <span className="text-slate-400">Calculated Result:</span>
                <span className="text-sm font-black text-rose-400">
                  {selectedOppForModal.predicted_impact}
                </span>
              </div>
            </div>

            {/* Assumptions Table */}
            <div className="space-y-2">
              <span className="text-[10px] font-mono uppercase text-slate-400 font-bold block">
                Explicit Parameter Assumptions
              </span>
              <div className="space-y-1.5">
                {selectedOppForModal.financial_impact?.assumptions?.map((asmp, idx) => (
                  <div
                    key={idx}
                    className="p-2.5 rounded-lg bg-slate-950/70 border border-slate-800/80 flex items-center justify-between text-xs"
                  >
                    <div>
                      <strong className="text-white block">{asmp.parameter}</strong>
                      <span className="text-[10px] text-slate-400">{asmp.rationale}</span>
                    </div>
                    <span className="font-mono font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                      {asmp.value}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Data Sources */}
            <div className="flex flex-wrap items-center gap-2 pt-1 text-[11px] text-slate-400">
              <span className="font-semibold text-slate-300">Data Sources:</span>
              {selectedOppForModal.financial_impact?.data_sources?.map((src, idx) => (
                <span key={idx} className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono text-[10px]">
                  {src}
                </span>
              ))}
            </div>

            {/* Disclaimer */}
            <p className="text-[10px] text-slate-500 italic border-t border-slate-800 pt-3">
              {selectedOppForModal.financial_impact?.disclaimer ||
                'This calculation is an operational estimate based on live telemetry and historical transaction assumptions, not guaranteed lost revenue.'}
            </p>

            <div className="flex justify-end pt-2">
              <button
                onClick={() => setSelectedOppForModal(null)}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-bold text-white transition"
              >
                Close Breakdown
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
