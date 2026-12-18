import React, { useRef, useEffect, useState } from 'react';
import { StoreZone } from '../types';

interface StoreTwinCanvasProps {
  zones: StoreZone[];
  showHeatmap: boolean;
  showTracks: boolean;
  showCameras: boolean;
  showSensors: boolean;
  onSelectZone?: (zone: StoreZone) => void;
}

interface SimulatedShopper {
  id: number;
  x: number;
  y: number;
  targetX: number;
  targetY: number;
  color: string;
}

export const StoreTwinCanvas: React.FC<StoreTwinCanvasProps> = ({
  zones,
  showHeatmap,
  showTracks,
  showCameras,
  showSensors,
  onSelectZone
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [hoveredZone, setHoveredZone] = useState<StoreZone | null>(null);
  const shoppersRef = useRef<SimulatedShopper[]>([]);

  useEffect(() => {
    const shoppers: SimulatedShopper[] = [];
    for (let i = 0; i < 32; i++) {
      shoppers.push({
        id: i,
        x: Math.random() * 700 + 50,
        y: Math.random() * 450 + 50,
        targetX: Math.random() * 700 + 50,
        targetY: Math.random() * 450 + 50,
        color: i % 3 === 0 ? '#10b981' : (i % 3 === 1 ? '#38bdf8' : '#f59e0b')
      });
    }
    shoppersRef.current = shoppers;
  }, []);

  useEffect(() => {
    let animationFrameId: number;

    const render = () => {
      const canvas = canvasRef.current;
      if (!canvas) return;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;

      ctx.fillStyle = '#0b0f19';
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      ctx.strokeStyle = '#1e293b';
      ctx.lineWidth = 0.5;
      for (let x = 0; x < canvas.width; x += 40) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, canvas.height);
        ctx.stroke();
      }
      for (let y = 0; y < canvas.height; y += 40) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(canvas.width, y);
        ctx.stroke();
      }

      zones.forEach(zone => {
        const isHovered = hoveredZone?.id === zone.id;
        ctx.fillStyle = isHovered ? `${zone.color}33` : `${zone.color}15`;
        ctx.strokeStyle = zone.color;
        ctx.lineWidth = isHovered ? 2.5 : 1.2;

        ctx.fillRect(zone.x, zone.y, zone.width, zone.height);
        ctx.strokeRect(zone.x, zone.y, zone.width, zone.height);

        ctx.fillStyle = '#f8fafc';
        ctx.font = 'bold 11px sans-serif';
        ctx.fillText(zone.name, zone.x + 10, zone.y + 22);

        ctx.fillStyle = '#94a3b8';
        ctx.font = '10px monospace';
        ctx.fillText(`${zone.occupancy} active`, zone.x + 10, zone.y + 38);
      });

      if (showHeatmap) {
        const gradient1 = ctx.createRadialGradient(210, 120, 10, 210, 120, 140);
        gradient1.addColorStop(0, 'rgba(239, 68, 68, 0.45)');
        gradient1.addColorStop(0.5, 'rgba(245, 158, 11, 0.25)');
        gradient1.addColorStop(1, 'rgba(239, 68, 68, 0)');
        ctx.fillStyle = gradient1;
        ctx.fillRect(50, 50, 320, 140);

        const gradient2 = ctx.createRadialGradient(610, 460, 10, 610, 460, 120);
        gradient2.addColorStop(0, 'rgba(239, 68, 68, 0.55)');
        gradient2.addColorStop(0.6, 'rgba(245, 158, 11, 0.3)');
        gradient2.addColorStop(1, 'rgba(239, 68, 68, 0)');
        ctx.fillStyle = gradient2;
        ctx.fillRect(480, 420, 260, 80);
      }

      if (showTracks) {
        shoppersRef.current.forEach(shopper => {
          const dx = shopper.targetX - shopper.x;
          const dy = shopper.targetY - shopper.y;
          const dist = Math.sqrt(dx * dx + dy * dy);

          if (dist < 4) {
            shopper.targetX = Math.random() * 680 + 60;
            shopper.targetY = Math.random() * 420 + 60;
          } else {
            shopper.x += (dx / dist) * 0.8;
            shopper.y += (dy / dist) * 0.8;
          }

          ctx.beginPath();
          ctx.arc(shopper.x, shopper.y, 4, 0, Math.PI * 2);
          ctx.fillStyle = shopper.color;
          ctx.fill();

          ctx.beginPath();
          ctx.arc(shopper.x, shopper.y, 7, 0, Math.PI * 2);
          ctx.strokeStyle = `${shopper.color}44`;
          ctx.lineWidth = 1;
          ctx.stroke();
        });
      }

      if (showCameras) {
        const camCoords = [
          { name: 'CAM-01', x: 110, y: 460 },
          { name: 'CAM-02', x: 210, y: 120 },
          { name: 'CAM-03', x: 240, y: 300 },
          { name: 'CAM-04', x: 610, y: 460 },
          { name: 'CAM-05', x: 560, y: 120 }
        ];

        camCoords.forEach(c => {
          ctx.fillStyle = '#10b981';
          ctx.beginPath();
          ctx.arc(c.x, c.y, 6, 0, Math.PI * 2);
          ctx.fill();

          ctx.fillStyle = 'rgba(16, 185, 129, 0.1)';
          ctx.beginPath();
          ctx.moveTo(c.x, c.y);
          ctx.arc(c.x, c.y, 45, 0, Math.PI * 0.6);
          ctx.fill();

          ctx.fillStyle = '#6ee7b7';
          ctx.font = '9px monospace';
          ctx.fillText(c.name, c.x + 8, c.y + 3);
        });
      }

      if (showSensors) {
        const sensorCoords = [
          { name: 'CHILLER-01 (3.4°C)', x: 340, y: 80, status: '#10b981' },
          { name: 'FREEZER-02 (-15.8°C)', x: 380, y: 340, status: '#f59e0b' },
          { name: 'HVAC-01 (46.5kW)', x: 680, y: 80, status: '#10b981' }
        ];

        sensorCoords.forEach(s => {
          ctx.fillStyle = s.status;
          ctx.fillRect(s.x - 4, s.y - 4, 8, 8);

          ctx.fillStyle = '#e2e8f0';
          ctx.font = '9px sans-serif';
          ctx.fillText(s.name, s.x + 8, s.y + 3);
        });
      }

      animationFrameId = requestAnimationFrame(render);
    };

    render();
    return () => cancelAnimationFrame(animationFrameId);
  }, [zones, showHeatmap, showTracks, showCameras, showSensors, hoveredZone]);

  const handleMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const scaleX = canvas.width / rect.width;
    const scaleY = canvas.height / rect.height;
    const mouseX = (e.clientX - rect.left) * scaleX;
    const mouseY = (e.clientY - rect.top) * scaleY;

    const hit = zones.find(
      z => mouseX >= z.x && mouseX <= z.x + z.width && mouseY >= z.y && mouseY <= z.y + z.height
    );
    setHoveredZone(hit || null);
  };

  const handleClick = () => {
    if (hoveredZone && onSelectZone) {
      onSelectZone(hoveredZone);
    }
  };

  return (
    <div className="relative bg-[#090d16] border border-slate-800 rounded-2xl overflow-hidden shadow-2xl">
      <div className="absolute top-4 left-4 z-10 bg-slate-900/90 backdrop-blur-md border border-slate-800 rounded-xl px-3 py-2 text-xs flex items-center gap-3">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-ping" />
          <span className="font-bold text-slate-200">2D DIGITAL STORE TWIN</span>
        </div>
        <span className="text-slate-400">|</span>
        <span className="text-slate-300 font-mono text-[11px]">14,500 sq.ft Floor Area</span>
      </div>

      <canvas
        ref={canvasRef}
        width={800}
        height={540}
        onMouseMove={handleMouseMove}
        onClick={handleClick}
        className="w-full h-auto cursor-crosshair block"
      />

      {hoveredZone && (
        <div className="absolute bottom-4 left-4 z-10 bg-slate-900/95 backdrop-blur-md border border-slate-700 rounded-xl p-3 text-xs shadow-xl animate-in fade-in">
          <p className="font-bold text-slate-200 text-sm">{hoveredZone.name}</p>
          <div className="flex gap-4 mt-1 text-slate-400">
            <span>Occupancy: <strong className="text-emerald-400">{hoveredZone.occupancy} shoppers</strong></span>
            <span>Dwell Avg: <strong className="text-white">3.4 mins</strong></span>
          </div>
        </div>
      )}
    </div>
  );
};
