import React, { useState } from 'react';
import { Zap, CheckCircle, Clock, User } from 'lucide-react';
import { ActionItem } from '../types';

interface ActionCenterViewProps {
  items: ActionItem[];
  onOpenFeedbackModal: (item: ActionItem) => void;
  onUpdateStatus: (itemId: string, status: string) => void;
}

export const ActionCenterView: React.FC<ActionCenterViewProps> = ({
  items, onOpenFeedbackModal, onUpdateStatus
}) => {
  const [filter, setFilter] = useState<string>('all');

  const filteredItems = items.filter(it => {
    if (filter === 'all') return true;
    if (filter === 'open') return it.status === 'open' || it.status === 'in_progress';
    if (filter === 'completed') return it.status === 'completed';
    return it.severity === filter;
  });

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <div className="p-2 rounded-xl bg-rose-500/10 text-rose-400">
              <Zap className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-xl font-extrabold text-white tracking-tight">Store Action Center</h1>
              <p className="text-xs text-slate-400">
                What needs your attention right now? Actionable closed-loop interventions.
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-1.5 bg-slate-900 border border-slate-800 p-1 rounded-xl text-xs">
          {['all', 'open', 'critical', 'high', 'completed'].map(tab => (
            <button
              key={tab}
              onClick={() => setFilter(tab)}
              className={`px-3 py-1.5 rounded-lg font-medium capitalize transition ${
                filter === tab
                  ? 'bg-emerald-500 text-slate-950 font-bold shadow-md'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              {tab}
            </button>
          ))}
        </div>
      </div>

      <div className="space-y-4">
        {filteredItems.map(item => {
          const isCompleted = item.status === 'completed';
          return (
            <div
              key={item.id}
              className={`p-5 rounded-2xl border transition-all ${
                isCompleted
                  ? 'bg-slate-900/40 border-slate-800 opacity-80'
                  : item.severity === 'critical'
                  ? 'bg-gradient-to-r from-rose-950/20 via-slate-900 to-slate-900 border-rose-500/30 shadow-lg shadow-rose-950/20'
                  : 'bg-slate-900/90 border-slate-800 shadow-lg'
              }`}
            >
              <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
                <div className="space-y-3 flex-1">
                  <div className="flex items-center gap-2">
                    <span className={`text-[10px] uppercase font-bold px-2 py-0.5 rounded-full ${
                      item.severity === 'critical'
                        ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                        : item.severity === 'high'
                        ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                        : 'bg-blue-500/20 text-blue-400 border border-blue-500/30'
                    }`}>
                      {item.severity} Priority
                    </span>

                    <span className="text-xs text-slate-500">|</span>

                    <span className="text-xs text-slate-400 flex items-center gap-1 font-mono">
                      <Clock className="w-3.5 h-3.5" /> Deadline: {item.deadline}
                    </span>

                    <span className="text-xs text-slate-500">|</span>

                    <span className="text-xs text-slate-400 flex items-center gap-1">
                      <User className="w-3.5 h-3.5" /> Owner: <strong>{item.assigned_to}</strong>
                    </span>
                  </div>

                  <div>
                    <h3 className="text-base font-bold text-white">{item.title}</h3>
                    <p className="text-xs text-slate-300 mt-1 leading-relaxed">{item.description}</p>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2">
                    <div className="p-3 rounded-xl bg-slate-950/70 border border-slate-800 text-xs">
                      <span className="text-[10px] font-mono uppercase text-slate-400 block mb-1">AI Evidence & Trigger</span>
                      <p className="text-slate-300 text-[11px] leading-relaxed">{item.evidence}</p>
                    </div>

                    <div className="p-3 rounded-xl bg-slate-950/70 border border-slate-800 text-xs">
                      <span className="text-[10px] font-mono uppercase text-emerald-400 block mb-1">Predicted Business Impact</span>
                      <p className="text-emerald-300 text-[11px] leading-relaxed font-medium">{item.predicted_impact}</p>
                    </div>
                  </div>

                  <div className="p-3 rounded-xl bg-emerald-950/30 border border-emerald-500/20 text-xs">
                    <span className="text-[10px] font-bold uppercase text-emerald-400 block mb-0.5">Recommended Remedial Action</span>
                    <p className="text-slate-200 text-xs font-semibold">{item.recommended_action}</p>
                  </div>

                  {item.outcome && (
                    <div className="p-3 rounded-xl bg-purple-950/30 border border-purple-500/20 text-xs flex items-center justify-between">
                      <div>
                        <span className="text-[10px] uppercase font-bold text-purple-400 block">Measured Result & ROI</span>
                        <p className="text-slate-200 text-xs">{item.outcome.estimated_roi_impact}</p>
                      </div>
                      <div className="text-right">
                        <span className="text-amber-400 font-bold">★ {item.outcome.user_rating}/5</span>
                        <span className="text-[10px] text-slate-400 block">AI Model Updated</span>
                      </div>
                    </div>
                  )}
                </div>

                <div className="flex md:flex-col items-center gap-2 pt-2 md:pt-0 shrink-0 md:w-44">
                  {!isCompleted ? (
                    <>
                      <button
                        onClick={() => onOpenFeedbackModal(item)}
                        className="w-full px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-xs shadow-lg shadow-emerald-500/20 flex items-center justify-center gap-1.5 transition whitespace-nowrap"
                      >
                        <CheckCircle className="w-4 h-4" /> Resolve & Measure
                      </button>
                      <button
                        onClick={() => onUpdateStatus(item.id, 'in_progress')}
                        className="w-full px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold border border-slate-700 transition whitespace-nowrap"
                      >
                        Deploy Action
                      </button>
                      <button
                        onClick={() => onUpdateStatus(item.id, 'dismissed')}
                        className="w-full px-3 py-1.5 rounded-xl bg-transparent hover:bg-rose-950/30 text-slate-400 hover:text-rose-400 text-xs border border-transparent hover:border-rose-500/30 transition whitespace-nowrap"
                      >
                        Dismiss
                      </button>
                    </>
                  ) : (
                    <div className="flex items-center justify-center gap-2 px-3 py-2 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-bold w-full">
                      <CheckCircle className="w-4 h-4" />
                      <span>Resolved & Verified</span>
                    </div>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};