"""
GestureDeck AI - Hand Detector Module
Menggunakan MediaPipe Hands (Tasks API) untuk mendeteksi dan melacak landmark tangan secara realtime.
"""

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import numpy as np


class HandDetector:
    """Wrapper untuk MediaPipe Hands (Tasks API) yang mendeteksi dan mengembalikan landmark tangan."""

    def __init__(self, max_hands=1, detection_confidence=0.7, tracking_confidence=0.6, model_path="models/hand_landmarker.task"):
        """
        Inisialisasi Hand Detector.

        Args:
            max_hands: Jumlah maksimum tangan yang dideteksi.
            detection_confidence: Threshold confidence untuk deteksi awal.
            tracking_confidence: Threshold confidence untuk tracking frame-to-frame.
            model_path: Path ke file model MediaPipe.
        """
        import os
        # Resolve path absolut
        if not os.path.isabs(model_path):
            model_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), model_path)
        # Baca model sebagai buffer untuk menghindari bug path MediaPipe di Windows
        with open(model_path, "rb") as f:
            model_data = f.read()
        base_options = python.BaseOptions(model_asset_buffer=model_data)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=detection_confidence,
            min_hand_presence_confidence=tracking_confidence,
            min_tracking_confidence=tracking_confidence
        )

        self.detector = vision.HandLandmarker.create_from_options(options)

    def detect(self, frame, timestamp_ms):
        """
        Mendeteksi tangan pada frame yang diberikan.

        Args:
            frame: Frame BGR dari OpenCV.
            timestamp_ms: Timestamp frame dalam milidetik.

        Returns:
            results: Objek hasil deteksi MediaPipe.
        """
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        
        # Proses deteksi
        detection_result = self.detector.detect_for_video(mp_image, int(timestamp_ms))
        return detection_result

    def get_landmarks(self, results, frame_shape):
        """
        Mengekstrak koordinat landmark dari hasil deteksi.

        Args:
            results: Objek hasil dari self.detect().
            frame_shape: Tuple (height, width, channels) dari frame.

        Returns:
            List of hand landmarks. Setiap hand adalah list of (id, x, y) tuples.
            Koordinat x, y sudah dikonversi ke pixel.
        """
        all_hands = []

        if results and results.hand_landmarks:
            h, w, _ = frame_shape
            for hand_landmarks in results.hand_landmarks:
                hand = []
                for idx, lm in enumerate(hand_landmarks):
                    px, py = int(lm.x * w), int(lm.y * h)
                    hand.append((idx, px, py))
                all_hands.append(hand)

        return all_hands

    def draw_landmarks(self, frame, results):
        """
        Menggambar skeleton tangan pada frame menggunakan OpenCV.

        Args:
            frame: Frame BGR dari OpenCV.
            results: Objek hasil dari self.detect().

        Returns:
            frame: Frame yang sudah digambar landmark-nya.
        """
        if results and results.hand_landmarks:
            h, w, _ = frame.shape
            
            # Connections (dari MediaPipe docs)
            CONNECTIONS = [
                (0, 1), (1, 2), (2, 3), (3, 4),  # Thumb
                (0, 5), (5, 6), (6, 7), (7, 8),  # Index
                (5, 9), (9, 10), (10, 11), (11, 12),  # Middle
                (9, 13), (13, 14), (14, 15), (15, 16),  # Ring
                (13, 17), (0, 17), (17, 18), (18, 19), (19, 20)  # Pinky
            ]

            for hand_landmarks in results.hand_landmarks:
                # Convert landmarks to pixel coordinates
                points = []
                for landmark in hand_landmarks:
                    px, py = int(landmark.x * w), int(landmark.y * h)
                    points.append((px, py))

                # Draw connections
                for connection in CONNECTIONS:
                    start_idx = connection[0]
                    end_idx = connection[1]
                    if start_idx < len(points) and end_idx < len(points):
                        cv2.line(frame, points[start_idx], points[end_idx], (255, 255, 255), 2)

                # Draw landmarks
                for point in points:
                    cv2.circle(frame, point, 5, (0, 0, 255), -1)
                    cv2.circle(frame, point, 3, (0, 255, 255), -1)

        return frame

    def release(self):
        """Membersihkan resource MediaPipe."""
        if hasattr(self, 'detector'):
            self.detector.close()
