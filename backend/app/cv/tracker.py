"""
Multi-Object Tracker for Retail AI.
Maintains persistent, anonymous integer track IDs across video frames using IoU and centroid association.
Strictly zero facial recognition or biometric tracking.
"""

from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass, field
import time
import math
from app.cv.detector import Detection


@dataclass
class Track:
    track_id: int
    first_seen: float
    last_seen: float
    current_bbox: Tuple[float, float, float, float]
    current_center: Tuple[float, float]
    norm_center: Tuple[float, float]
    confidence: float
    trajectory: List[Tuple[float, float]] = field(default_factory=list) # History of normalized centers
    hits: int = 1
    time_since_update: int = 0
    zone: str = "Entrance"
    in_queue: bool = False
    queue_name: Optional[str] = None
    queue_entered_at: Optional[float] = None
    crossed_entry: bool = False
    crossed_exit: bool = False


def calculate_iou(boxA: Tuple[float, float, float, float], boxB: Tuple[float, float, float, float]) -> float:
    """Calculate Intersection over Union (IoU) between two bounding boxes (x1, y1, x2, y2)."""
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])

    interArea = max(0.0, xB - xA) * max(0.0, yB - yA)
    boxAArea = max(1e-5, (boxA[2] - boxA[0]) * (boxA[3] - boxA[1]))
    boxBArea = max(1e-5, (boxB[2] - boxB[0]) * (boxB[3] - boxB[1]))

    iou = interArea / float(boxAArea + boxBArea - interArea)
    return max(0.0, min(1.0, iou))


def calculate_distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    """Euclidean distance between two normalized 2D points."""
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


class MultiObjectTracker:
    """
    Robust Multi-Object Tracker maintaining stable track IDs across frames.
    Combines Bounding Box IoU and Centroid Proximity matching.
    """

    def __init__(
        self,
        max_track_age: int = 30,
        min_hits: int = 2,
        iou_threshold: float = 0.30,
        max_centroid_distance: float = 0.20 # In normalized units
    ):
        self.max_track_age = max_track_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        self.max_centroid_distance = max_centroid_distance
        self._next_track_id: int = 1
        self.tracks: Dict[int, Track] = {}

    def update(self, detections: List[Detection]) -> List[Track]:
        """
        Associate detections with existing tracks, update tracks, spawn new tracks,
        and prune expired tracks. Returns list of currently active confirmed tracks.
        """
        now = time.time()

        # Increment age for all active tracks
        for t in self.tracks.values():
            t.time_since_update += 1

        active_track_ids = list(self.tracks.keys())
        unmatched_detections = set(range(len(detections)))
        unmatched_tracks = set(active_track_ids)
        matched_pairs: List[Tuple[int, int]] = []

        # 1. Primary Association: Bounding Box IoU Matching
        for det_idx, det in enumerate(detections):
            best_track_id = None
            best_iou = self.iou_threshold

            for track_id in unmatched_tracks:
                track = self.tracks[track_id]
                iou = calculate_iou(det.bbox, track.current_bbox)
                if iou > best_iou:
                    best_iou = iou
                    best_track_id = track_id

            if best_track_id is not None:
                matched_pairs.append((best_track_id, det_idx))
                unmatched_tracks.remove(best_track_id)
                unmatched_detections.remove(det_idx)

        # 2. Secondary Association: Centroid Distance Matching for remaining detections
        remaining_unmatched_dets = list(unmatched_detections)
        for det_idx in remaining_unmatched_dets:
            det = detections[det_idx]
            best_track_id = None
            best_dist = self.max_centroid_distance

            for track_id in list(unmatched_tracks):
                track = self.tracks[track_id]
                dist = calculate_distance(det.norm_center, track.norm_center)
                if dist < best_dist:
                    best_dist = dist
                    best_track_id = track_id

            if best_track_id is not None:
                matched_pairs.append((best_track_id, det_idx))
                unmatched_tracks.remove(best_track_id)
                unmatched_detections.remove(det_idx)

        # 3. Update Matched Tracks
        for track_id, det_idx in matched_pairs:
            det = detections[det_idx]
            track = self.tracks[track_id]
            track.current_bbox = det.bbox
            track.current_center = det.center
            track.norm_center = det.norm_center
            track.confidence = det.confidence
            track.last_seen = now
            track.time_since_update = 0
            track.hits += 1
            track.trajectory.append(det.norm_center)
            # Keep trajectory history capped
            if len(track.trajectory) > 50:
                track.trajectory = track.trajectory[-50:]

        # 4. Create New Tracks for Unmatched Detections
        for det_idx in unmatched_detections:
            det = detections[det_idx]
            new_id = self._next_track_id
            self._next_track_id += 1

            self.tracks[new_id] = Track(
                track_id=new_id,
                first_seen=now,
                last_seen=now,
                current_bbox=det.bbox,
                current_center=det.center,
                norm_center=det.norm_center,
                confidence=det.confidence,
                trajectory=[det.norm_center],
                hits=1,
                time_since_update=0
            )

        # 5. Prune Expired Tracks
        expired_ids = [
            t_id for t_id, t in self.tracks.items()
            if t.time_since_update > self.max_track_age
        ]
        for t_id in expired_ids:
            del self.tracks[t_id]

        # Return confirmed active tracks (must have at least min_hits or be freshly updated)
        return [
            t for t in self.tracks.values()
            if t.hits >= self.min_hits and t.time_since_update <= 2
        ]

    def reset(self) -> None:
        """Reset all tracking state."""
        self.tracks.clear()
        self._next_track_id = 1
