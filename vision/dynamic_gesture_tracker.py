"""
GestureDeck AI - Dynamic Gesture Tracker
Mendeteksi gesture dinamis (gerakan) seperti swipe, circle, pinch, dan zoom.
Menggunakan tracking posisi tangan antar-frame untuk mengenali pola gerakan.
"""

import math
import time
from collections import deque


class DynamicGestureTracker:
    """
    Mendeteksi gesture dinamis berdasarkan pergerakan tangan antar-frame.
    Mendukung: swipe (4 arah), circle, pinch in/out.
    """

    # Konfigurasi default
    DEFAULT_CONFIG = {
        "history_length": 20,       # Jumlah frame posisi yang disimpan
        "swipe_min_distance": 80,   # Minimum pixel distance untuk swipe
        "swipe_max_time": 0.6,      # Maksimum waktu (detik) untuk swipe
        "swipe_direction_threshold": 0.7,  # Rasio dominan arah (0-1)
        "circle_min_points": 12,    # Minimum titik untuk circle
        "circle_tolerance": 0.35,   # Toleransi bentuk circle (0-1, lower = stricter)
        "pinch_threshold": 40,      # Jarak pixel untuk pinch detection
        "cooldown_ms": 1000,        # Cooldown antar dynamic gesture
    }

    def __init__(self, config=None):
        """
        Args:
            config: Dict konfigurasi override.
        """
        self.config = {**self.DEFAULT_CONFIG, **(config or {})}

        # Position history: deque of (x, y, timestamp)
        self._position_history = deque(maxlen=self.config["history_length"])
        self._pinch_history = deque(maxlen=10)

        # State
        self._last_trigger_time = 0
        self._confirmed_gesture = "NONE"
        self._is_tracking = False

        # Pinch state
        self._prev_pinch_distance = None

        print("[DynamicGesture] Tracker initialized")

    def update(self, hand_center, finger_states, landmarks=None):
        """
        Update tracker dengan posisi tangan terbaru.

        Args:
            hand_center: Tuple (x, y) titik tengah tangan.
            finger_states: Dict finger states dari LandmarkProcessor.
            landmarks: Raw landmarks untuk pinch detection.

        Returns:
            Dict gesture result atau None jika tidak ada gesture terdeteksi.
        """
        now = time.time()

        if hand_center is None:
            self._position_history.clear()
            self._prev_pinch_distance = None
            return None

        # Simpan posisi
        self._position_history.append((hand_center[0], hand_center[1], now))

        # Cek cooldown
        if (now - self._last_trigger_time) * 1000 < self.config["cooldown_ms"]:
            return None

        # Deteksi gesture dinamis
        result = None

        # 1. Cek swipe (tangan terbuka bergerak cepat)
        if self._is_open_hand(finger_states):
            result = self._detect_swipe()

        # 2. Cek circle (index finger drawing circle)
        if not result and finger_states.get("index") and not finger_states.get("middle"):
            result = self._detect_circle()

        # 3. Cek pinch (thumb + index)
        if not result and landmarks:
            result = self._detect_pinch(landmarks)

        if result:
            self._last_trigger_time = now
            self._confirmed_gesture = result["gesture"]
            self._position_history.clear()

        return result

    def _detect_swipe(self):
        """Deteksi swipe gesture berdasarkan gerakan cepat dalam satu arah."""
        if len(self._position_history) < 5:
            return None

        # Ambil posisi awal dan akhir dalam window waktu
        now = self._position_history[-1][2]
        start_idx = None

        for i, (x, y, t) in enumerate(self._position_history):
            if now - t <= self.config["swipe_max_time"]:
                start_idx = i
                break

        if start_idx is None or start_idx == len(self._position_history) - 1:
            return None

        start = self._position_history[start_idx]
        end = self._position_history[-1]

        dx = end[0] - start[0]
        dy = end[1] - start[1]
        distance = math.sqrt(dx ** 2 + dy ** 2)

        if distance < self.config["swipe_min_distance"]:
            return None

        # Tentukan arah dominan
        abs_dx = abs(dx)
        abs_dy = abs(dy)
        total = abs_dx + abs_dy

        if total == 0:
            return None

        # Cek apakah gerakan cukup linear (satu arah dominan)
        direction_ratio = max(abs_dx, abs_dy) / total
        if direction_ratio < self.config["swipe_direction_threshold"]:
            return None

        # Tentukan arah
        if abs_dx > abs_dy:
            gesture = "SWIPE_RIGHT" if dx > 0 else "SWIPE_LEFT"
        else:
            gesture = "SWIPE_DOWN" if dy > 0 else "SWIPE_UP"

        return {
            "gesture": gesture,
            "confidence": min(0.95, 0.7 + (distance / 200) * 0.25),
            "confirmed": True,
            "distance": distance,
            "direction": gesture.replace("SWIPE_", "").lower(),
        }

    def _detect_circle(self):
        """Deteksi gerakan melingkar."""
        min_points = self.config["circle_min_points"]
        if len(self._position_history) < min_points:
            return None

        # Ambil titik-titik terbaru
        points = [(p[0], p[1]) for p in list(self._position_history)[-min_points:]]

        # Hitung centroid
        cx = sum(p[0] for p in points) / len(points)
        cy = sum(p[1] for p in points) / len(points)

        # Hitung rata-rata radius
        radii = [math.sqrt((p[0] - cx) ** 2 + (p[1] - cy) ** 2) for p in points]
        avg_radius = sum(radii) / len(radii)

        if avg_radius < 20:  # Terlalu kecil
            return None

        # Hitung variasi radius (seberapa "bulat" gerakan)
        radius_variance = sum((r - avg_radius) ** 2 for r in radii) / len(radii)
        normalized_variance = math.sqrt(radius_variance) / avg_radius

        if normalized_variance > self.config["circle_tolerance"]:
            return None

        # Cek apakah titik awal dan akhir berdekatan (loop tertutup)
        start_end_dist = math.sqrt(
            (points[0][0] - points[-1][0]) ** 2 + (points[0][1] - points[-1][1]) ** 2
        )

        if start_end_dist > avg_radius * 0.8:
            return None

        # Tentukan arah rotasi (clockwise vs counter-clockwise)
        cross_sum = 0
        for i in range(len(points) - 1):
            cross_sum += (points[i + 1][0] - points[i][0]) * (points[i + 1][1] + points[i][1])

        direction = "clockwise" if cross_sum > 0 else "counter_clockwise"

        return {
            "gesture": "CIRCLE",
            "confidence": max(0.7, 1.0 - normalized_variance),
            "confirmed": True,
            "direction": direction,
            "radius": avg_radius,
        }

    def _detect_pinch(self, landmarks):
        """Deteksi pinch (thumb tip mendekati index tip)."""
        if len(landmarks) < 21:
            return None

        # Landmark 4 = thumb tip, 8 = index tip
        thumb_tip = None
        index_tip = None

        for lm in landmarks:
            if lm[0] == 4:
                thumb_tip = lm
            elif lm[0] == 8:
                index_tip = lm

        if not thumb_tip or not index_tip:
            return None

        distance = math.sqrt(
            (thumb_tip[1] - index_tip[1]) ** 2 + (thumb_tip[2] - index_tip[2]) ** 2
        )

        self._pinch_history.append(distance)

        if len(self._pinch_history) < 5:
            self._prev_pinch_distance = distance
            return None

        # Deteksi perubahan jarak (pinch in = jarak mengecil, pinch out = jarak membesar)
        avg_recent = sum(list(self._pinch_history)[-3:]) / 3
        avg_older = sum(list(self._pinch_history)[:3]) / 3

        change = avg_recent - avg_older

        if abs(change) < self.config["pinch_threshold"]:
            return None

        if distance < 30 and change < -self.config["pinch_threshold"]:
            self._pinch_history.clear()
            return {
                "gesture": "PINCH_IN",
                "confidence": 0.82,
                "confirmed": True,
                "distance": distance,
            }
        elif distance > 80 and change > self.config["pinch_threshold"]:
            self._pinch_history.clear()
            return {
                "gesture": "PINCH_OUT",
                "confidence": 0.82,
                "confirmed": True,
                "distance": distance,
            }

        self._prev_pinch_distance = distance
        return None

    @staticmethod
    def _is_open_hand(finger_states):
        """Cek apakah tangan terbuka (minimal 4 jari naik)."""
        if not finger_states:
            return False
        up_count = sum(1 for v in finger_states.values() if v)
        return up_count >= 4

    def get_confirmed_gesture(self):
        """Mengembalikan dynamic gesture terakhir yang terkonfirmasi."""
        return self._confirmed_gesture

    def reset(self):
        """Reset state tracker."""
        self._position_history.clear()
        self._pinch_history.clear()
        self._confirmed_gesture = "NONE"
        self._prev_pinch_distance = None
