"""
GestureDeck AI - Face Detector Module
Menggunakan MediaPipe Face Mesh untuk deteksi ekspresi wajah secara realtime.
Mendukung deteksi: senyum, kedip mata, buka mulut, angkat alis.
"""

import cv2
import numpy as np
import mediapipe as mp


class FaceDetector:
    """Deteksi ekspresi wajah menggunakan MediaPipe Face Mesh."""

    # Landmark indices untuk fitur wajah
    # Bibir
    UPPER_LIP = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291]
    LOWER_LIP = [146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 61]
    UPPER_LIP_TOP = [13]
    LOWER_LIP_BOTTOM = [14]

    # Mata kiri
    LEFT_EYE_TOP = [159]
    LEFT_EYE_BOTTOM = [145]
    LEFT_EYE_LEFT = [33]
    LEFT_EYE_RIGHT = [133]

    # Mata kanan
    RIGHT_EYE_TOP = [386]
    RIGHT_EYE_BOTTOM = [374]
    RIGHT_EYE_LEFT = [362]
    RIGHT_EYE_RIGHT = [263]

    # Alis
    LEFT_EYEBROW = [70, 63, 105, 66, 107]
    RIGHT_EYEBROW = [336, 296, 334, 293, 300]
    LEFT_EYE_CENTER = [159]
    RIGHT_EYE_CENTER = [386]

    # Mouth corners untuk senyum
    MOUTH_LEFT = [61]
    MOUTH_RIGHT = [291]
    NOSE_TIP = [1]

    def __init__(self, min_detection_confidence=0.7, min_tracking_confidence=0.5):
        """
        Args:
            min_detection_confidence: Threshold confidence deteksi.
            min_tracking_confidence: Threshold confidence tracking.
        """
        self.enabled = True
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self.mp_drawing = mp.solutions.drawing_utils

        # Thresholds
        self.smile_threshold = 0.035
        self.blink_threshold = 0.2
        self.mouth_open_threshold = 0.06
        self.eyebrow_raise_threshold = 0.03

        # State tracking
        self._last_expression = "NONE"
        self._expression_counter = 0
        self._confirmed_expression = "NONE"
        self.hold_frames = 5

        print("[FaceDetector] Initialized with MediaPipe Face Mesh")

    def detect(self, frame):
        """
        Mendeteksi wajah dan landmark pada frame.

        Args:
            frame: Frame BGR dari OpenCV.

        Returns:
            results: Objek hasil deteksi MediaPipe, atau None.
        """
        if not self.enabled:
            return None

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb_frame.flags.writeable = False
        results = self.face_mesh.process(rgb_frame)
        rgb_frame.flags.writeable = True

        return results

    def get_expression(self, results, frame_shape=None):
        """
        Menganalisis ekspresi wajah dari landmark.

        Args:
            results: Hasil dari self.detect().
            frame_shape: Tuple (h, w, c) dari frame.

        Returns:
            Dict dengan expression info.
        """
        if not results or not results.multi_face_landmarks:
            return {
                "expression": "NONE",
                "confidence": 0.0,
                "confirmed": False,
                "details": {},
            }

        face_landmarks = results.multi_face_landmarks[0]
        landmarks = face_landmarks.landmark

        # Hitung metrik ekspresi
        ear_left = self._eye_aspect_ratio(landmarks, "left")
        ear_right = self._eye_aspect_ratio(landmarks, "right")
        mar = self._mouth_aspect_ratio(landmarks)
        smile_ratio = self._smile_ratio(landmarks)
        eyebrow_dist = self._eyebrow_distance(landmarks)

        details = {
            "ear_left": round(ear_left, 3),
            "ear_right": round(ear_right, 3),
            "mar": round(mar, 3),
            "smile": round(smile_ratio, 3),
            "eyebrow": round(eyebrow_dist, 3),
        }

        # Klasifikasi ekspresi
        expression = "NONE"
        confidence = 0.0

        # Kedip mata (kedua mata tertutup)
        if ear_left < self.blink_threshold and ear_right < self.blink_threshold:
            expression = "BLINK"
            confidence = 0.85

        # Kedip mata kiri saja (wink)
        elif ear_left < self.blink_threshold and ear_right >= self.blink_threshold:
            expression = "WINK_LEFT"
            confidence = 0.80

        # Kedip mata kanan saja (wink)
        elif ear_right < self.blink_threshold and ear_left >= self.blink_threshold:
            expression = "WINK_RIGHT"
            confidence = 0.80

        # Buka mulut lebar
        elif mar > self.mouth_open_threshold:
            expression = "MOUTH_OPEN"
            confidence = 0.88

        # Senyum
        elif smile_ratio > self.smile_threshold:
            expression = "SMILE"
            confidence = 0.82

        # Angkat alis
        elif eyebrow_dist > self.eyebrow_raise_threshold:
            expression = "EYEBROW_RAISE"
            confidence = 0.78

        # Stabilisasi
        confirmed = self._stabilize(expression)

        return {
            "expression": expression,
            "confidence": confidence,
            "confirmed": confirmed,
            "details": details,
        }

    def _eye_aspect_ratio(self, landmarks, side):
        """Menghitung Eye Aspect Ratio (EAR) untuk deteksi kedip."""
        if side == "left":
            top = landmarks[self.LEFT_EYE_TOP[0]]
            bottom = landmarks[self.LEFT_EYE_BOTTOM[0]]
            left = landmarks[self.LEFT_EYE_LEFT[0]]
            right = landmarks[self.LEFT_EYE_RIGHT[0]]
        else:
            top = landmarks[self.RIGHT_EYE_TOP[0]]
            bottom = landmarks[self.RIGHT_EYE_BOTTOM[0]]
            left = landmarks[self.RIGHT_EYE_LEFT[0]]
            right = landmarks[self.RIGHT_EYE_RIGHT[0]]

        # Jarak vertikal
        vertical = self._distance_2d(top, bottom)
        # Jarak horizontal
        horizontal = self._distance_2d(left, right)

        if horizontal == 0:
            return 0.3  # Default open

        return vertical / horizontal

    def _mouth_aspect_ratio(self, landmarks):
        """Menghitung Mouth Aspect Ratio (MAR)."""
        top = landmarks[self.UPPER_LIP_TOP[0]]
        bottom = landmarks[self.LOWER_LIP_BOTTOM[0]]
        left = landmarks[self.MOUTH_LEFT[0]]
        right = landmarks[self.MOUTH_RIGHT[0]]

        vertical = self._distance_2d(top, bottom)
        horizontal = self._distance_2d(left, right)

        if horizontal == 0:
            return 0.0

        return vertical / horizontal

    def _smile_ratio(self, landmarks):
        """Menghitung rasio senyum berdasarkan posisi sudut mulut."""
        mouth_left = landmarks[self.MOUTH_LEFT[0]]
        mouth_right = landmarks[self.MOUTH_RIGHT[0]]
        nose_tip = landmarks[self.NOSE_TIP[0]]

        # Jarak horizontal mulut
        mouth_width = self._distance_2d(mouth_left, mouth_right)

        # Rata-rata y sudut mulut vs nose tip
        mouth_center_y = (mouth_left.y + mouth_right.y) / 2
        nose_y = nose_tip.y

        # Senyum = sudut mulut naik (y lebih kecil relatif terhadap nose)
        smile_metric = nose_y - mouth_center_y

        return smile_metric

    def _eyebrow_distance(self, landmarks):
        """Menghitung jarak alis dari mata (untuk deteksi angkat alis)."""
        # Rata-rata jarak alis kiri dari mata kiri
        left_brow_y = np.mean([landmarks[i].y for i in self.LEFT_EYEBROW])
        left_eye_y = landmarks[self.LEFT_EYE_CENTER[0]].y

        right_brow_y = np.mean([landmarks[i].y for i in self.RIGHT_EYEBROW])
        right_eye_y = landmarks[self.RIGHT_EYE_CENTER[0]].y

        left_dist = left_eye_y - left_brow_y
        right_dist = right_eye_y - right_brow_y

        return (left_dist + right_dist) / 2

    @staticmethod
    def _distance_2d(p1, p2):
        """Jarak Euclidean 2D antara dua landmark."""
        return ((p1.x - p2.x) ** 2 + (p1.y - p2.y) ** 2) ** 0.5

    def _stabilize(self, expression):
        """Stabilisasi ekspresi: harus konsisten beberapa frame."""
        if expression == self._last_expression:
            self._expression_counter += 1
        else:
            self._last_expression = expression
            self._expression_counter = 1

        if (
            self._expression_counter >= self.hold_frames
            and expression != "NONE"
            and expression != self._confirmed_expression
        ):
            self._confirmed_expression = expression
            return True

        if expression == "NONE" and self._expression_counter >= self.hold_frames:
            self._confirmed_expression = "NONE"

        return False

    def draw_landmarks(self, frame, results):
        """Menggambar face mesh pada frame (opsional, untuk debug)."""
        if results and results.multi_face_landmarks:
            for face_landmarks in results.multi_face_landmarks:
                self.mp_drawing.draw_landmarks(
                    frame,
                    face_landmarks,
                    self.mp_face_mesh.FACEMESH_CONTOURS,
                    landmark_drawing_spec=None,
                    connection_drawing_spec=self.mp_drawing.DrawingSpec(
                        color=(0, 255, 200), thickness=1, circle_radius=0
                    ),
                )
        return frame

    def get_confirmed_expression(self):
        """Mengembalikan ekspresi terakhir yang terkonfirmasi."""
        return self._confirmed_expression

    def release(self):
        """Membersihkan resource."""
        if self.face_mesh:
            self.face_mesh.close()
        print("[FaceDetector] Released")
