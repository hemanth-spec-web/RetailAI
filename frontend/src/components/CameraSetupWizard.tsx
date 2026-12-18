import React, { useState } from 'react';
import {
  Camera,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Shield,
  Video,
  Radio,
  FileVideo,
  Cpu,
  ArrowRight,
  ArrowLeft,
  Check,
  Loader2,
  Play,
  X
} from 'lucide-react';
import { api } from '../services/api';

interface CameraSetupWizardProps {
  stores: any[];
  onClose: () => void;
  onCameraAdded: () => void;
}

export const CameraSetupWizard: React.FC<CameraSetupWizardProps> = ({
  stores,
  onClose,
  onCameraAdded
}) => {
  const [currentStep, setCurrentStep] = useState(1);

  // Form State
  const [selectedStoreId, setSelectedStoreId] = useState(stores[0]?.id || '');
  const [cameraName, setCameraName] = useState('Entrance North Camera');
  const [sourceType, setSourceType] = useState('webcam'); // webcam | local_video | rtsp | synthetic
  const [videoPath, setVideoPath] = useState('tests/fixtures/retail_test_feed.mp4');
  const [rtspUrl, setRtspUrl] = useState('rtsp://admin:retailpass2026@192.168.1.101/live');
  const [deviceIndex, setDeviceIndex] = useState(0);
  const [zoneAssigned, setZoneAssigned] = useState('Entrance Zone');
  const [resolution, setResolution] = useState('1080p');
  const [fps, setFps] = useState(30);
  const [lineConfig, setLineConfig] = useState('horizontal_center');
  const [queueZoneName, setQueueZoneName] = useState('Counter 1 Queue');
  const [queueSlaSeconds, setQueueSlaSeconds] = useState(180);

  // Test State
  const [isTesting, setIsTesting] = useState(false);
  const [testResult, setTestResult] = useState<any>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  const runDiagnosticTest = async () => {
    setIsTesting(true);
    setTestResult(null);
    try {
      const payload: any = {
        source_type: sourceType,
        model_name: 'yolov8n.pt'
      };
      if (sourceType === 'local_video') payload.video_path = videoPath;
      if (sourceType === 'rtsp') payload.rtsp_url = rtspUrl;
      if (sourceType === 'webcam') payload.camera_device_index = Number(deviceIndex);

      const res = await api.testCamera(payload);
      setTestResult(res);
    } catch (e: any) {
      setTestResult({
        overall_result: 'FAIL',
        camera_connection: 'FAIL',
        frame_stream: 'FAIL',
        yolo_initialization: 'FAIL',
        inference: 'FAIL',
        tracking: 'FAIL',
        failure_category: 'NETWORK_OR_SERVER_ERROR',
        failure_detail: e?.message || 'Backend test request failed.'
      });
    } finally {
      setIsTesting(false);
    }
  };

  const handleSaveCamera = async () => {
    setIsSaving(true);
    setSaveError(null);
    try {
      const payload: any = {
        name: cameraName,
        store_id: selectedStoreId,
        source_type: sourceType,
        zone_assigned: zoneAssigned,
        resolution: resolution,
        fps: Number(fps),
        is_demo: sourceType === 'synthetic'
      };
      if (sourceType === 'local_video') payload.video_path = videoPath;
      if (sourceType === 'rtsp') payload.rtsp_stream = rtspUrl;
      if (sourceType === 'webcam') payload.camera_device_index = Number(deviceIndex);

      await api.createCamera(payload);
      onCameraAdded();
      onClose();
    } catch (err: any) {
      setSaveError(err?.message || 'Failed to onboard camera record.');
    } finally {
      setIsSaving(false);
    }
  };

  const steps = [
    { num: 1, title: 'Store' },
    { num: 2, title: 'Source' },
    { num: 3, title: 'Test' },
    { num: 4, title: 'Preview' },
    { num: 5, title: 'Tripwire' },
    { num: 6, title: 'Queue' },
    { num: 7, title: 'Deploy' }
  ];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="bg-slate-900 border border-slate-800 rounded-3xl w-full max-w-2xl overflow-hidden shadow-2xl flex flex-col max-h-[90vh]">
        {/* Modal Header */}
        <div className="px-6 py-5 border-b border-slate-800 flex items-center justify-between bg-slate-950/60">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
              <Camera className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white">Commercial Camera Onboarding Wizard</h2>
              <p className="text-xs text-slate-400">Step-by-step physical camera and edge vision stream setup</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="w-8 h-8 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white flex items-center justify-center transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Step Progress Bar */}
        <div className="px-6 py-3 bg-slate-950/40 border-b border-slate-800/80 flex items-center justify-between overflow-x-auto gap-2">
          {steps.map((s) => (
            <div key={s.num} className="flex items-center gap-1.5 shrink-0">
              <div
                className={`w-6 h-6 rounded-full flex items-center justify-center text-[11px] font-bold ${
                  currentStep === s.num
                    ? 'bg-emerald-500 text-slate-950 shadow-md shadow-emerald-500/30'
                    : currentStep > s.num
                    ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                    : 'bg-slate-800 text-slate-400'
                }`}
              >
                {currentStep > s.num ? <Check className="w-3.5 h-3.5" /> : s.num}
              </div>
              <span className={`text-xs font-medium ${currentStep === s.num ? 'text-white' : 'text-slate-500'}`}>
                {s.title}
              </span>
              {s.num < 7 && <span className="text-slate-700 mx-1">→</span>}
            </div>
          ))}
        </div>

        {/* Modal Body */}
        <div className="p-6 overflow-y-auto space-y-5 flex-1">
          {/* STEP 1: Select Store & Name */}
          {currentStep === 1 && (
            <div className="space-y-4 animate-in fade-in">
              <div>
                <label className="block text-xs font-bold text-slate-300 uppercase tracking-wider mb-2">
                  Target Store Location
                </label>
                <select
                  value={selectedStoreId}
                  onChange={(e) => setSelectedStoreId(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:border-emerald-500 transition"
                >
                  {stores.map((st) => (
                    <option key={st.id} value={st.id}>
                      {st.name} ({st.store_type || 'Retail Store'})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-300 uppercase tracking-wider mb-2">
                  Camera Friendly Name
                </label>
                <input
                  type="text"
                  value={cameraName}
                  onChange={(e) => setCameraName(e.target.value)}
                  placeholder="e.g. Main Entrance Camera 01"
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:border-emerald-500 transition"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-300 uppercase tracking-wider mb-2">
                  Store Zone Assignment
                </label>
                <select
                  value={zoneAssigned}
                  onChange={(e) => setZoneAssigned(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:border-emerald-500 transition"
                >
                  <option value="Entrance Zone">Entrance Zone</option>
                  <option value="Aisle 1 - Dairy & Fresh">Aisle 1 - Dairy & Fresh</option>
                  <option value="Aisle 2 - Produce & Snacks">Aisle 2 - Produce & Snacks</option>
                  <option value="Checkout Area">Checkout Area</option>
                </select>
              </div>
            </div>
          )}

          {/* STEP 2: Select Camera Source */}
          {currentStep === 2 && (
            <div className="space-y-4 animate-in fade-in">
              <label className="block text-xs font-bold text-slate-300 uppercase tracking-wider mb-2">
                Select Video Stream Source
              </label>

              <div className="grid grid-cols-2 gap-3">
                <button
                  type="button"
                  onClick={() => setSourceType('webcam')}
                  className={`p-3.5 rounded-2xl border text-left flex flex-col gap-2 transition ${
                    sourceType === 'webcam'
                      ? 'bg-emerald-500/10 border-emerald-500 text-white'
                      : 'bg-slate-950 border-slate-800 text-slate-300 hover:border-slate-700'
                  }`}
                >
                  <Video className="w-5 h-5 text-emerald-400" />
                  <div>
                    <p className="text-xs font-bold">Physical Webcam</p>
                    <p className="text-[11px] text-slate-400">Integrated laptop or USB camera</p>
                  </div>
                </button>

                <button
                  type="button"
                  onClick={() => setSourceType('local_video')}
                  className={`p-3.5 rounded-2xl border text-left flex flex-col gap-2 transition ${
                    sourceType === 'local_video'
                      ? 'bg-blue-500/10 border-blue-500 text-white'
                      : 'bg-slate-950 border-slate-800 text-slate-300 hover:border-slate-700'
                  }`}
                >
                  <FileVideo className="w-5 h-5 text-blue-400" />
                  <div>
                    <p className="text-xs font-bold">Local Video File</p>
                    <p className="text-[11px] text-slate-400">Recorded MP4 / AVI test footage</p>
                  </div>
                </button>

                <button
                  type="button"
                  onClick={() => setSourceType('rtsp')}
                  className={`p-3.5 rounded-2xl border text-left flex flex-col gap-2 transition ${
                    sourceType === 'rtsp'
                      ? 'bg-purple-500/10 border-purple-500 text-white'
                      : 'bg-slate-950 border-slate-800 text-slate-300 hover:border-slate-700'
                  }`}
                >
                  <Radio className="w-5 h-5 text-purple-400" />
                  <div>
                    <p className="text-xs font-bold">RTSP IP Stream</p>
                    <p className="text-[11px] text-slate-400">CCTV Security Network Camera</p>
                  </div>
                </button>

                <button
                  type="button"
                  onClick={() => setSourceType('synthetic')}
                  className={`p-3.5 rounded-2xl border text-left flex flex-col gap-2 transition ${
                    sourceType === 'synthetic'
                      ? 'bg-amber-500/10 border-amber-500 text-white'
                      : 'bg-slate-950 border-slate-800 text-slate-300 hover:border-slate-700'
                  }`}
                >
                  <Cpu className="w-5 h-5 text-amber-400" />
                  <div>
                    <p className="text-xs font-bold">Synthetic Generator</p>
                    <p className="text-[11px] text-slate-400">Headless simulated frame stream</p>
                  </div>
                </button>
              </div>

              {/* Source-specific input field */}
              {sourceType === 'webcam' && (
                <div>
                  <label className="block text-xs font-medium text-slate-400 mb-1">Device Index (0 for default)</label>
                  <input
                    type="number"
                    value={deviceIndex}
                    onChange={(e) => setDeviceIndex(Number(e.target.value))}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-sm text-white"
                  />
                </div>
              )}

              {sourceType === 'local_video' && (
                <div>
                  <label className="block text-xs font-medium text-slate-400 mb-1">Local Video File Path</label>
                  <input
                    type="text"
                    value={videoPath}
                    onChange={(e) => setVideoPath(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-sm text-white"
                  />
                </div>
              )}

              {sourceType === 'rtsp' && (
                <div>
                  <label className="block text-xs font-medium text-slate-400 mb-1">RTSP Stream URI (Passwords masked in logs)</label>
                  <input
                    type="text"
                    value={rtspUrl}
                    onChange={(e) => setRtspUrl(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-sm text-white font-mono text-xs"
                  />
                </div>
              )}
            </div>
          )}

          {/* STEP 3: Connect & Test Camera */}
          {currentStep === 3 && (
            <div className="space-y-4 animate-in fade-in">
              <div>
                <h3 className="text-sm font-bold text-white mb-1">Live Pipeline Diagnostic Verification</h3>
                <p className="text-xs text-slate-400">
                  Runs real-time hardware test verifying video frame acquisition, YOLOv8n initialization, inference, and ByteTrack.
                </p>
              </div>

              <div className="p-4 bg-slate-950 rounded-2xl border border-slate-800 space-y-3">
                <button
                  type="button"
                  onClick={runDiagnosticTest}
                  disabled={isTesting}
                  className="w-full py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs flex items-center justify-center gap-2 transition disabled:opacity-50"
                >
                  {isTesting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4 fill-current" />}
                  <span>{isTesting ? 'Testing Camera Pipeline...' : 'TEST CAMERA CONNECTION'}</span>
                </button>

                {testResult && (
                  <div className="mt-4 pt-3 border-t border-slate-800 space-y-2">
                    <div className="grid grid-cols-2 gap-2 text-xs">
                      <div className="flex items-center justify-between p-2 rounded-lg bg-slate-900 border border-slate-800">
                        <span className="text-slate-400">CAMERA CONNECTION:</span>
                        <span className={testResult.camera_connection === 'PASS' ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
                          {testResult.camera_connection}
                        </span>
                      </div>
                      <div className="flex items-center justify-between p-2 rounded-lg bg-slate-900 border border-slate-800">
                        <span className="text-slate-400">FRAME STREAM:</span>
                        <span className={testResult.frame_stream === 'PASS' ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
                          {testResult.frame_stream}
                        </span>
                      </div>
                      <div className="flex items-center justify-between p-2 rounded-lg bg-slate-900 border border-slate-800">
                        <span className="text-slate-400">YOLOv8 MODEL:</span>
                        <span className={testResult.yolo_initialization === 'PASS' ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
                          {testResult.yolo_initialization}
                        </span>
                      </div>
                      <div className="flex items-center justify-between p-2 rounded-lg bg-slate-900 border border-slate-800">
                        <span className="text-slate-400">BYTETRACK:</span>
                        <span className={testResult.tracking === 'PASS' ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
                          {testResult.tracking}
                        </span>
                      </div>
                    </div>

                    {testResult.overall_result === 'PASS' ? (
                      <div className="p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-xl text-emerald-300 text-xs flex items-center gap-2">
                        <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                        <span>All 5 pipeline stages passed successfully ({testResult.latency_ms} ms latency on {testResult.device}).</span>
                      </div>
                    ) : (
                      <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-rose-300 text-xs flex items-center gap-2">
                        <XCircle className="w-4 h-4 text-rose-400 shrink-0" />
                        <span>Diagnostic failed: {testResult.failure_category || 'Error'} ({testResult.failure_detail}).</span>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* STEP 4: Preview CV Status */}
          {currentStep === 4 && (
            <div className="space-y-4 animate-in fade-in">
              <h3 className="text-sm font-bold text-white mb-1">Edge Stream Parameters & CV Preview</h3>
              
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="p-3.5 bg-slate-950 border border-slate-800 rounded-2xl">
                  <span className="text-slate-400">Model Engine</span>
                  <p className="text-sm font-black text-white mt-0.5">YOLOv8 Nano (yolov8n.pt)</p>
                  <span className="text-[10px] text-emerald-400 font-semibold">COCO Class 0 (Person) Only</span>
                </div>

                <div className="p-3.5 bg-slate-950 border border-slate-800 rounded-2xl">
                  <span className="text-slate-400">Inference Device</span>
                  <p className="text-sm font-black text-white mt-0.5">CPU (PyTorch)</p>
                  <span className="text-[10px] text-slate-400">Auto CUDA fallback available</span>
                </div>

                <div className="p-3.5 bg-slate-950 border border-slate-800 rounded-2xl">
                  <label className="text-slate-400 block mb-1">Target Resolution</label>
                  <select
                    value={resolution}
                    onChange={(e) => setResolution(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-800 rounded-lg p-1.5 text-xs text-white"
                  >
                    <option value="1080p">1080p (1920x1080)</option>
                    <option value="720p">720p (1280x720)</option>
                    <option value="480p">480p (640x480 - Recommended)</option>
                  </select>
                </div>

                <div className="p-3.5 bg-slate-950 border border-slate-800 rounded-2xl">
                  <label className="text-slate-400 block mb-1">Capture FPS Target</label>
                  <input
                    type="number"
                    value={fps}
                    onChange={(e) => setFps(Number(e.target.value))}
                    className="w-full bg-slate-900 border border-slate-800 rounded-lg p-1.5 text-xs text-white"
                  />
                </div>
              </div>
            </div>
          )}

          {/* STEP 5: Configure Virtual Line Crossing */}
          {currentStep === 5 && (
            <div className="space-y-4 animate-in fade-in">
              <div>
                <h3 className="text-sm font-bold text-white mb-1">Configure Entry & Exit Virtual Tripwire</h3>
                <p className="text-xs text-slate-400">
                  Virtual lines detect footfall direction and compute net store occupancy with 2.0s anti-jitter debouncing.
                </p>
              </div>

              <div className="space-y-2">
                <label className="p-3 bg-slate-950 border border-slate-800 rounded-xl flex items-center justify-between cursor-pointer">
                  <div>
                    <p className="text-xs font-bold text-white">Horizontal Entrance Tripwire</p>
                    <p className="text-[11px] text-slate-400">Line across center (P1: 0.0, 0.5 → P2: 1.0, 0.5)</p>
                  </div>
                  <input
                    type="radio"
                    name="line"
                    checked={lineConfig === 'horizontal_center'}
                    onChange={() => setLineConfig('horizontal_center')}
                    className="text-emerald-500"
                  />
                </label>

                <label className="p-3 bg-slate-950 border border-slate-800 rounded-xl flex items-center justify-between cursor-pointer">
                  <div>
                    <p className="text-xs font-bold text-white">Vertical Aisle Boundary Tripwire</p>
                    <p className="text-[11px] text-slate-400">Line down center (P1: 0.5, 0.0 → P2: 0.5, 1.0)</p>
                  </div>
                  <input
                    type="radio"
                    name="line"
                    checked={lineConfig === 'vertical_center'}
                    onChange={() => setLineConfig('vertical_center')}
                    className="text-emerald-500"
                  />
                </label>
              </div>
            </div>
          )}

          {/* STEP 6: Configure Queue Zone */}
          {currentStep === 6 && (
            <div className="space-y-4 animate-in fade-in">
              <div>
                <h3 className="text-sm font-bold text-white mb-1">Configure Checkout Queue Region & SLA</h3>
                <p className="text-xs text-slate-400">
                  When queue length exceeds threshold, Retail AI automatically raises an Action Center recommendation.
                </p>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-300 uppercase tracking-wider mb-2">
                  Queue Zone Name
                </label>
                <input
                  type="text"
                  value={queueZoneName}
                  onChange={(e) => setQueueZoneName(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-sm text-white"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-300 uppercase tracking-wider mb-2">
                  Queue Wait Time SLA (Seconds before Manager Alert)
                </label>
                <select
                  value={queueSlaSeconds}
                  onChange={(e) => setQueueSlaSeconds(Number(e.target.value))}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-sm text-white"
                >
                  <option value={120}>120 seconds (2.0 mins)</option>
                  <option value={180}>180 seconds (3.0 mins - Standard)</option>
                  <option value={240}>240 seconds (4.0 mins)</option>
                </select>
              </div>
            </div>
          )}

          {/* STEP 7: Save & Deploy Camera */}
          {currentStep === 7 && (
            <div className="space-y-4 animate-in fade-in">
              <h3 className="text-sm font-bold text-white mb-1">Review & Onboard Camera</h3>

              <div className="p-4 bg-slate-950 rounded-2xl border border-slate-800 space-y-2 text-xs">
                <div className="flex justify-between py-1 border-b border-slate-900">
                  <span className="text-slate-400">Camera Name:</span>
                  <span className="text-white font-bold">{cameraName}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-900">
                  <span className="text-slate-400">Source Type:</span>
                  <span className="text-emerald-400 font-bold uppercase">{sourceType}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-900">
                  <span className="text-slate-400">Zone Assigned:</span>
                  <span className="text-white font-medium">{zoneAssigned}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-900">
                  <span className="text-slate-400">Resolution & FPS:</span>
                  <span className="text-white font-medium">{resolution} @ {fps} FPS</span>
                </div>
                <div className="flex justify-between py-1">
                  <span className="text-slate-400">Queue Alert SLA:</span>
                  <span className="text-amber-400 font-bold">{queueSlaSeconds / 60} minutes</span>
                </div>
              </div>

              {/* Privacy Notice Banner */}
              <div className="p-4 bg-emerald-500/10 border border-emerald-500/30 rounded-2xl space-y-2 text-xs">
                <div className="flex items-center gap-2 text-emerald-400 font-bold">
                  <Shield className="w-4 h-4" />
                  <span>Privacy & Compliance Statement</span>
                </div>
                <ul className="text-slate-300 text-[11px] space-y-1 list-disc pl-4">
                  <li>Anonymous person detection only (YOLOv8 Class 0).</li>
                  <li>Strictly zero facial recognition or biometric identification.</li>
                  <li>No raw video feeds or customer biometric profiles are persisted by default.</li>
                </ul>
              </div>

              {saveError && (
                <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-rose-300 text-xs">
                  {saveError}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Modal Footer */}
        <div className="px-6 py-4 bg-slate-950 border-t border-slate-800 flex items-center justify-between">
          <button
            type="button"
            disabled={currentStep === 1}
            onClick={() => setCurrentStep((prev) => Math.max(1, prev - 1))}
            className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-bold transition flex items-center gap-1.5 disabled:opacity-30"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Previous
          </button>

          {currentStep < 7 ? (
            <button
              type="button"
              onClick={() => setCurrentStep((prev) => Math.min(7, prev + 1))}
              className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-bold transition flex items-center gap-1.5"
            >
              Next Step
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          ) : (
            <button
              type="button"
              onClick={handleSaveCamera}
              disabled={isSaving}
              className="px-5 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-bold transition flex items-center gap-1.5 disabled:opacity-50"
            >
              {isSaving ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Check className="w-3.5 h-3.5" />}
              {isSaving ? 'Deploying...' : 'SAVE & DEPLOY CAMERA'}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

