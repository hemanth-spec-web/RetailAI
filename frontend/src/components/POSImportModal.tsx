import React, { useState } from 'react';
import { X, Upload, CheckCircle2, AlertTriangle, AlertCircle, FileText, RefreshCw } from 'lucide-react';
import { api } from '../services/api';
import { POSImportSummaryResponse } from '../types';

interface POSImportModalProps {
  isOpen: boolean;
  onClose: () => void;
  onImportComplete: () => void;
}

export const POSImportModal: React.FC<POSImportModalProps> = ({
  isOpen,
  onClose,
  onImportComplete
}) => {
  const [file, setFile] = useState<File | null>(null);
  const [rawCsv, setRawCsv] = useState<string>('');
  const [inputMode, setInputMode] = useState<'file' | 'paste'>('file');
  const [dryRun, setDryRun] = useState<boolean>(false);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [result, setResult] = useState<POSImportSummaryResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setErrorMsg(null);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (inputMode === 'file' && !file) {
      setErrorMsg('Please select a CSV file to upload.');
      return;
    }
    if (inputMode === 'paste' && !rawCsv.trim()) {
      setErrorMsg('Please paste CSV contents to proceed.');
      return;
    }

    setIsSubmitting(true);
    setErrorMsg(null);
    try {
      const res = await api.importPOSCsv(
        inputMode === 'file' ? file : null,
        inputMode === 'paste' ? rawCsv : undefined,
        dryRun
      );
      setResult(res);
      if (!dryRun && res.status !== 'failed') {
        onImportComplete();
      }
    } catch (err: any) {
      setErrorMsg(err?.message || 'Failed to process POS CSV upload.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleReset = () => {
    setFile(null);
    setRawCsv('');
    setResult(null);
    setErrorMsg(null);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fadeIn">
      <div className="bg-slate-900 border border-slate-800 rounded-3xl w-full max-w-3xl overflow-hidden shadow-2xl flex flex-col max-h-[90vh]">
        {/* Modal Header */}
        <div className="p-6 border-b border-slate-800 flex items-center justify-between bg-slate-950/40">
          <div>
            <h2 className="text-lg font-bold text-white flex items-center gap-2">
              <Upload className="w-5 h-5 text-indigo-400" />
              Import POS Transaction Data
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Upload standard retail CSV receipts. Supports dry-run validation and automatic catalog mapping.
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 overflow-y-auto space-y-6 flex-1 text-xs">
          {errorMsg && (
            <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          {!result ? (
            <form onSubmit={handleSubmit} className="space-y-5">
              {/* Input Mode Switcher */}
              <div className="flex bg-slate-950 p-1 rounded-xl border border-slate-800 w-fit">
                <button
                  type="button"
                  onClick={() => setInputMode('file')}
                  className={`px-3 py-1.5 rounded-lg font-medium transition ${
                    inputMode === 'file'
                      ? 'bg-indigo-600 text-white shadow'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  Upload File (.csv)
                </button>
                <button
                  type="button"
                  onClick={() => setInputMode('paste')}
                  className={`px-3 py-1.5 rounded-lg font-medium transition ${
                    inputMode === 'paste'
                      ? 'bg-indigo-600 text-white shadow'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  Paste CSV Text
                </button>
              </div>

              {inputMode === 'file' ? (
                <div className="border-2 border-dashed border-slate-700 hover:border-indigo-500/50 rounded-2xl p-8 text-center bg-slate-950/50 transition">
                  <input
                    type="file"
                    id="csv-file-input"
                    accept=".csv,.txt"
                    onChange={handleFileChange}
                    className="hidden"
                  />
                  <label
                    htmlFor="csv-file-input"
                    className="cursor-pointer flex flex-col items-center justify-center space-y-2"
                  >
                    <FileText className="w-10 h-10 text-indigo-400/80 mb-1" />
                    <span className="text-sm font-semibold text-slate-200">
                      {file ? file.name : 'Click to select or drag POS CSV file'}
                    </span>
                    <span className="text-[11px] text-slate-500">
                      Required columns: transaction_id, timestamp, sku, quantity, unit_price
                    </span>
                  </label>
                </div>
              ) : (
                <div className="space-y-2">
                  <label className="text-slate-300 font-medium">CSV Raw Text:</label>
                  <textarea
                    value={rawCsv}
                    onChange={e => setRawCsv(e.target.value)}
                    placeholder="transaction_id,timestamp,sku,product_name,quantity,unit_price,category..."
                    rows={6}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 font-mono text-[11px] text-slate-200 focus:outline-none focus:border-indigo-500 resize-none"
                  />
                </div>
              )}

              {/* Dry Run Toggle */}
              <div className="p-4 rounded-xl bg-slate-950/70 border border-slate-800 flex items-center justify-between">
                <div>
                  <span className="text-sm font-semibold text-white block">
                    Dry Run Validation Mode
                  </span>
                  <span className="text-[11px] text-slate-400">
                    Verify row errors, unknown SKUs, and duplicates without saving to database.
                  </span>
                </div>
                <label className="relative inline-flex items-center cursor-pointer">
                  <input
                    type="checkbox"
                    checked={dryRun}
                    onChange={e => setDryRun(e.target.checked)}
                    className="sr-only peer"
                  />
                  <div className="w-11 h-6 bg-slate-800 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-indigo-600"></div>
                </label>
              </div>

              {/* Submit Buttons */}
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={onClose}
                  className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 hover:bg-slate-700 font-medium transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="px-5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-semibold flex items-center gap-2 shadow-lg shadow-indigo-600/20 transition"
                >
                  {isSubmitting ? (
                    <>
                      <RefreshCw className="w-4 h-4 animate-spin" />
                      Validating & Importing...
                    </>
                  ) : dryRun ? (
                    'Run Validation Preview'
                  ) : (
                    'Import & Commit Data'
                  )}
                </button>
              </div>
            </form>
          ) : (
            /* Results View */
            <div className="space-y-5">
              <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  {result.status === 'completed' ? (
                    <CheckCircle2 className="w-6 h-6 text-emerald-400" />
                  ) : result.status === 'failed' ? (
                    <AlertCircle className="w-6 h-6 text-rose-400" />
                  ) : (
                    <AlertTriangle className="w-6 h-6 text-amber-400" />
                  )}
                  <div>
                    <h3 className="text-sm font-bold text-white capitalize">
                      Import Status: {result.status} {result.dry_run ? '(Dry Run Preview)' : ''}
                    </h3>
                    <p className="text-[11px] text-slate-400">
                      {result.dry_run
                        ? 'No changes were committed to database.'
                        : 'Transactions and sales catalog successfully synced.'}
                    </p>
                  </div>
                </div>
                <button
                  onClick={handleReset}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 font-medium text-xs transition"
                >
                  Import Another File
                </button>
              </div>

              {/* Metrics Summary Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="p-3.5 rounded-xl bg-slate-950/60 border border-slate-800/80">
                  <span className="text-[10px] uppercase font-bold text-slate-500 block">Valid Rows</span>
                  <strong className="text-base text-emerald-400">{result.records_valid}</strong>
                  <span className="text-[10px] text-slate-500 block">of {result.records_received} total</span>
                </div>
                <div className="p-3.5 rounded-xl bg-slate-950/60 border border-slate-800/80">
                  <span className="text-[10px] uppercase font-bold text-slate-500 block">Rejected Rows</span>
                  <strong className={`text-base ${result.records_rejected > 0 ? 'text-rose-400' : 'text-slate-300'}`}>
                    {result.records_rejected}
                  </strong>
                  <span className="text-[10px] text-slate-500 block">Format / logic errors</span>
                </div>
                <div className="p-3.5 rounded-xl bg-slate-950/60 border border-slate-800/80">
                  <span className="text-[10px] uppercase font-bold text-slate-500 block">Total Sales</span>
                  <strong className="text-base text-indigo-400">${result.total_sales.toFixed(2)}</strong>
                  <span className="text-[10px] text-slate-500 block">{result.total_units} total units</span>
                </div>
                <div className="p-3.5 rounded-xl bg-slate-950/60 border border-slate-800/80">
                  <span className="text-[10px] uppercase font-bold text-slate-500 block">Duplicates / Unknown</span>
                  <strong className="text-base text-amber-400">
                    {result.duplicates} / {result.unknown_products}
                  </strong>
                  <span className="text-[10px] text-slate-500 block">De-duped & auto-mapped</span>
                </div>
              </div>

              {/* Quality Warnings / Issues List */}
              {result.issues && result.issues.length > 0 && (
                <div className="space-y-2">
                  <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider">
                    Data Quality Issues & Warnings ({result.issues.length})
                  </h4>
                  <div className="max-h-48 overflow-y-auto space-y-1.5 border border-slate-800 rounded-xl p-2 bg-slate-950/50">
                    {result.issues.map((iss, idx) => (
                      <div
                        key={idx}
                        className="p-2 rounded-lg bg-slate-900/60 border border-slate-800 flex items-start gap-2 text-[11px]"
                      >
                        {iss.severity === 'critical' ? (
                          <AlertCircle className="w-3.5 h-3.5 text-rose-400 shrink-0 mt-0.5" />
                        ) : (
                          <AlertTriangle className="w-3.5 h-3.5 text-amber-400 shrink-0 mt-0.5" />
                        )}
                        <div className="flex-1">
                          <span className="font-semibold text-slate-200">
                            {iss.row_number ? `Row ${iss.row_number}: ` : ''}
                            {iss.issue_type}
                          </span>
                          <p className="text-slate-400">{iss.description}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="flex justify-end pt-2">
                <button
                  onClick={onClose}
                  className="px-5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold transition shadow-lg shadow-indigo-600/20"
                >
                  Done
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
