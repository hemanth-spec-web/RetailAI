import React, { useEffect, useState } from 'react';
import {
  Link2,
  CheckCircle2,
  RefreshCw,
  Cpu,
  Camera,
  DollarSign,
  Database,
  Upload,
  AlertTriangle,
  AlertCircle,
  FileSpreadsheet,
  Activity,
  TrendingUp,
  Clock,
  Sparkles,
  Layers,
  ChevronRight,
  ShieldCheck
} from 'lucide-react';
import { api } from '../services/api';
import { POSImportModal } from '../components/POSImportModal';
import {
  POSStatusResponse,
  POSImportItem,
  POSQualityIssue,
  POSCorrelationResponse
} from '../types';

export const IntegrationsView: React.FC = () => {
  const [activeSubTab, setActiveSubTab] = useState<'pos' | 'correlation' | 'hardware'>('pos');
  const [integrations, setIntegrations] = useState<any[]>([]);
  const [posStatus, setPosStatus] = useState<POSStatusResponse | null>(null);
  const [posImports, setPosImports] = useState<POSImportItem[]>([]);
  const [posIssues, setPosIssues] = useState<POSQualityIssue[]>([]);
  const [correlation, setCorrelation] = useState<POSCorrelationResponse | null>(null);
  const [isImportModalOpen, setIsImportModalOpen] = useState<boolean>(false);
  const [isSyncing, setIsSyncing] = useState<boolean>(false);
  const [isSeeding, setIsSeeding] = useState<boolean>(false);
  const [notification, setNotification] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const loadData = async () => {
    try {
      const [integRes, statusRes, importsRes, issuesRes, corrRes] = await Promise.all([
        api.getIntegrations(),
        api.getPOSStatus(),
        api.getPOSImports(10),
        api.getPOSIssues(20),
        api.getPOSCorrelation(24, 60)
      ]);
      setIntegrations(integRes || []);
      setPosStatus(statusRes);
      setPosImports(importsRes || []);
      setPosIssues(issuesRes || []);
      setCorrelation(corrRes);
    } catch (e) {
      console.error('Failed to fetch integrations data:', e);
    }
  };

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 10000);
    return () => clearInterval(interval);
  }, []);

  const handleManualSync = async () => {
    setIsSyncing(true);
    try {
      await api.syncPOS();
      await loadData();
      setNotification({ type: 'success', message: 'POS connection and transaction sync completed.' });
    } catch (err: any) {
      setNotification({ type: 'error', message: err?.message || 'Sync failed.' });
    } finally {
      setIsSyncing(false);
      setTimeout(() => setNotification(null), 4000);
    }
  };

  const handleSeedDemo = async () => {
    setIsSeeding(true);
    try {
      const res = await api.seedDemoPOS();
      await loadData();
      setNotification({ type: 'success', message: res.message || 'Demo POS transactions seeded successfully.' });
    } catch (err: any) {
      setNotification({ type: 'error', message: err?.message || 'Demo seeding failed.' });
    } finally {
      setIsSeeding(false);
      setTimeout(() => setNotification(null), 4000);
    }
  };

  const isDemoMode = posStatus?.is_demo ?? true;

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto animate-fadeIn">
      {/* Notifications */}
      {notification && (
        <div
          className={`p-4 rounded-2xl flex items-center justify-between border ${
            notification.type === 'success'
              ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
              : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
          }`}
        >
          <div className="flex items-center gap-2 text-xs font-semibold">
            {notification.type === 'success' ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
            {notification.message}
          </div>
          <button onClick={() => setNotification(null)} className="text-xs opacity-70 hover:opacity-100">
            Dismiss
          </button>
        </div>
      )}

      {/* Header Banner with DEMO vs REAL Data Badge */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 bg-slate-900/90 border border-slate-800 p-5 rounded-3xl backdrop-blur-md">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
              <Database className="w-6 h-6 text-indigo-400" />
              POS Integration & Telemetry Hub
            </h1>
            {/* Visual Indicator of Data State */}
            {isDemoMode ? (
              <span className="px-3 py-1 rounded-full bg-amber-500/15 border border-amber-500/40 text-amber-400 text-xs font-extrabold tracking-wider uppercase flex items-center gap-1.5 shadow-sm">
                <Sparkles className="w-3.5 h-3.5" />
                DEMO POS DATA
              </span>
            ) : (
              <span className="px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/40 text-emerald-400 text-xs font-extrabold tracking-wider uppercase flex items-center gap-1.5 shadow-sm">
                <ShieldCheck className="w-3.5 h-3.5" />
                REAL POS DATA
              </span>
            )}
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Vendor-neutral ingestion layer: import retail receipts, validate row quality, and correlate CV queues with real transaction velocity.
          </p>
        </div>

        {/* Action Controls */}
        <div className="flex items-center gap-2.5 flex-wrap">
          <button
            onClick={() => setIsImportModalOpen(true)}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold text-xs flex items-center gap-1.5 shadow-lg shadow-indigo-600/25 transition"
          >
            <Upload className="w-4 h-4" />
            Import POS CSV
          </button>
          <button
            onClick={handleManualSync}
            disabled={isSyncing}
            className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-slate-200 font-semibold text-xs flex items-center gap-1.5 border border-slate-700 transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isSyncing ? 'animate-spin' : ''}`} />
            Sync REST POS
          </button>
          <button
            onClick={handleSeedDemo}
            disabled={isSeeding}
            className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-amber-300 font-semibold text-xs flex items-center gap-1.5 border border-amber-500/30 transition"
          >
            <Sparkles className="w-3.5 h-3.5" />
            Seed Demo Dataset
          </button>
        </div>
      </div>

      {/* POS Data Quality KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3.5">
        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Status</span>
          <div className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
            <strong className="text-sm font-bold text-white capitalize">{posStatus?.connection?.status || 'Active'}</strong>
          </div>
          <span className="text-[10px] text-slate-500 block truncate">{posStatus?.connection?.connection_name || 'POS Bridge'}</span>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Transactions</span>
          <strong className="text-lg font-black text-white">{posStatus?.metrics?.transactions_imported ?? 0}</strong>
          <span className="text-[10px] text-slate-500 block">Total normalized</span>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Sales Volume</span>
          <strong className="text-lg font-black text-indigo-400">${(posStatus?.metrics?.sales_imported ?? 0).toFixed(2)}</strong>
          <span className="text-[10px] text-slate-500 block">Grounded revenue</span>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Unknown SKUs</span>
          <strong className="text-lg font-black text-amber-400">{posStatus?.metrics?.unknown_skus ?? 0}</strong>
          <span className="text-[10px] text-slate-500 block">Auto-mapped</span>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Rejected Rows</span>
          <strong className={`text-lg font-black ${(posStatus?.metrics?.rejected_rows ?? 0) > 0 ? 'text-rose-400' : 'text-slate-300'}`}>
            {posStatus?.metrics?.rejected_rows ?? 0}
          </strong>
          <span className="text-[10px] text-slate-500 block">De-duplicated: {posStatus?.metrics?.duplicate_count ?? 0}</span>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-1">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Data Freshness</span>
          <strong className="text-xs font-bold text-slate-200 block truncate">{posStatus?.metrics?.data_freshness || 'Active'}</strong>
          <span className="text-[10px] text-slate-500 block truncate">
            {posStatus?.metrics?.date_range?.end ? new Date(posStatus.metrics.date_range.end).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : 'Live'}
          </span>
        </div>
      </div>

      {/* Sub-Tab Navigation */}
      <div className="flex border-b border-slate-800 gap-6 text-sm font-bold">
        <button
          onClick={() => setActiveSubTab('pos')}
          className={`pb-3 flex items-center gap-2 border-b-2 transition ${
            activeSubTab === 'pos'
              ? 'border-indigo-500 text-indigo-400'
              : 'border-transparent text-slate-400 hover:text-white'
          }`}
        >
          <FileSpreadsheet className="w-4 h-4" />
          POS Ingestion & Quality History
        </button>
        <button
          onClick={() => setActiveSubTab('correlation')}
          className={`pb-3 flex items-center gap-2 border-b-2 transition ${
            activeSubTab === 'correlation'
              ? 'border-indigo-500 text-indigo-400'
              : 'border-transparent text-slate-400 hover:text-white'
          }`}
        >
          <TrendingUp className="w-4 h-4" />
          CV Queue & POS Correlation
        </button>
        <button
          onClick={() => setActiveSubTab('hardware')}
          className={`pb-3 flex items-center gap-2 border-b-2 transition ${
            activeSubTab === 'hardware'
              ? 'border-indigo-500 text-indigo-400'
              : 'border-transparent text-slate-400 hover:text-white'
          }`}
        >
          <Cpu className="w-4 h-4" />
          Hardware & Edge Connectors ({integrations.length})
        </button>
      </div>

      {/* TAB 1: POS Ingestion & Data Quality History */}
      {activeSubTab === 'pos' && (
        <div className="space-y-6">
          {/* Recent Import Batches */}
          <div className="p-5 rounded-3xl bg-slate-900 border border-slate-800 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-white flex items-center gap-2">
                  <FileSpreadsheet className="w-4 h-4 text-indigo-400" />
                  Recent POS Import Batches
                </h3>
                <p className="text-[11px] text-slate-400">
                  Transactional audit log of all CSV and REST transaction imports with status and row tallies.
                </p>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-950/60 text-slate-400 font-bold uppercase text-[10px] tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="p-3">Filename / Source</th>
                    <th className="p-3">Status</th>
                    <th className="p-3">Valid / Received</th>
                    <th className="p-3">Rejected</th>
                    <th className="p-3">Unknown SKUs</th>
                    <th className="p-3">Sales Amount</th>
                    <th className="p-3">Import Date</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono text-[11px]">
                  {posImports.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="p-4 text-center text-slate-500">
                        No import batches found. Use "Import POS CSV" to upload transactions.
                      </td>
                    </tr>
                  ) : (
                    posImports.map(imp => (
                      <tr key={imp.id} className="hover:bg-slate-800/40 transition">
                        <td className="p-3 font-sans font-semibold text-white flex items-center gap-2">
                          <FileSpreadsheet className="w-3.5 h-3.5 text-indigo-400 shrink-0" />
                          {imp.filename}
                          {imp.dry_run && (
                            <span className="px-1.5 py-0.5 rounded bg-slate-800 text-[9px] text-slate-400 uppercase">
                              Dry Run
                            </span>
                          )}
                          {imp.is_demo && (
                            <span className="px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-400 text-[9px] font-bold uppercase">
                              Demo
                            </span>
                          )}
                        </td>
                        <td className="p-3">
                          <span
                            className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                              imp.status === 'completed'
                                ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30'
                                : imp.status === 'failed'
                                ? 'bg-rose-500/15 text-rose-400 border border-rose-500/30'
                                : 'bg-amber-500/15 text-amber-400 border border-amber-500/30'
                            }`}
                          >
                            {imp.status}
                          </span>
                        </td>
                        <td className="p-3 text-emerald-400">
                          {imp.records_valid} / {imp.records_received}
                        </td>
                        <td className="p-3 text-rose-400">{imp.records_rejected}</td>
                        <td className="p-3 text-amber-400">{imp.unknown_products_count}</td>
                        <td className="p-3 font-semibold text-indigo-300">${imp.total_sales_amount.toFixed(2)}</td>
                        <td className="p-3 text-slate-400 font-sans">
                          {imp.created_at ? new Date(imp.created_at).toLocaleString() : '-'}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Granular Data Quality Issues Inspector */}
          <div className="p-5 rounded-3xl bg-slate-900 border border-slate-800 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-white flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-amber-400" />
                  Granular Data Quality & Validation Inspector
                </h3>
                <p className="text-[11px] text-slate-400">
                  Row-level inspection of schema warnings, auto-mapped SKUs, and de-duplicated receipts.
                </p>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-950/60 text-slate-400 font-bold uppercase text-[10px] tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="p-3">Severity</th>
                    <th className="p-3">Row</th>
                    <th className="p-3">Transaction / SKU</th>
                    <th className="p-3">Issue Type</th>
                    <th className="p-3">Description</th>
                    <th className="p-3">Logged</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 text-[11px]">
                  {posIssues.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="p-4 text-center text-slate-500">
                        No data quality issues reported. All ingested records meet schema standards.
                      </td>
                    </tr>
                  ) : (
                    posIssues.map(iss => (
                      <tr key={iss.id} className="hover:bg-slate-800/40 transition">
                        <td className="p-3">
                          <span
                            className={`px-2 py-0.5 rounded text-[9px] font-bold uppercase ${
                              iss.severity === 'critical'
                                ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                                : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                            }`}
                          >
                            {iss.severity}
                          </span>
                        </td>
                        <td className="p-3 font-mono text-slate-400">{iss.row_number || '-'}</td>
                        <td className="p-3 font-mono text-slate-300">
                          {iss.transaction_id || iss.sku || 'N/A'}
                        </td>
                        <td className="p-3 font-semibold text-slate-200">{iss.issue_type}</td>
                        <td className="p-3 text-slate-400 max-w-md truncate">{iss.description}</td>
                        <td className="p-3 text-slate-500">
                          {iss.created_at ? new Date(iss.created_at).toLocaleTimeString() : '-'}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: CV Queue & POS Correlation */}
      {activeSubTab === 'correlation' && (
        <div className="space-y-6">
          {/* Correlation Overview Banner */}
          <div className="p-5 rounded-3xl bg-slate-900 border border-slate-800 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded-full bg-indigo-500/20 text-indigo-300 border border-indigo-500/40 text-[10px] font-black uppercase">
                    {correlation?.analysis_type || 'OBSERVED CORRELATION'}
                  </span>
                  <span className="px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-300 text-[10px] font-bold uppercase">
                    Pearson r = {correlation?.correlation_coefficient ?? 0.0}
                  </span>
                </div>
                <h3 className="text-base font-bold text-white">{correlation?.summary_insight}</h3>
                <p className="text-xs text-slate-400">{correlation?.correlation_disclaimer}</p>
              </div>

              <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 text-center shrink-0 min-w-[200px]">
                <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider block">Correlation Rating</span>
                <strong className="text-sm font-black text-indigo-400 block mt-1">
                  {correlation?.correlation_rating || 'EVALUATED'}
                </strong>
                <span className="text-[10px] text-slate-500 block mt-0.5">
                  {correlation?.sample_windows_evaluated ?? 0} aligned sample windows
                </span>
              </div>
            </div>

            {/* Timeline Breakdown Table */}
            <div className="pt-2 overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-950/60 text-slate-400 font-bold uppercase text-[10px] tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="p-3">Time Window</th>
                    <th className="p-3">CV Avg Wait Time</th>
                    <th className="p-3">CV Queue Length</th>
                    <th className="p-3">POS Transactions</th>
                    <th className="p-3">Sales Volume</th>
                    <th className="p-3">Avg Basket Value</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono text-[11px]">
                  {!correlation?.timeline_data || correlation.timeline_data.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="p-4 text-center text-slate-500 font-sans">
                        No timeline points available for the selected interval.
                      </td>
                    </tr>
                  ) : (
                    correlation.timeline_data.map((pt, idx) => (
                      <tr key={idx} className="hover:bg-slate-800/40 transition">
                        <td className="p-3 font-sans font-semibold text-white">{pt.label}</td>
                        <td className="p-3">
                          <span
                            className={`font-semibold ${
                              pt.avg_queue_wait_min > 4.0 ? 'text-rose-400' : 'text-emerald-400'
                            }`}
                          >
                            {pt.avg_queue_wait_min.toFixed(1)} mins ({pt.avg_queue_wait_sec}s)
                          </span>
                        </td>
                        <td className="p-3 text-slate-300">{pt.avg_queue_length.toFixed(1)} people</td>
                        <td className="p-3 text-indigo-300 font-bold">{pt.transaction_count} txs</td>
                        <td className="p-3 text-emerald-400">${pt.total_sales.toFixed(2)}</td>
                        <td className="p-3 text-slate-300">${pt.average_basket_value.toFixed(2)}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: Hardware & Connectors */}
      {activeSubTab === 'hardware' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {integrations.map(integ => (
            <div key={integ.id} className="p-5 rounded-3xl bg-slate-900 border border-slate-800 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  {integ.integration_type === 'pos' && <Database className="w-5 h-5 text-indigo-400" />}
                  {integ.integration_type === 'cctv' && <Camera className="w-5 h-5 text-emerald-400" />}
                  {integ.integration_type === 'iot' && <Cpu className="w-5 h-5 text-amber-400" />}
                  {integ.integration_type === 'erp' && <Layers className="w-5 h-5 text-purple-400" />}
                  <strong className="text-white text-sm">{integ.provider_name}</strong>
                </div>
                <span className="px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 text-[10px] font-bold uppercase flex items-center gap-1">
                  <CheckCircle2 className="w-3 h-3" /> Connected
                </span>
              </div>

              <div className="bg-slate-950/70 p-3 rounded-2xl border border-slate-800 font-mono text-[11px] text-slate-300">
                <pre className="whitespace-pre-wrap">{JSON.stringify(integ.config_json, null, 2)}</pre>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Interactive CSV Upload Modal */}
      <POSImportModal
        isOpen={isImportModalOpen}
        onClose={() => setIsImportModalOpen(false)}
        onImportComplete={loadData}
      />
    </div>
  );
};