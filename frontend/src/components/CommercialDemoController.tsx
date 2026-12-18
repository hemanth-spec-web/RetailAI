import React, { useState, useEffect } from 'react';
import {
  Play,
  RotateCcw,
  Sparkles,
  Zap,
  TrendingUp,
  Clock,
  ShieldCheck,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Info,
  ChevronRight,
  Activity
} from 'lucide-react';
import { api } from '../services/api';

interface CommercialDemoControllerProps {
  onScenarioStep?: () => void;
}

export const CommercialDemoController: React.FC<CommercialDemoControllerProps> = ({ onScenarioStep }) => {
  const [scenario, setScenario] = useState<any>(null);
  const [isAutoPlaying, setIsAutoPlaying] = useState<boolean>(false);
  const [isProcessing, setIsProcessing] = useState<boolean>(false);

  const loadScenario = async () => {
    try {
      const data = await api.getDemoScenario();
      setScenario(data);
    } catch (err) {
      console.error('Failed to load demo scenario:', err);
    }
  };

  useEffect(() => {
    loadScenario();
  }, []);

  const handleStep = async (stageId: string) => {
    setIsProcessing(true);
    try {
      const updated = await api.stepDemoScenario(stageId);
      setScenario(updated);
      if (onScenarioStep) onScenarioStep();
    } catch (err) {
      console.error('Failed to step demo scenario:', err);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleReset = async () => {
    setIsProcessing(true);
    try {
      const updated = await api.resetDemoScenario();
      setScenario(updated);
      if (onScenarioStep) onScenarioStep();
    } catch (err) {
      console.error('Failed to reset demo scenario:', err);
    } finally {
      setIsProcessing(false);
    }
  };

  const currentStage = scenario?.current_stage || 'normal';
  const stageIndex = scenario?.stage_index || 0;
  const stages = scenario?.all_stages || [];

  const handleNextStep = () => {
    const nextIdx = (stageIndex + 1) % stages.length;
    handleStep(stages[nextIdx].id);
  };

  // Auto-play effect
  useEffect(() => {
    let timer: any;
    if (isAutoPlaying) {
      timer = setInterval(() => {
        setScenario((prev: any) => {
          if (!prev) return prev;
          const currentIdx = prev.stage_index || 0;
          const nextIdx = (currentIdx + 1) % prev.all_stages.length;
          const nextStageId = prev.all_stages[nextIdx].id;
          api.stepDemoScenario(nextStageId).then(updated => {
            setScenario(updated);
            if (onScenarioStep) onScenarioStep();
          });
          return prev;
        });
      }, 4000);
    }
    return () => clearInterval(timer);
  }, [isAutoPlaying, onScenarioStep]);

  const queue = scenario?.queue_metrics || {};

  return (
    <div className="bg-gradient-to-r from-slate-900 via-slate-900 to-indigo-950/40 border border-slate-700/80 rounded-2xl p-5 shadow-2xl space-y-4">
      {/* Top Bar */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3 border-b border-slate-800 pb-3.5">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-purple-500/10 text-purple-400 border border-purple-500/20">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-black text-white tracking-tight">Commercial Demonstration Scenario</h3>
              <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded-full bg-purple-500/20 text-purple-300 border border-purple-500/30">
                ABC Supermarket Flagship
              </span>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                DEMO MODE
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Live Interactive Walkthrough: <strong className="text-slate-200">Queue Congestion $\to$ Opportunity $\to$ Financial Impact $\to$ AI Action $\to$ Measured ROI</strong>
            </p>
          </div>
        </div>

        {/* Action Controls */}
        <div className="flex items-center gap-2">
          <button
            onClick={() => setIsAutoPlaying(!isAutoPlaying)}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold transition ${
              isAutoPlaying
                ? 'bg-purple-500 text-slate-950 shadow-lg shadow-purple-500/20'
                : 'bg-slate-800 text-slate-200 hover:bg-slate-700 border border-slate-700'
            }`}
          >
            <Play className={`w-3.5 h-3.5 ${isAutoPlaying ? 'fill-current' : ''}`} />
            {isAutoPlaying ? 'Auto-Playing Demo...' : 'Auto-Play Walkthrough'}
          </button>

          <button
            onClick={handleNextStep}
            disabled={isProcessing}
            className="flex items-center gap-1.5 px-4 py-1.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-extrabold shadow-lg shadow-emerald-500/20 transition disabled:opacity-50"
          >
            Next Step <ArrowRight className="w-3.5 h-3.5" />
          </button>

          <button
            onClick={handleReset}
            disabled={isProcessing}
            title="Reset to Normal Baseline"
            className="p-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white border border-slate-700 transition"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Stepper Timeline Navigation */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2">
        {stages.map((st: any, idx: number) => {
          const isActive = st.id === currentStage;
          const isPassed = idx < stageIndex;

          return (
            <button
              key={st.id}
              onClick={() => handleStep(st.id)}
              disabled={isProcessing}
              className={`p-2.5 rounded-xl border text-left transition-all relative ${
                isActive
                  ? 'bg-emerald-500/10 border-emerald-500/50 shadow-lg shadow-emerald-950/30'
                  : isPassed
                  ? 'bg-slate-950/60 border-slate-800 text-slate-400 hover:border-slate-700'
                  : 'bg-slate-950/30 border-slate-850 text-slate-500 hover:border-slate-700'
              }`}
            >
              <div className="flex items-center justify-between mb-1">
                <span className={`text-[10px] font-mono font-bold ${
                  isActive ? 'text-emerald-400' : isPassed ? 'text-slate-300' : 'text-slate-500'
                }`}>
                  STEP {idx + 1}
                </span>
                {isPassed && <CheckCircle2 className="w-3 h-3 text-emerald-400" />}
                {isActive && <Activity className="w-3 h-3 text-emerald-400 animate-pulse" />}
              </div>
              <h4 className={`text-xs font-bold leading-snug line-clamp-1 ${
                isActive ? 'text-white' : 'text-slate-300'
              }`}>
                {st.name.replace(/^\d+\.\s*/, '')}
              </h4>
            </button>
          );
        })}
      </div>

      {/* Live Stage Explanation & Real-Time Metrics Strip */}
      <div className="p-3.5 rounded-xl bg-slate-950/80 border border-slate-800 flex flex-col md:flex-row md:items-center justify-between gap-3 text-xs">
        <div className="space-y-0.5 flex-1">
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-bold">
              Current Stage Context
            </span>
            <span className="text-white font-bold">{scenario?.stage_meta?.name}</span>
          </div>
          <p className="text-slate-300 text-[11px] leading-relaxed">
            {scenario?.stage_meta?.description}
          </p>
        </div>

        {/* Live Telemetry Pulse */}
        <div className="flex items-center gap-3 shrink-0 bg-slate-900/90 p-2.5 rounded-xl border border-slate-800">
          <div>
            <span className="text-[10px] font-mono text-slate-400 block">Queue Length</span>
            <span className={`text-sm font-black ${
              queue.queue_length >= 6 ? 'text-rose-400' : queue.queue_length >= 4 ? 'text-amber-400' : 'text-emerald-400'
            }`}>
              {queue.queue_length ?? 0} customers
            </span>
          </div>

          <div className="h-6 w-px bg-slate-800" />

          <div>
            <span className="text-[10px] font-mono text-slate-400 block">Est. Wait</span>
            <span className={`text-sm font-black ${
              queue.avg_wait_sec >= 240 ? 'text-rose-400' : 'text-slate-200'
            }`}>
              {queue.estimated_wait_min ?? 1.5} min
            </span>
          </div>

          <div className="h-6 w-px bg-slate-800" />

          <div>
            <span className="text-[10px] font-mono text-slate-400 block">SLA Status</span>
            <span className={`text-[11px] font-bold ${
              queue.sla_breached ? 'text-rose-400' : 'text-emerald-400'
            }`}>
              {queue.sla_breached ? 'BREACHED (>3.0m)' : 'HEALTHY'}
            </span>
          </div>

          <div className="h-6 w-px bg-slate-800" />

          <div>
            <span className="text-[10px] font-mono text-slate-400 block">Est. Revenue Risk</span>
            <span className="text-sm font-black text-rose-400">
              ₹{scenario?.financial_impact?.amount?.toLocaleString() ?? '0'}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};
