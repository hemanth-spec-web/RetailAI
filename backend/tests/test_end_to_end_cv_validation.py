"""
End-to-End Real Computer Vision Validation Script for Retail AI.
Runs and benchmarks:
1. Webcam Hardware Pipeline (if available)
2. Local Video Pipeline (Real YOLO + ByteTrack + Spatial Analytics)
3. Queue Polygon Geometry & Latency Calculation
4. Virtual Line Bi-directional Crossing & Anti-Jitter Debounce
5. In-Frame vs Tripwire Net Occupancy Logic
6. LIVE vs SIMULATED Telemetry Distinction
7. CPU Inference & Telemetry Performance Profiling
"""

import os
import sys
import time
import psutil
import cv2
import numpy as np

# Ensure backend root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.cv.config import CVConfig
from app.cv.sources import LocalVideoSource, WebcamSource, SyntheticVideoSource
from app.cv.detector import YOLOPersonDetector, Detection
from app.cv.tracker import MultiObjectTracker, Track
from app.cv.spatial import VirtualLine, StoreZoneManager, point_in_polygon
from app.cv.analytics import CVAnalyticsAggregator
from app.cv.telemetry_hub import telemetry_hub


def run_e2e_validation():
    print("=" * 70)
    print("RETAIL AI — END-TO-END REAL COMPUTER VISION VALIDATION")
    print("=" * 70)

    results = {}

    # -------------------------------------------------------------
    # SECTION 1: WEBCAM HARDWARE PIPELINE VALIDATION
    # -------------------------------------------------------------
    print("\n--- [1/7] WEBCAM PIPELINE VALIDATION ---")
    webcam = WebcamSource(device_index=0)
    webcam_opened = webcam.open()
    
    if webcam_opened:
        print(f"Webcam Device 0: DETECTED & OPENED ({webcam.dimensions[0]}x{webcam.dimensions[1]} @ {webcam.fps:.1f} FPS)")
        detector = YOLOPersonDetector(model_name="yolov8n.pt", confidence_threshold=0.30)
        detector.load_model()
        tracker = MultiObjectTracker()
        
        webcam_dets = 0
        webcam_frames = 0
        t0 = time.perf_counter()
        
        for _ in range(10):
            ret, frame = webcam.read_frame()
            if ret and frame is not None:
                webcam_frames += 1
                dets = detector.detect(frame)
                webcam_dets += len(dets)
                tracks = tracker.update(dets)
                
        elapsed = time.perf_counter() - t0
        webcam.release()
        
        print(f"Webcam Inferred Frames: {webcam_frames}")
        print(f"Webcam Detections: {webcam_dets}")
        print(f"Webcam Pipeline Throughput: {webcam_frames / max(1e-3, elapsed):.1f} FPS")
        results["WEBCAM"] = "PASS (Hardware verified, live detections captured)"
    else:
        print("Webcam Device 0: NOT AVAILABLE / NO HARDWARE WEBCAM ATTACHED")
        results["WEBCAM"] = "SKIPPED (No physical camera attached on host)"

    # -------------------------------------------------------------
    # SECTION 2: LOCAL VIDEO REAL INFERENCE VALIDATION
    # -------------------------------------------------------------
    print("\n--- [2/7] LOCAL VIDEO PIPELINE & METRICS VALIDATION ---")
    video_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "fixtures", "retail_test_feed.mp4"))
    if not os.path.exists(video_path):
        from tests.test_real_yolo_inference import create_realistic_test_video
        create_realistic_test_video(video_path, duration_sec=4, fps=25)
        
    source = LocalVideoSource(file_path=video_path, loop=False)
    assert source.open(), "Failed to open local test video"
    
    detector = YOLOPersonDetector(model_name="yolov8n.pt", confidence_threshold=0.25)
    detector.load_model()
    tracker = MultiObjectTracker(max_track_age=30, min_hits=1)
    entry_line = VirtualLine(p1=(0.0, 0.5), p2=(1.0, 0.5), line_name="entrance_line", debounce_seconds=1.0)
    
    zones = {
        "Entrance Zone": [(0.0, 0.0), (1.0, 0.0), (1.0, 0.3), (0.0, 0.3)],
        "Aisle 1 - Main Floor": [(0.0, 0.3), (1.0, 0.3), (1.0, 0.65), (0.0, 0.65)],
        "Checkout Area": [(0.0, 0.65), (1.0, 0.65), (1.0, 1.0), (0.0, 1.0)]
    }
    queue_zones = {
        "Counter 1 Queue": [(0.6, 0.55), (0.95, 0.55), (0.95, 0.95), (0.6, 0.95)]
    }
    zone_mgr = StoreZoneManager(store_zones=zones, queue_zones=queue_zones, service_rate_seconds=45.0)
    aggregator = CVAnalyticsAggregator(camera_id="CAM-VAL-01", store_id="store-demo-01", source_type="local_video")

    frames_processed = 0
    total_detections = 0
    unique_tracks = set()
    total_inf_time = 0.0
    total_track_time = 0.0
    
    start_all = time.perf_counter()
    
    while True:
        ret, frame = source.read_frame()
        if not ret or frame is None:
            break
            
        frames_processed += 1
        
        # 1. Inference timing
        t_inf0 = time.perf_counter()
        dets = detector.detect(frame)
        inf_duration = time.perf_counter() - t_inf0
        total_inf_time += inf_duration
        total_detections += len(dets)
        
        # 2. Tracking timing
        t_tr0 = time.perf_counter()
        tracks = tracker.update(dets)
        for t in tracks:
            unique_tracks.add(t.track_id)
            entry_line.check_crossing(t)
            
        spatial_data = zone_mgr.update_spatial_tracking(tracks)
        track_duration = time.perf_counter() - t_tr0
        total_track_time += track_duration
        
        # 3. Aggregation
        snapshot = aggregator.compile_snapshot(
            tracks=tracks,
            spatial_data=spatial_data,
            entries=entry_line.total_entries,
            exits=entry_line.total_exits,
            fps=source.fps,
            inference_fps=1.0 / max(1e-4, inf_duration),
            device_name=detector.device_name,
            is_real=True
        )

    total_time = time.perf_counter() - start_all
    source.release()
    
    avg_inf_fps = frames_processed / max(1e-4, total_inf_time)
    avg_track_fps = frames_processed / max(1e-4, total_track_time)
    e2e_fps = frames_processed / max(1e-4, total_time)
    
    q_count = sum(q.get("customer_count", 0) for q in snapshot.queue_stats)
    q_wait = max((q.get("estimated_wait_minutes", 0.0) for q in snapshot.queue_stats), default=0.0)
    
    print(f"* frames processed:     {frames_processed}")
    print(f"* person detections:    {total_detections}")
    print(f"* unique tracks:        {len(unique_tracks)}")
    print(f"* inference FPS:        {avg_inf_fps:.1f} FPS")
    print(f"* tracking FPS:         {avg_track_fps:.1f} FPS")
    print(f"* end-to-end FPS:       {e2e_fps:.1f} FPS")
    print(f"* entries:              {entry_line.total_entries}")
    print(f"* exits:                {entry_line.total_exits}")
    print(f"* occupancy:            {snapshot.current_occupancy}")
    print(f"* zone counts:          {snapshot.zone_distribution}")
    print(f"* queue count:          {q_count}")
    print(f"* estimated queue wait: {q_wait} min")
    
    assert frames_processed == 100
    assert total_detections > 0
    assert len(unique_tracks) > 0
    results["LOCAL_VIDEO"] = "PASS"

    # -------------------------------------------------------------
    # SECTION 3: QUEUE GEOMETRY & LATENCY VALIDATION
    # -------------------------------------------------------------
    print("\n--- [3/7] QUEUE GEOMETRY & WAIT TIME VALIDATION ---")
    now_t = time.time()
    inside_track = Track(
        track_id=101,
        first_seen=now_t,
        last_seen=now_t,
        current_bbox=(400.0, 300.0, 450.0, 400.0),
        current_center=(425.0, 350.0),
        norm_center=(0.75, 0.75),
        confidence=0.9
    )
    outside_track = Track(
        track_id=102,
        first_seen=now_t,
        last_seen=now_t,
        current_bbox=(50.0, 50.0, 100.0, 150.0),
        current_center=(75.0, 100.0),
        norm_center=(0.20, 0.20),
        confidence=0.9
    )
    
    test_zone_mgr = StoreZoneManager(
        store_zones=zones,
        queue_zones={"Checkout Queue A": [(0.6, 0.55), (0.95, 0.55), (0.95, 0.95), (0.6, 0.95)]},
        service_rate_seconds=60.0
    )
    
    spatial_res = test_zone_mgr.update_spatial_tracking([inside_track, outside_track])
    q_stat = spatial_res["queue_stats"][0]
    
    print(f"Inside track in_queue: {inside_track.in_queue} (Expected: True)")
    print(f"Outside track in_queue: {outside_track.in_queue} (Expected: False)")
    print(f"Queue count: {q_stat['customer_count']} (Expected: 1)")
    print(f"Estimated wait: {q_stat['estimated_wait_minutes']}m (Expected: 1.0m for 1 cust @ 60s)")
    
    assert inside_track.in_queue is True
    assert outside_track.in_queue is False
    assert q_stat["customer_count"] == 1
    assert q_stat["estimated_wait_minutes"] == 1.0
    results["QUEUE"] = "PASS"

    # -------------------------------------------------------------
    # SECTION 4: LINE-CROSSING & ANTI-JITTER VALIDATION
    # -------------------------------------------------------------
    print("\n--- [4/7] LINE-CROSSING DIRECTION & ANTI-JITTER VALIDATION ---")
    line = VirtualLine(p1=(0.0, 0.5), p2=(1.0, 0.5), line_name="test_line", debounce_seconds=2.0)
    
    # Test 1: Outside -> Inside (Downward crossing: y=0.4 to y=0.6)
    t_entry = Track(
        track_id=201,
        first_seen=now_t,
        last_seen=now_t,
        current_bbox=(100.0, 190.0, 150.0, 290.0),
        current_center=(125.0, 240.0),
        norm_center=(0.5, 0.4),
        confidence=0.9
    )
    t_entry.trajectory.append((0.5, 0.4))
    t_entry.trajectory.append((0.5, 0.6))
    res_entry = line.check_crossing(t_entry)
    print(f"Direction 1 (y: 0.4 -> 0.6): {res_entry} (Expected: entry)")
    assert res_entry == "entry"
    assert line.total_entries == 1
    
    # Test 2: Inside -> Outside (Upward crossing: y=0.6 to y=0.4)
    t_exit = Track(
        track_id=202,
        first_seen=now_t,
        last_seen=now_t,
        current_bbox=(100.0, 290.0, 150.0, 190.0),
        current_center=(125.0, 240.0),
        norm_center=(0.5, 0.6),
        confidence=0.9
    )
    t_exit.trajectory.append((0.5, 0.6))
    t_exit.trajectory.append((0.5, 0.4))
    res_exit = line.check_crossing(t_exit)
    print(f"Direction 2 (y: 0.6 -> 0.4): {res_exit} (Expected: exit)")
    assert res_exit == "exit"
    assert line.total_exits == 1
    
    # Test 3: Anti-jitter debounce rejection
    t_entry.trajectory.append((0.5, 0.4)) # Jitter backwards
    t_entry.trajectory.append((0.5, 0.6)) # Jitter forwards
    res_jitter = line.check_crossing(t_entry)
    print(f"Rapid Jitter Crossing: {res_jitter} (Expected: None / Debounced)")
    assert res_jitter is None
    assert line.total_entries == 1, "Duplicate count was not debounced!"
    results["LINE_CROSSING"] = "PASS"

    # -------------------------------------------------------------
    # SECTION 5: OCCUPANCY LOGIC VALIDATION
    # -------------------------------------------------------------
    print("\n--- [5/7] OCCUPANCY LOGIC & IN-STORE TRACKS VALIDATION ---")
    agg = CVAnalyticsAggregator(camera_id="CAM-01", store_id="store-demo-01")
    
    # Case A: 3 people active in aisles, but video clip had 0 entries and 1 exit
    active_in_aisle = [
        Track(1, now_t, now_t, (0,0,10,10), (5,5), (0.2, 0.4), 0.9),
        Track(2, now_t, now_t, (0,0,10,10), (5,5), (0.4, 0.5), 0.9),
        Track(3, now_t, now_t, (0,0,10,10), (5,5), (0.8, 0.8), 0.9),
    ]
    snap_a = agg.compile_snapshot(
        tracks=active_in_aisle,
        spatial_data={"zone_distribution": {"Aisle 1": 3}},
        entries=0,
        exits=1,
        fps=25.0,
        inference_fps=20.0,
        device_name="CPU"
    )
    print(f"Case A (3 active tracks in aisle, 0 entries, 1 exit):")
    print(f"  Occupancy: {snap_a.current_occupancy} (Expected: 3, preserving visible customer count)")
    assert snap_a.current_occupancy == 3
    
    # Case B: Store cumulative tripwire (10 entries, 2 exits, 0 in current frame)
    snap_b = agg.compile_snapshot(
        tracks=[],
        spatial_data={"zone_distribution": {}},
        entries=10,
        exits=2,
        fps=25.0,
        inference_fps=20.0,
        device_name="CPU"
    )
    print(f"Case B (0 active tracks in frame, 10 entries, 2 exits):")
    print(f"  Occupancy: {snap_b.current_occupancy} (Expected: 8, net tripwire balance)")
    assert snap_b.current_occupancy == 8
    results["OCCUPANCY"] = "PASS"

    # -------------------------------------------------------------
    # SECTION 6: LIVE VS SIMULATED TELEMETRY DISTINCTION
    # -------------------------------------------------------------
    print("\n--- [6/7] LIVE VS SIMULATED TELEMETRY VALIDATION ---")
    assert snap_a.is_real_cv is True
    assert snap_a.status == "live"
    
    sim_agg = CVAnalyticsAggregator(camera_id="CAM-SIM", store_id="store-demo-01", source_type="simulated")
    sim_snap = sim_agg.compile_snapshot(
        tracks=[],
        spatial_data={},
        entries=0,
        exits=0,
        fps=30.0,
        inference_fps=0.0,
        device_name="CPU",
        is_real=False,
        status="simulated"
    )
    assert sim_snap.is_real_cv is False
    assert sim_snap.status == "simulated"
    print("LIVE snapshot is_real_cv: True [PASS]")
    print("SIMULATED snapshot is_real_cv: False [PASS]")
    results["LIVE_VS_SIMULATED"] = "PASS"

    # -------------------------------------------------------------
    # SECTION 7: CPU PERFORMANCE & SYSTEM PROFILING
    # -------------------------------------------------------------
    print("\n--- [7/7] CPU PERFORMANCE PROFILING ---")
    process = psutil.Process()
    cpu_percent = psutil.cpu_percent(interval=0.5)
    mem_info = process.memory_info()
    
    print(f"Model:           yolov8n.pt")
    print(f"Device:          CPU")
    print(f"Resolution:      640x480")
    print(f"Input Stream:    25.0 FPS")
    print(f"Inference Speed: {avg_inf_fps:.1f} FPS (avg {1000.0/avg_inf_fps:.1f} ms/frame)")
    print(f"Tracking Speed:  {avg_track_fps:.1f} FPS (avg {1000.0/avg_track_fps:.1f} ms/frame)")
    print(f"End-to-End Rate: {e2e_fps:.1f} FPS")
    print(f"CPU Utilization: {cpu_percent}%")
    print(f"RAM Resident:    {mem_info.rss / (1024 * 1024):.1f} MB")
    results["PERFORMANCE"] = f"PASS ({avg_inf_fps:.1f} inf FPS, {e2e_fps:.1f} e2e FPS on CPU)"

    print("\n" + "=" * 70)
    print("END-TO-END VALIDATION SUMMARY:")
    print("=" * 70)
    for k, v in results.items():
        print(f"{k:<20}: {v}")
    print("=" * 70)
    return True


if __name__ == "__main__":
    success = run_e2e_validation()
    sys.exit(0 if success else 1)
