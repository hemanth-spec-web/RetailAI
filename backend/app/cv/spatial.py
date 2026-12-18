"""
Spatial and Geometric Analytics Engine for Retail AI.
Implements Virtual Line Crossing (with anti-jitter debouncing), Zone Polygon Mapping,
and Queue Latency Estimation.
"""

from typing import List, Dict, Optional, Tuple, Any
import time
from app.cv.tracker import Track


def ccw(A: Tuple[float, float], B: Tuple[float, float], C: Tuple[float, float]) -> bool:
    """Counter-clockwise test for 3 2D points."""
    return (C[1] - A[1]) * (B[0] - A[0]) > (B[1] - A[1]) * (C[0] - A[0])


def segments_intersect(
    A: Tuple[float, float],
    B: Tuple[float, float],
    C: Tuple[float, float],
    D: Tuple[float, float]
) -> bool:
    """Returns True if line segment AB intersects line segment CD."""
    return (ccw(A, C, D) != ccw(B, C, D)) and (ccw(A, B, C) != ccw(A, B, D))


def point_in_polygon(point: Tuple[float, float], polygon: List[Tuple[float, float]]) -> bool:
    """
    Ray casting algorithm to determine whether a point (x, y) lies inside a polygon.
    Polygon is a list of (x, y) vertices.
    """
    if len(polygon) < 3:
        return False

    x, y = point
    inside = False
    n = len(polygon)

    p1x, p1y = polygon[0]
    for i in range(1, n + 1):
        p2x, p2y = polygon[i % n]
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xinters:
                        inside = not inside
        p1x, p1y = p2x, p2y

    return inside


class VirtualLine:
    """
    Virtual tripwire line for counting entries and exits.
    Includes anti-jitter debouncing to prevent multiple counts on edge hovering.
    """

    def __init__(
        self,
        p1: Tuple[float, float],
        p2: Tuple[float, float],
        line_name: str = "entry_line",
        debounce_seconds: float = 3.0
    ):
        self.p1 = p1
        self.p2 = p2
        self.line_name = line_name
        self.debounce_seconds = debounce_seconds
        self.total_entries = 0
        self.total_exits = 0
        # Track IDs and their last crossing timestamp
        self._crossing_timestamps: Dict[int, float] = {}

    def check_crossing(self, track: Track) -> Optional[str]:
        """
        Check if the track's movement trajectory crossed this virtual line.
        Returns 'entry', 'exit', or None.
        """
        if len(track.trajectory) < 2:
            return None

        now = time.time()
        # Debounce check
        if track.track_id in self._crossing_timestamps:
            if now - self._crossing_timestamps[track.track_id] < self.debounce_seconds:
                return None

        # Check intersection between last step vector and the virtual line
        prev_pos = track.trajectory[-2]
        curr_pos = track.trajectory[-1]

        if segments_intersect(prev_pos, curr_pos, self.p1, self.p2):
            # Determine direction: vector cross product orientation
            # Line vector: (p2[0] - p1[0], p2[1] - p1[1])
            # Direction vector: (curr_pos[0] - prev_pos[0], curr_pos[1] - prev_pos[1])
            dx_line = self.p2[0] - self.p1[0]
            dy_line = self.p2[1] - self.p1[1]
            dx_move = curr_pos[0] - prev_pos[0]
            dy_move = curr_pos[1] - prev_pos[1]

            cross_prod = dx_line * dy_move - dy_line * dx_move

            self._crossing_timestamps[track.track_id] = now

            if cross_prod > 0:
                self.total_entries += 1
                track.crossed_entry = True
                return "entry"
            else:
                self.total_exits += 1
                track.crossed_exit = True
                return "exit"

        return None

    def reset_counts(self) -> None:
        self.total_entries = 0
        self.total_exits = 0
        self._crossing_timestamps.clear()


class StoreZoneManager:
    """
    Manages named store zones and checkout queue regions.
    """

    def __init__(
        self,
        store_zones: Dict[str, List[Tuple[float, float]]],
        queue_zones: Dict[str, List[Tuple[float, float]]],
        service_rate_seconds: float = 45.0
    ):
        self.store_zones = store_zones
        self.queue_zones = queue_zones
        self.service_rate_seconds = service_rate_seconds
        # Queue dwell records: {track_id: enter_timestamp}
        self._queue_dwell_times: Dict[str, Dict[int, float]] = {
            q_name: {} for q_name in queue_zones.keys()
        }
        self._completed_dwells: Dict[str, List[float]] = {
            q_name: [] for q_name in queue_zones.keys()
        }

    def update_spatial_tracking(self, tracks: List[Track]) -> Dict[str, Any]:
        """
        Maps all active tracks into store zones and queue polygons.
        Returns current zone occupancy counts and queue latency statistics.
        """
        now = time.time()
        zone_counts: Dict[str, int] = {z: 0 for z in self.store_zones.keys()}
        queue_counts: Dict[str, int] = {q: 0 for q in self.queue_zones.keys()}
        queue_tracks: Dict[str, List[int]] = {q: [] for q in self.queue_zones.keys()}

        active_track_ids = {t.track_id for t in tracks}

        for track in tracks:
            pt = track.norm_center

            # 1. Map to Store Zone
            assigned_zone = "Main Floor"
            for z_name, poly in self.store_zones.items():
                if point_in_polygon(pt, poly):
                    assigned_zone = z_name
                    zone_counts[z_name] = zone_counts.get(z_name, 0) + 1
                    break
            track.zone = assigned_zone

            # 2. Check Queue Zones
            in_any_queue = False
            for q_name, poly in self.queue_zones.items():
                if point_in_polygon(pt, poly):
                    in_any_queue = True
                    queue_counts[q_name] = queue_counts.get(q_name, 0) + 1
                    queue_tracks[q_name].append(track.track_id)
                    track.in_queue = True
                    track.queue_name = q_name

                    # Record dwell start
                    if track.track_id not in self._queue_dwell_times[q_name]:
                        self._queue_dwell_times[q_name][track.track_id] = now
                    break

            if not in_any_queue and track.in_queue:
                # Track exited queue -> record completed dwell
                q_name = track.queue_name
                if q_name and track.track_id in self._queue_dwell_times.get(q_name, {}):
                    dwell = now - self._queue_dwell_times[q_name][track.track_id]
                    if dwell > 3.0: # Filter transient pass-throughs
                        self._completed_dwells[q_name].append(dwell)
                    del self._queue_dwell_times[q_name][track.track_id]

                track.in_queue = False
                track.queue_name = None

        # Clean up stale tracks from queue dwell trackers
        for q_name, dwell_map in self._queue_dwell_times.items():
            for t_id in list(dwell_map.keys()):
                if t_id not in active_track_ids:
                    del dwell_map[t_id]

        # Calculate Queue Analytics
        queue_stats: List[Dict[str, Any]] = []
        total_queue_customers = 0

        for q_name, count in queue_counts.items():
            total_queue_customers += count
            estimated_wait_sec = count * self.service_rate_seconds
            estimated_wait_min = round(estimated_wait_sec / 60.0, 1)

            # Determine queue status
            if count <= 2:
                status = "normal"
            elif count <= 5:
                status = "moderate"
            else:
                status = "high"

            # Compute average observed dwell if available
            recent_dwells = self._completed_dwells.get(q_name, [])[-20:]
            avg_dwell_sec = round(sum(recent_dwells) / len(recent_dwells), 1) if recent_dwells else estimated_wait_sec

            queue_stats.append({
                "queue_name": q_name,
                "customer_count": count,
                "track_ids": queue_tracks[q_name],
                "estimated_wait_seconds": int(estimated_wait_sec),
                "estimated_wait_minutes": estimated_wait_min,
                "average_observed_dwell_sec": avg_dwell_sec,
                "status": status,
                "sla_breached": estimated_wait_sec > 180
            })

        return {
            "zone_distribution": zone_counts,
            "queue_stats": queue_stats,
            "total_in_queue": total_queue_customers
        }
