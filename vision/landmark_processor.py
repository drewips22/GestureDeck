"""
GestureDeck AI - Landmark Processor Module
Mengolah landmark mentah menjadi state jari (terbuka/tertutup) dan informasi posisi.
Menggunakan multi-metric approach untuk deteksi ibu jari yang lebih akurat.
"""

import math


# MediaPipe Hand Landmark IDs
class LandmarkID:
    """Konstanta ID landmark sesuai MediaPipe Hands."""
    WRIST = 0
    THUMB_CMC = 1
    THUMB_MCP = 2
    THUMB_IP = 3
    THUMB_TIP = 4
    INDEX_MCP = 5
    INDEX_PIP = 6
    INDEX_DIP = 7
    INDEX_TIP = 8
    MIDDLE_MCP = 9
    MIDDLE_PIP = 10
    MIDDLE_DIP = 11
    MIDDLE_TIP = 12
    RING_MCP = 13
    RING_PIP = 14
    RING_DIP = 15
    RING_TIP = 16
    PINKY_MCP = 17
    PINKY_PIP = 18
    PINKY_DIP = 19
    PINKY_TIP = 20


class LandmarkProcessor:
    """Memproses landmark tangan menjadi state jari dan data posisi."""

    # Mapping jari ke landmark IDs: (tip, dip, pip, mcp)
    FINGER_LANDMARKS = {
        "thumb": (LandmarkID.THUMB_TIP, LandmarkID.THUMB_IP, LandmarkID.THUMB_MCP, LandmarkID.THUMB_CMC),
        "index": (LandmarkID.INDEX_TIP, LandmarkID.INDEX_DIP, LandmarkID.INDEX_PIP, LandmarkID.INDEX_MCP),
        "middle": (LandmarkID.MIDDLE_TIP, LandmarkID.MIDDLE_DIP, LandmarkID.MIDDLE_PIP, LandmarkID.MIDDLE_MCP),
        "ring": (LandmarkID.RING_TIP, LandmarkID.RING_DIP, LandmarkID.RING_PIP, LandmarkID.RING_MCP),
        "pinky": (LandmarkID.PINKY_TIP, LandmarkID.PINKY_DIP, LandmarkID.PINKY_PIP, LandmarkID.PINKY_MCP),
    }

    def __init__(self):
        # Smoothing buffer untuk stabilisasi thumb
        self._thumb_history = []
        self._thumb_history_size = 5

    @staticmethod
    def _distance(p1, p2):
        """Menghitung jarak Euclidean antara dua titik (id, x, y)."""
        return math.sqrt((p1[1] - p2[1]) ** 2 + (p1[2] - p2[2]) ** 2)

    @staticmethod
    def _get_point(landmarks, idx):
        """Mengambil titik landmark berdasarkan ID."""
        for lm in landmarks:
            if lm[0] == idx:
                return lm
        return None

    @staticmethod
    def _angle_between(p1, p2, p3):
        """
        Menghitung sudut (derajat) di titik p2, dibentuk oleh p1-p2-p3.
        Semakin kecil sudut = semakin tertekuk.
        """
        v1 = (p1[1] - p2[1], p1[2] - p2[2])
        v2 = (p3[1] - p2[1], p3[2] - p2[2])

        dot = v1[0] * v2[0] + v1[1] * v2[1]
        mag1 = math.sqrt(v1[0] ** 2 + v1[1] ** 2)
        mag2 = math.sqrt(v2[0] ** 2 + v2[1] ** 2)

        if mag1 == 0 or mag2 == 0:
            return 180.0

        cos_angle = max(-1.0, min(1.0, dot / (mag1 * mag2)))
        return math.degrees(math.acos(cos_angle))

    def _is_thumb_open(self, landmarks):
        """
        Deteksi ibu jari terbuka menggunakan multi-metric approach:
        1. Sudut sendi MCP (CMC-MCP-IP) — jari lurus = sudut besar
        2. Sudut sendi IP (MCP-IP-TIP) — jari lurus = sudut besar
        3. Jarak TIP ke palm center vs jarak MCP ke palm center
           (thumb terbuka = TIP jauh dari palm)

        Kombinasi metrik ini jauh lebih robust daripada hanya
        perbandingan horizontal.
        """
        thumb_cmc = self._get_point(landmarks, LandmarkID.THUMB_CMC)
        thumb_mcp = self._get_point(landmarks, LandmarkID.THUMB_MCP)
        thumb_ip = self._get_point(landmarks, LandmarkID.THUMB_IP)
        thumb_tip = self._get_point(landmarks, LandmarkID.THUMB_TIP)
        index_mcp = self._get_point(landmarks, LandmarkID.INDEX_MCP)
        middle_mcp = self._get_point(landmarks, LandmarkID.MIDDLE_MCP)
        ring_mcp = self._get_point(landmarks, LandmarkID.RING_MCP)
        pinky_mcp = self._get_point(landmarks, LandmarkID.PINKY_MCP)
        wrist = self._get_point(landmarks, LandmarkID.WRIST)

        if not all([thumb_cmc, thumb_mcp, thumb_ip, thumb_tip,
                    index_mcp, middle_mcp, wrist]):
            return False

        # --- Metric 1: Sudut sendi ibu jari ---
        # Sudut di MCP (CMC → MCP → IP)
        angle_mcp = self._angle_between(thumb_cmc, thumb_mcp, thumb_ip)
        # Sudut di IP (MCP → IP → TIP)
        angle_ip = self._angle_between(thumb_mcp, thumb_ip, thumb_tip)

        # Thumb terbuka: kedua sudut relatif lurus (> threshold)
        # Thumb tertekuk (mengepal): sudut kecil
        angle_score = (angle_mcp + angle_ip) / 2.0

        # --- Metric 2: Jarak TIP ke palm center ---
        # Palm center = rata-rata posisi MCP jari-jari
        palm_points = [p for p in [index_mcp, middle_mcp, ring_mcp, pinky_mcp, wrist] if p]
        palm_cx = sum(p[1] for p in palm_points) / len(palm_points)
        palm_cy = sum(p[2] for p in palm_points) / len(palm_points)

        # Jarak thumb tip ke palm center
        tip_to_palm = math.sqrt(
            (thumb_tip[1] - palm_cx) ** 2 + (thumb_tip[2] - palm_cy) ** 2
        )
        # Jarak thumb mcp ke palm center (sebagai referensi skala)
        mcp_to_palm = math.sqrt(
            (thumb_mcp[1] - palm_cx) ** 2 + (thumb_mcp[2] - palm_cy) ** 2
        )

        # Rasio: thumb terbuka = tip jauh dari palm relatif terhadap mcp
        distance_ratio = tip_to_palm / max(mcp_to_palm, 1.0)

        # --- Metric 3: Jarak TIP ke INDEX_MCP ---
        # Saat mengepal, thumb tip biasanya dekat dengan index MCP
        tip_to_index = self._distance(thumb_tip, index_mcp)
        # Normalisasi dengan jarak wrist ke middle_mcp (ukuran tangan)
        hand_size = self._distance(wrist, middle_mcp)
        normalized_tip_index = tip_to_index / max(hand_size, 1.0)

        # --- Keputusan gabungan ---
        # Thumb OPEN jika:
        #   - Sudut rata-rata cukup lurus (> 140°) DAN jarak ratio bagus
        #   - ATAU sudut sangat lurus (> 155°) saja sudah cukup
        #   - ATAU distance ratio sangat tinggi (> 1.6) = jelas terbuka
        is_open = False

        if angle_score > 155:
            # Sudut sangat lurus — pasti terbuka
            is_open = True
        elif angle_score > 135 and distance_ratio > 1.3:
            # Sudut cukup lurus + tip cukup jauh dari palm
            is_open = True
        elif angle_score > 125 and distance_ratio > 1.5 and normalized_tip_index > 0.5:
            # Sudut agak lurus + tip jauh + jauh dari index
            is_open = True

        # Override: jika thumb tip sangat dekat dengan palm (mengepal ketat)
        if distance_ratio < 1.0 and angle_score < 145:
            is_open = False

        return is_open

    def get_finger_states(self, landmarks):
        """
        Menentukan state setiap jari (UP atau DOWN).

        Untuk jari telunjuk, tengah, manis, dan kelingking:
          - Jari dianggap UP jika TIP lebih tinggi (y lebih kecil) daripada PIP.

        Untuk ibu jari:
          - Menggunakan multi-metric approach (sudut + jarak) dengan smoothing.

        Args:
            landmarks: List of (id, x, y) tuples untuk satu tangan.

        Returns:
            Dict dengan key nama jari dan value boolean (True = UP, False = DOWN).
        """
        if not landmarks or len(landmarks) < 21:
            return {
                "thumb": False,
                "index": False,
                "middle": False,
                "ring": False,
                "pinky": False,
            }

        states = {}

        # ── Ibu jari: multi-metric + smoothing ──
        thumb_raw = self._is_thumb_open(landmarks)

        # Smoothing: gunakan majority vote dari beberapa frame terakhir
        self._thumb_history.append(thumb_raw)
        if len(self._thumb_history) > self._thumb_history_size:
            self._thumb_history = self._thumb_history[-self._thumb_history_size:]

        # Majority vote: thumb dianggap UP jika mayoritas frame terakhir = UP
        thumb_votes = sum(1 for v in self._thumb_history if v)
        states["thumb"] = thumb_votes > (len(self._thumb_history) // 2)

        # ── Jari lainnya: perbandingan vertikal TIP vs PIP ──
        for finger_name in ["index", "middle", "ring", "pinky"]:
            tip_id, _, pip_id, _ = self.FINGER_LANDMARKS[finger_name]
            tip = self._get_point(landmarks, tip_id)
            pip_point = self._get_point(landmarks, pip_id)

            if tip and pip_point:
                states[finger_name] = tip[2] < pip_point[2]
            else:
                states[finger_name] = False

        return states

    def get_finger_count(self, landmarks):
        """Menghitung jumlah jari yang terbuka."""
        states = self.get_finger_states(landmarks)
        return sum(1 for v in states.values() if v)

    def get_hand_center(self, landmarks):
        """Menghitung titik tengah telapak tangan."""
        if not landmarks:
            return None
        x_avg = sum(lm[1] for lm in landmarks) / len(landmarks)
        y_avg = sum(lm[2] for lm in landmarks) / len(landmarks)
        return (int(x_avg), int(y_avg))
