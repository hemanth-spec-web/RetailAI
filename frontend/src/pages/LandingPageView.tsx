import React from 'react';
import { Sparkles, ArrowRight, ShieldCheck, Zap, Activity, Layers, Play, CheckCircle2, TrendingUp, Cpu, Flame } from 'lucide-react';

interface LandingPageProps {
  onEnterApp: () => void;
}

export const LandingPageView: React.FC<LandingPageProps> = ({ onEnterApp }) => {
  return (
    <div className="min-h-screen bg-[#070a12] text-slate-100 flex flex-col justify-between">
      {/* Hero Section */}
      <div className="max-w-6xl mx-auto px-6 pt-20 pb-16 text-center space-y-8">
        <div className="inline-flex items-center gap-2 bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 px-4 py-1.5 rounded-full text-xs font-semibold shadow-inner">
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" />
          <span>The AI Operating System for Physical Retail</span>
        </div>

        <h1 className="text-4xl sm:text-6xl font-black tracking-tight max-w-4xl mx-auto leading-tight bg-clip-text text-transparent bg-gradient-to-r from-white via-slate-100 to-emerald-400">
          Your AI Store Manager.
        </h1>

        <p className="text-sm sm:text-lg text-slate-300 max-w-2xl mx-auto leading-relaxed">
          Understand your store. Predict problems. Take action. Grow profit. Continuous closed loop from Computer Vision to ROI.
        </p>

        {/* CTA Buttons */}
        <div className="flex flex-col sm:flex-row items-center justify-center gap-3 pt-4">
          <button
            onClick={onEnterApp}
            className="w-full sm:w-auto px-8 py-3.5 rounded-2xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-sm shadow-xl shadow-emerald-500/25 flex items-center justify-center gap-2 transition transform hover:-translate-y-0.5"
          >
            <span>Launch Live Store OS</span>
            <ArrowRight className="w-4 h-4" />
          </button>

          <button
            onClick={onEnterApp}
            className="w-full sm:w-auto px-6 py-3.5 rounded-2xl bg-slate-900/90 hover:bg-slate-800 text-slate-200 border border-slate-800 font-semibold text-sm flex items-center justify-center gap-2 transition"
          >
            <Play className="w-4 h-4 text-emerald-400" />
            <span>Watch Demo Simulation</span>
          </button>
        </div>

        {/* Value Loop */}
        <div className="pt-10 flex items-center justify-center flex-wrap gap-2 text-xs font-mono text-slate-400">
          <span className="px-3 py-1 rounded-lg bg-slate-900 border border-slate-800">OBSERVE</span>
          <span>→</span>
          <span className="px-3 py-1 rounded-lg bg-slate-900 border border-slate-800">UNDERSTAND</span>
          <span>→</span>
          <span className="px-3 py-1 rounded-lg bg-slate-900 border border-slate-800">PREDICT</span>
          <span>→</span>
          <span className="px-3 py-1 rounded-lg bg-slate-900 border border-slate-800">RECOMMEND</span>
          <span>→</span>
          <span className="px-3 py-1 rounded-lg bg-slate-900 border border-slate-800">ACT</span>
          <span>→</span>
          <span className="px-3 py-1 rounded-lg bg-emerald-950/60 border border-emerald-500/30 text-emerald-300 font-bold">MEASURE ROI</span>
        </div>
      </div>

      {/* 3 Value Pillars */}
      <div className="max-w-6xl mx-auto px-6 py-12 grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800 space-y-3">
          <div className="w-10 h-10 rounded-xl bg-emerald-500/10 text-emerald-400 flex items-center justify-center">
            <Zap className="w-5 h-5" />
          </div>
          <h3 className="text-base font-bold text-white">Action Center & Feedback</h3>
          <p className="text-xs text-slate-400 leading-relaxed">
            No endless unread dashboards. Get direct, ranked operational actions with measurable before/after business outcomes.
          </p>
        </div>

        <div className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800 space-y-3">
          <div className="w-10 h-10 rounded-xl bg-blue-500/10 text-blue-400 flex items-center justify-center">
            <Flame className="w-5 h-5" />
          </div>
          <h3 className="text-base font-bold text-white">2D Digital Twin & Heatmaps</h3>
          <p className="text-xs text-slate-400 leading-relaxed">
            Real-time interactive floor plan. Test "What-If" fixture relocations to predict footfall and basket attachment uplift.
          </p>
        </div>

        <div className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800 space-y-3">
          <div className="w-10 h-10 rounded-xl bg-purple-500/10 text-purple-400 flex items-center justify-center">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <h3 className="text-base font-bold text-white">Privacy-First Edge AI</h3>
          <p className="text-xs text-slate-400 leading-relaxed">
            Local NVIDIA Jetson edge inference. Anonymized spatial metadata only. Zero raw video uploads and zero facial recognition.
          </p>
        </div>
      </div>

      {/* Footer */}
      <footer className="border-t border-slate-800/80 py-6 text-center text-xs text-slate-500">
        Retail AI Platform • Enterprise AI Operating System for Physical Retail
      </footer>
    </div>
  );
};