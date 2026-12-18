import React, { useEffect, useState } from 'react';
import { Cpu, Thermometer, Zap, AlertTriangle, CheckCircle2 } from 'lucide-react';
import { api } from '../services/api';
import { SensorReading } from '../types';

export const IoTHealthView: React.FC = () => {
  const [readings, setReadings] = useState<SensorReading[]>([]);
  const [equipment, setEquipment] = useState<any[]>([]);

  useEffect(() => {
    api.getSensorReadings().then(setReadings);
    api.getEquipmentHealth().then(setEquipment);
  }, []);

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-extrabold text-white tracking-tight flex items-center gap-2">
            <Cpu className="w-5 h-5 text-emerald-400" />
            IoT & Cold Storage Equipment Health
          </h1>
          <p className="text-xs text-slate-400">
            Real-time telemetry from walk-in chillers, freezers, HVAC, and industrial power meters.
          </p>
        </div>
      </div>

      {/* Sensor Gauges */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {readings.map(s => {
          const isWarning = s.status === 'warning';
          return (
            <div
              key={s.id}
              className={`p-5 rounded-2xl border transition-all ${
                isWarning
                  ? 'bg-amber-950/20 border-amber-500/40 shadow-lg shadow-amber-950/20'
                  : 'bg-slate-900 border-slate-800'
              }`}
            >
              <div className="flex items-center justify-between text-xs mb-2">
                <span className="text-slate-400 truncate">{s.location}</span>
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                  isWarning ? 'bg-amber-500/20 text-amber-400' : 'bg-emerald-500/20 text-emerald-400'
                }`}>
                  {s.status}
                </span>
              </div>

              <div className="space-y-1">
                <strong className="text-sm text-white block">{s.name}</strong>
                <div className="text-3xl font-black font-mono text-white mt-2">
                  {s.current_value} {s.unit}
                </div>
                <span className="text-[10px] text-slate-500 block">
                  Safe Range: {s.min_threshold} to {s.max_threshold} {s.unit}
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Equipment Predictive Health Table */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 shadow-xl space-y-3">
        <h2 className="text-sm font-bold text-white">Equipment Telemetry & Predictive Maintenance Health</h2>
        <div className="space-y-2">
          {equipment.map((eq, idx) => (
            <div key={idx} className="p-3 bg-slate-950/60 border border-slate-800 rounded-xl flex items-center justify-between text-xs">
              <div>
                <strong className="text-white block text-sm">{eq.equipment}</strong>
                <span className="text-slate-400 text-[11px]">{eq.type} • Last Inspected: {eq.last_inspected}</span>
              </div>
              <div className="text-right">
                <span className="text-emerald-400 font-bold font-mono text-sm block">Health: {eq.health_score}%</span>
                <span className="text-slate-400 text-[10px]">{eq.next_service_due}</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};