"""
GestureDeck AI - Gesture Classifier Module
Mengklasifikasikan gesture berdasarkan state jari menggunakan pendekatan rule-based.
"""

import time


class GestureClassifier:
    """
    Rule-based gesture classifier.
    Menerima finger states dari LandmarkProcessor dan mengembalikan nama gesture.
    """

    def __init__(self, hold_frames=8, confidence_threshold=0.75):
        """
        Args:
            hold_frames: Jumlah frame berturut-turut gesture harus terdeteksi
                         sebelum dianggap valid (mengurangi false positive).
            confidence_threshold: Threshold minimum confidence.
        """
        self.hold_frames = hold_frames
        self.confidence_threshold = confidence_threshold

        # Tracking state untuk stabilisasi
        self._current_gesture = "NONE"
        self._gesture_counter = 0
        self._confirmed_gesture = "NONE"
        self._last_confirmed_time = 0

    def classify(self, finger_states):
        """
        Mengklasifikasikan gesture berdasarkan state jari.

        Args:
            finger_states: Dict {"thumb": bool, "index": bool, ...} dari LandmarkProcessor.

        Returns:
            Dict {"gesture": str, "confidence": float, "confirmed": bool}
        """
        if not finger_states:
            return {"gesture": "NONE", "confidence": 0.0, "confirmed": False}

        thumb = finger_states.get("thumb", False)
        index = finger_states.get("index", False)
        middle = finger_states.get("middle", False)
        ring = finger_states.get("ring", False)
        pinky = finger_states.get("pinky", False)

        gesture = "NONE"
        confidence = 0.0

        # ✌️ PEACE — hanya index dan middle yang naik
        if index and middle and not ring and not pinky:
            gesture = "PEACE"
            confidence = 0.95 if not thumb else 0.85

        # 👍 THUMBS UP — hanya thumb yang naik
        elif thumb and not index and not middle and not ring and not pinky:
            gesture = "THUMBS_UP"
            confidence = 0.90

        # ☝️ ONE FINGER — hanya index yang naik
        elif index and not middle and not ring and not pinky and not thumb:
            gesture = "ONE_FINGER"
            confidence = 0.92

        # 👋 WAVE / OPEN HAND — semua jari terbuka
        elif thumb and index and middle and ring and pinky:
            gesture = "WAVE"
            confidence = 0.93

        # ✊ FIST — semua jari tertutup
        elif not thumb and not index and not middle and not ring and not pinky:
            gesture = "FIST"
            confidence = 0.88

        # 🤟 ROCK — thumb, index, pinky naik (rock sign)
        elif thumb and index and not middle and not ring and pinky:
            gesture = "ROCK"
            confidence = 0.87

        # 🤙 CALL ME — thumb dan pinky naik
        elif thumb and not index and not middle and not ring and pinky:
            gesture = "CALL_ME"
            confidence = 0.86

        # Stabilisasi: gesture harus bertahan beberapa frame sebelum dikonfirmasi
        confirmed = self._stabilize(gesture)

        return {
            "gesture": gesture,
            "confidence": confidence if gesture != "NONE" else 0.0,
            "confirmed": confirmed,
        }

    def _stabilize(self, gesture):
        """
        Stabilisasi gesture: hanya mengonfirmasi gesture jika terdeteksi
        secara konsisten selama beberapa frame berturut-turut.

        Returns:
            bool: True jika gesture baru saja dikonfirmasi (transisi).
        """
        if gesture == self._current_gesture:
            self._gesture_counter += 1
        else:
            self._current_gesture = gesture
            self._gesture_counter = 1

        # Konfirmasi jika sudah melewati threshold frame
        if (
            self._gesture_counter >= self.hold_frames
            and gesture != "NONE"
            and gesture != self._confirmed_gesture
        ):
            self._confirmed_gesture = gesture
            self._last_confirmed_time = time.time()
            return True

        # Reset confirmed gesture jika sudah berubah ke NONE
        if gesture == "NONE" and self._gesture_counter >= self.hold_frames:
            self._confirmed_gesture = "NONE"

        return False

    def get_current_gesture(self):
        """Mengembalikan gesture yang sedang terdeteksi (belum tentu terkonfirmasi)."""
        return self._current_gesture

    def get_confirmed_gesture(self):
        """Mengembalikan gesture terakhir yang sudah terkonfirmasi."""
        return self._confirmed_gesture

    def reset(self):
        """Reset state classifier."""
        self._current_gesture = "NONE"
        self._gesture_counter = 0
        self._confirmed_gesture = "NONE"
