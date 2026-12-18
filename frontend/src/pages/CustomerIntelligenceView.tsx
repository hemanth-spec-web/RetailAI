import React, { useEffect, useState } from 'react';
import {
  Users,
  Navigation,
  Clock,
  TrendingUp,
  Shield,
  BarChart3,
  Camera,
  Activity,
  Cpu,
  Play,
  Square,
  RefreshCw,
  Video,
  Plus,
  Radio,
  FileVideo,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Trash2,
  Settings,
  Eye,
  Loader2,
  X
} from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import { api } from '../services/api';
import { CameraSetupWizard } from '../components/CameraSetupWizard';

export const CustomerIntelligenceView: React.FC = () => {
  const [summary, setSummary] = useState<any>(null);
  const [zones, setZones] = useState<any[]>([]);
  const [journeys, setJourneys] = useState<any[]>([]);
  const [cameras, setCameras] = useState<any[]>([]);
  const [stores, setStores] = useState<any[]>([]);
  const [selectedCamera, setSelectedCamera] = useState<any>(null);
  const [cameraTelemetry, setCameraTelemetry] = useState<any>(null);
  const [isStarting, setIsStarting] = useState(false);

  // Modals & Diagnostics
  const [showWizard, setShowWizard] = useState(false);
  const [testingCamera, setTestingCamera] = useState<any>(null);
  const [testResult, setTestResult] = useState<any>(null);
  const [isDiagnosticRunning, setIsDiagnosticRunning] = useState(false);

  useEffect(() => {
    loadData();
    const interval = setInterval(loadTelemetry, 3000);
    return () => clearInterval(interval);
  }, []);

  const loadData = async () => {
    try {
      const [sumRes, zonesRes, journeysRes, camsRes, storesRes] = await Promise.all([
        api.getVisitorSummary(),
        api.getZoneTraffic(),
        api.getCustomerJourneys(),
        api.getCameras(),
        api.getStores()
      ]);
      setSummary(sumRes);
      setZones(zonesRes || []);
      setJourneys(journeysRes || []);
      setCameras(camsRes || []);
      setStores(storesRes || []);
      if (camsRes && camsRes.length > 0 && !selectedCamera) {
        setSelectedCamera(camsRes[0]);
      }
    } catch (e) {
      console.error('Failed to load customer intelligence data', e);
    }
  };

  const loadTelemetry = async () => {
    if (selectedCamera?.id) {
      try {
        const telem = await api.getCameraTelemetry(selectedCamera.id);
        setCameraTelemetry(telem);
      } catch {
        // Fallback
      }
    }
  };

  const handleStartCamera = async (camId: string, sourceType: string) => {
    setIsStarting(true);
    try {
      await api.startCamera(camId, { source_type: sourceType });
      await loadData();
      await loadTelemetry();
    } catch (e) {
      console.error('Error starting camera', e);
    } finally {
      setIsStarting(false);
    }
  };

  const handleStopCamera = async (camId: string) => {
    try {
      await api.stopCamera(camId);
      await loadData();
      await loadTelemetry();
    } catch (e) {
      console.error('Error stopping camera', e);
    }
  };

  const handleDeleteCamera = async (camId: string) => {
    if (!window.confirm('Are you sure you want to remove this camera?')) return;
    try {
      await api.deleteCamera(camId);
      await loadData();
      if (selectedCamera?.id === camId) {
        setSelectedCamera(null);
        setCameraTelemetry(null);
      }
    } catch (e) {
      console.error('Error deleting camera', e);
    }
  };

  const handleRunDiagnostic = async (cam: any) => {
    setTestingCamera(cam);
    setIsDiagnosticRunning(true);
    setTestResult(null);
    try {
      const res = await api.testCameraById(cam.id);
      setTestResult(res);
    } catch (err: any) {
      setTestResult({
        overall_result: 'FAIL',
        camera_connection: 'FAIL',
        frame_stream: 'FAIL',
        yolo_initialization: 'FAIL',
        inference: 'FAIL',
        tracking: 'FAIL',
        failure_category: 'DIAGNOSTIC_REQUEST_FAILED',
        failure_detail: err?.message || 'Error executing camera test'
      });
    } finally {
      setIsDiagnosticRunning(false);
    }
  };

  const isLive = cameraTelemetry?.is_real_cv || selectedCamera?.is_live_worker_active;
  const currentOccupancy = cameraTelemetry?.current_occupancy ?? summary?.current_occupancy ?? 48;
  const totalEntries = cameraTelemetry?.total_entries ?? summary?.today_entries ?? 412;
  const totalExits = cameraTelemetry?.total_exits ?? summary?.today_exits ?? 364;

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-extrabold text-white tracking-tight flex items-center gap-2">
            <Users className="w-5 h-5 text-emerald-400" />
            Customer Traffic & Flow Intelligence
          </h1>
          <p className="text-xs text-slate-400">
            Privacy-first anonymous person detection, ByteTrack tracking, virtual line counts, and occupancy.
          </p>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <div className="flex items-center gap-1.5 bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 px-3 py-1 rounded-full text-xs font-medium">
            <Shield className="w-3.5 h-3.5" />
            <span>100% Anonymous (Zero Biometric Data)</span>
          </div>

          <div
            className={`flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold border ${
              isLive
                ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40 animate-pulse'
                : 'bg-slate-800 text-slate-300 border-slate-700'
            }`}
          >
            <Activity className="w-3.5 h-3.5" />
            <span>{isLive ? 'LIVE CV PIPELINE' : 'SIMULATED DEMO STREAM'}</span>
          </div>

          <button
            onClick={() => setShowWizard(true)}
            className="px-3.5 py-1.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-bold transition flex items-center gap-1.5 shadow-lg shadow-emerald-500/20"
          >
            <Plus className="w-4 h-4" />
            Onboard Camera
          </button>
        </div>
      </div>

      {/* Commercial Camera Fleet Overview */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 shadow-xl space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Camera className="w-4 h-4 text-emerald-400" />
            <h2 className="text-sm font-bold text-white uppercase tracking-wider">Configured Camera Fleet</h2>
            <span className="text-xs px-2 py-0.5 rounded-full bg-slate-800 text-slate-400 font-mono">
              {cameras.length} cameras
            </span>
          </div>
          <p className="text-[11px] text-slate-400">
            Real-time edge streams running YOLOv8n + ByteTrack
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {cameras.map((cam) => {
            const isSelected = selectedCamera?.id === cam.id;
            const camLive = isSelected ? isLive : cam.is_live_worker_active;

            return (
              <div
                key={cam.id}
                onClick={() => setSelectedCamera(cam)}
                className={`p-4 rounded-2xl border transition cursor-pointer flex flex-col justify-between gap-3 ${
                  isSelected
                    ? 'bg-slate-950 border-emerald-500/60 shadow-lg shadow-emerald-500/10'
                    : 'bg-slate-950/60 border-slate-800/80 hover:border-slate-700'
                }`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="text-xs font-bold text-white truncate">{cam.name}</h3>
                    <span
                      className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                        camLive
                          ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                          : 'bg-slate-800 text-slate-400'
                      }`}
                    >
                      {camLive ? 'LIVE' : 'IDLE / SIM'}
                    </span>
                  </div>

                  <p className="text-[11px] text-slate-400 mt-1">
                    Zone: {cam.zone_assigned || 'Main Floor'} • {cam.resolution} @ {cam.fps} FPS
                  </p>

                  <div className="mt-3 grid grid-cols-2 gap-2 text-[11px] bg-slate-900 p-2.5 rounded-xl border border-slate-800">
                    <div>
                      <span className="text-slate-500 block">Stream Mode</span>
                      <span className="text-slate-200 font-medium uppercase text-[10px]">
                        {cam.source_type || 'local_video'}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-500 block">Device</span>
                      <span className="text-emerald-400 font-medium text-[10px]">
                        {cam.device || 'CPU'}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between gap-2 pt-2 border-t border-slate-900">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleRunDiagnostic(cam);
                    }}
                    className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-[11px] font-semibold border border-slate-700 flex items-center gap-1 transition"
                  >
                    <Activity className="w-3 h-3 text-blue-400" />
                    Test Camera
                  </button>

                  <div className="flex items-center gap-1">
                    {camLive ? (
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleStopCamera(cam.id);
                        }}
                        className="px-2.5 py-1 rounded-lg bg-rose-500/20 hover:bg-rose-500/30 text-rose-300 text-[11px] font-semibold border border-rose-500/30 flex items-center gap-1 transition"
                      >
                        <Square className="w-3 h-3" />
                        Stop
                      </button>
                    ) : (
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleStartCamera(cam.id, 'synthetic');
                        }}
                        className="px-2.5 py-1 rounded-lg bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 text-[11px] font-semibold border border-emerald-500/30 flex items-center gap-1 transition"
                      >
                        <Play className="w-3 h-3" />
                        Start
                      </button>
                    )}

                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDeleteCamera(cam.id);
                      }}
                      className="p-1 rounded-lg text-slate-500 hover:text-rose-400 transition"
                      title="Delete Camera"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Selected Camera Live Telemetry Bar */}
      {selectedCamera && (
        <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 flex flex-col md:flex-row md:items-center justify-between gap-4 shadow-xl">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-slate-800 border border-slate-700 flex items-center justify-center text-emerald-400">
              <Camera className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-sm font-bold text-white">{selectedCamera.name}</h3>
                <span
                  className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                    isLive
                      ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                      : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                  }`}
                >
                  {isLive ? 'YOLO + ByteTrack Active' : 'Simulated Telemetry'}
                </span>
              </div>
              <p className="text-[11px] text-slate-400 mt-0.5">
                Zone: {selectedCamera.zone_assigned || 'Entrance'} • Device: {cameraTelemetry?.device || 'CPU'} • Stream: {cameraTelemetry?.fps || 25.0} FPS • Detected: {cameraTelemetry?.total_detected ?? 0}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 flex-wrap">
            <button
              onClick={() => handleStartCamera(selectedCamera.id, 'synthetic')}
              disabled={isStarting}
              className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition flex items-center gap-1.5"
            >
              <Play className="w-3 h-3 text-emerald-400" />
              Synthetic Stream
            </button>

            <button
              onClick={() => handleStartCamera(selectedCamera.id, 'webcam')}
              disabled={isStarting}
              className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition flex items-center gap-1.5"
            >
              <Video className="w-3 h-3 text-blue-400" />
              Webcam (0)
            </button>

            {isLive && (
              <button
                onClick={() => handleStopCamera(selectedCamera.id)}
                className="px-3 py-1.5 rounded-xl bg-rose-500/20 hover:bg-rose-500/30 text-rose-300 text-xs font-semibold border border-rose-500/30 transition flex items-center gap-1.5"
              >
                <Square className="w-3 h-3" />
                Stop Pipeline
              </button>
            )}
          </div>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-lg">
          <span className="text-slate-400 text-xs">Today's Footfall Entries</span>
          <p className="text-2xl font-black text-white mt-1">{totalEntries}</p>
          <span className="text-[11px] text-emerald-400 font-medium">Exits: {totalExits}</span>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-lg">
          <span className="text-slate-400 text-xs">Current In-Store Occupancy</span>
          <p className="text-2xl font-black text-emerald-400 mt-1">{currentOccupancy}</p>
          <span className="text-[11px] text-slate-400 font-medium">Max Capacity: 150</span>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-lg">
          <span className="text-slate-400 text-xs">Average Dwell Time</span>
          <p className="text-2xl font-black text-white mt-1">{summary?.avg_dwell_time_mins || 18.4}m</p>
          <span className="text-[11px] text-blue-400 font-medium">+2.1m vs benchmark</span>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-lg">
          <span className="text-slate-400 text-xs">Peak Traffic Window</span>
          <p className="text-2xl font-black text-amber-400 mt-1">{summary?.peak_hour || '18:00 - 19:30'}</p>
          <span className="text-[11px] text-slate-400 font-medium">142 visits/hour</span>
        </div>
      </div>

      {/* Charts & Path Analytics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 shadow-xl">
          <h2 className="text-sm font-bold text-white mb-4 flex items-center gap-2">
            <BarChart3 className="w-4 h-4 text-emerald-400" />
            Department Footfall & Congestion Score
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={zones} layout="vertical" margin={{ top: 5, right: 20, left: 40, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" stroke="#64748b" fontSize={10} />
                <YAxis dataKey="zone_name" type="category" stroke="#64748b" fontSize={10} width={100} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', fontSize: '12px' }} />
                <Bar dataKey="visitor_count" fill="#10b981" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 shadow-xl">
          <h2 className="text-sm font-bold text-white mb-4 flex items-center gap-2">
            <Navigation className="w-4 h-4 text-blue-400" />
            Top Aggregate Customer Journey Paths
          </h2>

          <div className="space-y-3">
            {journeys.map((j, idx) => (
              <div key={idx} className="p-3 bg-slate-950/60 border border-slate-800 rounded-xl space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold text-slate-200">{j.path_name}</span>
                  <div className="flex items-center gap-2">
                    <span className="text-emerald-400 font-mono font-bold">{j.percentage}%</span>
                    <span className="text-slate-500 font-mono text-[11px]">{j.avg_total_dwell_min}m dwell</span>
                  </div>
                </div>

                <div className="flex items-center gap-1.5 flex-wrap">
                  {j.steps.map((step: string, sIdx: number) => (
                    <React.Fragment key={sIdx}>
                      <span className="px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-[10px] text-slate-300">
                        {step}
                      </span>
                      {sIdx < j.steps.length - 1 && <span className="text-slate-600 text-xs">→</span>}
                    </React.Fragment>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Onboarding Wizard Modal */}
      {showWizard && (
        <CameraSetupWizard
          stores={stores}
          onClose={() => setShowWizard(false)}
          onCameraAdded={loadData}
        />
      )}

      {/* Diagnostics Test Modal */}
      {testingCamera && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl w-full max-w-lg overflow-hidden shadow-2xl p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Activity className="w-5 h-5 text-blue-400" />
                <h3 className="text-sm font-bold text-white">Diagnostic Test: {testingCamera.name}</h3>
              </div>
              <button
                onClick={() => setTestingCamera(null)}
                className="w-7 h-7 rounded-lg bg-slate-800 text-slate-400 hover:text-white flex items-center justify-center"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {isDiagnosticRunning ? (
              <div className="py-8 flex flex-col items-center justify-center gap-3 text-slate-400 text-xs">
                <Loader2 className="w-8 h-8 animate-spin text-emerald-400" />
                <span>Acquiring frames & validating YOLOv8n + ByteTrack pipeline...</span>
              </div>
            ) : testResult ? (
              <div className="space-y-3">
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-950 border border-slate-800">
                    <span className="text-slate-400">CAMERA CONNECTION:</span>
                    <span className={testResult.camera_connection === 'PASS' ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
                      {testResult.camera_connection}
                    </span>
                  </div>
                  <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-950 border border-slate-800">
                    <span className="text-slate-400">FRAME STREAM:</span>
                    <span className={testResult.frame_stream === 'PASS' ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
                      {testResult.frame_stream}
                    </span>
                  </div>
                  <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-950 border border-slate-800">
                    <span className="text-slate-400">YOLOv8 MODEL:</span>
                    <span className={testResult.yolo_initialization === 'PASS' ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
                      {testResult.yolo_initialization}
                    </span>
                  </div>
                  <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-950 border border-slate-800">
                    <span className="text-slate-400">BYTETRACK:</span>
                    <span className={testResult.tracking === 'PASS' ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
                      {testResult.tracking}
                    </span>
                  </div>
                </div>

                {testResult.overall_result === 'PASS' ? (
                  <div className="p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-xl text-emerald-300 text-xs flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                    <span>Camera stream and YOLOv8 pipeline verified successfully ({testResult.latency_ms} ms on {testResult.device}).</span>
                  </div>
                ) : (
                  <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-rose-300 text-xs flex items-center gap-2">
                    <XCircle className="w-4 h-4 text-rose-400 shrink-0" />
                    <span>Test Failed: {testResult.failure_category || 'Error'} ({testResult.failure_detail}).</span>
                  </div>
                )}

                <button
                  onClick={() => setTestingCamera(null)}
                  className="w-full py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold transition"
                >
                  Close Diagnostic
                </button>
              </div>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
};