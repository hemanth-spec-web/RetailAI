import React, { useEffect, useState } from 'react';
import { Clock, AlertTriangle, UserCheck, ArrowRight, CheckCircle2, Zap } from 'lucide-react';
import { api } from '../services/api';
import { QueueStatus } from '../types';

export const QueueIntelligenceView: React.FC = () => {
  const [queues, setQueues] = useState<QueueStatus[]>([]);

  useEffect(() => {
    api.getQueueStatus().then(setQueues);
  }, []);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-extrabold text-white tracking-tight flex items-center gap-2">
            <Clock className="w-5 h-5 text-amber-400" />
            Checkout Queue Intelligence
          </h1>
          <p className="text-xs text-slate-400">
            Real-time counter wait latency, bottleneck detection, and predictive cashier dispatch.
          </p>
        </div>

        <div className="flex items-center gap-2 bg-amber-500/10 border border-amber-500/30 text-amber-300 px-3 py-1 rounded-full text-xs font-semibold">
          <span className="w-2 h-2 rounded-full bg-amber-400 animate-ping" />
          <span>Counter 2 Congestion Detected</span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {queues.map(q => {
          const isCongested = q.status === 'congested';
          const isClosed = q.status === 'closed';
          return (
            <div
              key={q.counter_number}
              className={`p-5 rounded-2xl border transition-all ${
                isCongested
                  ? 'bg-gradient-to-b from-rose-950/30 to-slate-900 border-rose-500/40 shadow-lg shadow-rose-950/20'
                  : isClosed
                  ? 'bg-slate-900/40 border-slate-800'
                  : 'bg-slate-900 border-slate-800'
              }`}
            >
              <div className="flex items-center justify-between mb-3">
                <span className="font-bold text-white text-sm">Counter {q.counter_number}</span>
                <span className={`text-[10px] uppercase font-bold px-2 py-0.5 rounded-full ${
                  isCongested
                    ? 'bg-rose-500/20 text-rose-400'
                    : isClosed
                    ? 'bg-slate-800 text-slate-400'
                    : 'bg-emerald-500/20 text-emerald-400'
                }`}>
                  {q.status}
                </span>
              </div>

              <div className="space-y-2">
                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span>Cashier:</span>
                  <strong className="text-slate-200">{q.cashier_name}</strong>
                </div>

                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span>Queue Length:</span>
                  <strong className={`text-base ${isCongested ? 'text-rose-400 font-extrabold' : 'text-white'}`}>
                    {q.current_queue_len} customers
                  </strong>
                </div>

                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span>Est. Wait Time:</span>
                  <strong className="text-white font-mono">
                    {Math.floor(q.avg_wait_time_sec / 60)}m {q.avg_wait_time_sec % 60}s
                  </strong>
                </div>

                {q.predicted_surge_in_mins && (
                  <div className="p-2 rounded-lg bg-amber-500/10 border border-amber-500/20 text-[11px] text-amber-300">
                    Surge expected in {q.predicted_surge_in_mins} mins (+3 shoppers)
                  </div>
                )}

                <div className="pt-2 border-t border-slate-800 text-[11px] text-slate-300">
                  <span className="text-slate-500 block text-[10px] uppercase">AI Action:</span>
                  {q.recommendation}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <div className="p-5 rounded-2xl bg-gradient-to-r from-slate-900 to-slate-950 border border-slate-800 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Zap className="w-4 h-4 text-emerald-400" />
            AI Dynamic Counter Dispatch Advisor
          </h3>
          <p className="text-xs text-slate-400">
            Automated workforce load balancing based on entrance camera turnstile velocity.
          </p>
        </div>

        <button className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs shadow-lg shadow-emerald-500/20 flex items-center gap-1.5 transition whitespace-nowrap">
          <UserCheck className="w-4 h-4" /> Open Counter 3 & Deploy Staff
        </button>
      </div>
    </div>
  );
};