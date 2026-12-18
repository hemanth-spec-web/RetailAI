import React, { useState } from 'react';
import { X, CheckCircle, Star, Sparkles } from 'lucide-react';
import { ActionItem } from '../types';

interface FeedbackModalProps {
  item: ActionItem | null;
  onClose: () => void;
  onSubmit: (feedbackData: any) => void;
}

export const FeedbackModal: React.FC<FeedbackModalProps> = ({ item, onClose, onSubmit }) => {
  const [didSolve, setDidSolve] = useState<boolean>(true);
  const [rating, setRating] = useState<number>(5);
  const [postMetric, setPostMetric] = useState<string>('2.1');
  const [notes, setNotes] = useState<string>('Deployment instantly cleared queue buildup.');

  if (!item) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const parsedPost = parseFloat(postMetric) || 2.0;
    const pct = Math.round(((4.8 - parsedPost) / 4.8) * 100);
    onSubmit({
      action_item_id: item.id,
      did_solve_problem: didSolve,
      user_rating: rating,
      baseline_metric_name: item.title.includes('Queue') ? 'Average Queue Wait Time' : 'Stock Depletion Latency',
      baseline_value: 4.8,
      post_action_value: parsedPost,
      estimated_roi_impact: `${pct}% latency reduction; $180 protected revenue`,
      feedback_notes: notes
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
      <div className="bg-[#0f172a] border border-slate-700 rounded-2xl w-full max-w-lg overflow-hidden shadow-2xl animate-in fade-in zoom-in duration-150">
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between bg-slate-900/60">
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-emerald-500/20 text-emerald-400 flex items-center justify-center">
              <CheckCircle className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-white">Closed-Loop Resolution Audit</h3>
              <p className="text-[11px] text-slate-400">Measure outcome to improve future AI recommendations</p>
            </div>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-white transition">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div className="p-3 bg-slate-900/80 rounded-xl border border-slate-800 text-xs">
            <span className="text-slate-400 block text-[10px] uppercase font-mono">Resolved Action</span>
            <p className="font-semibold text-slate-200 text-sm mt-0.5">{item.title}</p>
            <p className="text-slate-400 text-xs mt-1">{item.recommended_action}</p>
          </div>

          <div>
            <label className="text-xs font-semibold text-slate-300 block mb-2">
              Did this action solve the underlying operational problem?
            </label>
            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setDidSolve(true)}
                className={`py-2 px-3 rounded-lg text-xs font-medium border flex items-center justify-center gap-2 transition ${
                  didSolve
                    ? 'bg-emerald-500/20 border-emerald-500 text-emerald-300 font-bold'
                    : 'bg-slate-900 border-slate-800 text-slate-400'
                }`}
              >
                <CheckCircle className="w-4 h-4" /> Yes, Problem Solved
              </button>
              <button
                type="button"
                onClick={() => setDidSolve(false)}
                className={`py-2 px-3 rounded-lg text-xs font-medium border flex items-center justify-center gap-2 transition ${
                  !didSolve
                    ? 'bg-rose-500/20 border-rose-500 text-rose-300 font-bold'
                    : 'bg-slate-900 border-slate-800 text-slate-400'
                }`}
              >
                <X className="w-4 h-4" /> No, Issue Persists
              </button>
            </div>
          </div>

          <div>
            <label className="text-xs font-semibold text-slate-300 block mb-1">
              Post-Action Metric (e.g., Measured Wait Time in Minutes)
            </label>
            <input
              type="text"
              value={postMetric}
              onChange={e => setPostMetric(e.target.value)}
              placeholder="e.g. 2.1"
              className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-emerald-500"
            />
            <span className="text-[10px] text-slate-400 mt-1 block">Baseline before action was: 4.8 min</span>
          </div>

          <div>
            <label className="text-xs font-semibold text-slate-300 block mb-1">
              AI Recommendation Quality Rating
            </label>
            <div className="flex gap-2">
              {[1, 2, 3, 4, 5].map(star => (
                <button
                  key={star}
                  type="button"
                  onClick={() => setRating(star)}
                  className={`p-1.5 rounded-lg border transition ${
                    rating >= star
                      ? 'bg-amber-500/20 border-amber-500 text-amber-400'
                      : 'bg-slate-900 border-slate-800 text-slate-600'
                  }`}
                >
                  <Star className="w-4 h-4 fill-current" />
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="text-xs font-semibold text-slate-300 block mb-1">
              Feedback & Observations
            </label>
            <textarea
              rows={2}
              value={notes}
              onChange={e => setNotes(e.target.value)}
              className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-emerald-500"
              placeholder="Add qualitative notes..."
            />
          </div>

          <div className="pt-2 flex justify-end gap-2 border-t border-slate-800">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-lg text-xs text-slate-400 hover:bg-slate-800 transition"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg text-xs bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold shadow-lg shadow-emerald-500/20 flex items-center gap-1.5 transition"
            >
              <Sparkles className="w-3.5 h-3.5" /> Confirm & Update AI Weights
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
