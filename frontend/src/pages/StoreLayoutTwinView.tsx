import React, { useEffect, useState } from 'react';
import { Flame, Sparkles, RefreshCw } from 'lucide-react';
import { StoreTwinCanvas } from '../components/StoreTwinCanvas';
import { api } from '../services/api';
import { StoreZone } from '../types';

export const StoreLayoutTwinView: React.FC = () => {
  const [zones, setZones] = useState<StoreZone[]>([]);
  const [showHeatmap, setShowHeatmap] = useState<boolean>(true);
  const [showTracks, setShowTracks] = useState<boolean>(true);
  const [showCameras, setShowCameras] = useState<boolean>(true);
  const [showSensors, setShowSensors] = useState<boolean>(true);

  const [simSource, setSimSource] = useState<string>('Aisle 3 - Snacks');
  const [simTarget, setSimTarget] = useState<string>('Entrance Promenade');
  const [simCategory, setSimCategory] = useState<string>('Snacks & Confectionery');
  const [simResult, setSimResult] = useState<any>(null);
  const [isSimulating, setIsSimulating] = useState<boolean>(false);

  useEffect(() => {
    api.getStoreLayout().then(data => {
      if (data && data.zones) {
        setZones(data.zones);
      }
    });
  }, []);

  const handleRunSimulation = async () => {
    setIsSimulating(true);
    const res = await api.simulateWhatIf({
      source_zone: simSource,
      target_zone: simTarget,
      item_category: simCategory
    });
    setSimResult(res);
    setIsSimulating(false);
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-extrabold text-white tracking-tight flex items-center gap-2">
            <Flame className="w-5 h-5 text-emerald-400" />
            2D Digital Store Twin & What-If Simulation
          </h1>
          <p className="text-xs text-slate-400">
            Interactive floor plan telemetry, camera zones, and spatial layout optimization.
          </p>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <button
            onClick={() => setShowHeatmap(!showHeatmap)}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
              showHeatmap
                ? 'bg-rose-500/20 border-rose-500 text-rose-300'
                : 'bg-slate-900 border-slate-800 text-slate-400'
            }`}
          >
            Heatmap Overlay
          </button>
          <button
            onClick={() => setShowTracks(!showTracks)}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
              showTracks
                ? 'bg-emerald-500/20 border-emerald-500 text-emerald-300'
                : 'bg-slate-900 border-slate-800 text-slate-400'
            }`}
          >
            Shopper Tracks
          </button>
          <button
            onClick={() => setShowCameras(!showCameras)}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
              showCameras
                ? 'bg-blue-500/20 border-blue-500 text-blue-300'
                : 'bg-slate-900 border-slate-800 text-slate-400'
            }`}
          >
            Camera Cones
          </button>
          <button
            onClick={() => setShowSensors(!showSensors)}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
              showSensors
                ? 'bg-amber-500/20 border-amber-500 text-amber-300'
                : 'bg-slate-900 border-slate-800 text-slate-400'
            }`}
          >
            IoT Gauges
          </button>
        </div>
      </div>

      <StoreTwinCanvas
        zones={zones}
        showHeatmap={showHeatmap}
        showTracks={showTracks}
        showCameras={showCameras}
        showSensors={showSensors}
      />

      <div className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 shadow-xl space-y-4">
        <div className="flex items-center gap-2">
          <div className="p-1.5 rounded-lg bg-purple-500/10 text-purple-400">
            <Sparkles className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-white">What-If Spatial Layout Simulator</h2>
            <p className="text-[11px] text-slate-400">
              Estimate revenue & traffic impact before rearranging physical store fixtures.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="text-xs text-slate-300 font-semibold block mb-1">Product Category</label>
            <select
              value={simCategory}
              onChange={e => setSimCategory(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-emerald-500"
            >
              <option value="Snacks & Confectionery">Snacks & Confectionery</option>
              <option value="Bakery & Fresh Bread">Bakery & Fresh Bread</option>
              <option value="Dairy & Refrigerated">Dairy & Refrigerated</option>
              <option value="Beverages">Beverages</option>
            </select>
          </div>

          <div>
            <label className="text-xs text-slate-300 font-semibold block mb-1">Current Placement</label>
            <input
              type="text"
              value={simSource}
              onChange={e => setSimSource(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white"
            />
          </div>

          <div>
            <label className="text-xs text-slate-300 font-semibold block mb-1">Target Placement Location</label>
            <input
              type="text"
              value={simTarget}
              onChange={e => setSimTarget(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white"
            />
          </div>
        </div>

        <div className="flex justify-end">
          <button
            onClick={handleRunSimulation}
            disabled={isSimulating}
            className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-white font-bold text-xs shadow-lg shadow-purple-600/20 flex items-center gap-1.5 transition"
          >
            {isSimulating ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
            <span>Run Predictive What-If Model</span>
          </button>
        </div>

        {simResult && (
          <div className="p-4 rounded-xl bg-purple-950/20 border border-purple-500/30 text-xs space-y-2 animate-in fade-in">
            <div className="grid grid-cols-3 gap-4 border-b border-purple-800/30 pb-3">
              <div>
                <span className="text-[10px] text-purple-400 block uppercase">Projected Traffic Uplift</span>
                <strong className="text-base text-white font-bold">+{simResult.estimated_traffic_change_pct}%</strong>
              </div>
              <div>
                <span className="text-[10px] text-emerald-400 block uppercase">Estimated Weekly Impact</span>
                <strong className="text-base text-emerald-400 font-bold">+${simResult.estimated_sales_impact_usd}/week</strong>
              </div>
              <div>
                <span className="text-[10px] text-blue-400 block uppercase">Model Confidence</span>
                <strong className="text-base text-white font-bold">{(simResult.confidence_level * 100).toFixed(0)}%</strong>
              </div>
            </div>
            <p className="text-slate-300 text-xs leading-relaxed">{simResult.analysis_explanation}</p>
          </div>
        )}
      </div>
    </div>
  );
};