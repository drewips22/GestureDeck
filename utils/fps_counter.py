"""
GestureDeck AI - FPS Counter Utility
Menghitung dan menampilkan FPS secara akurat.
"""

import time


class FPSCounter:
    """Menghitung frame rate secara akurat menggunakan sliding window."""

    def __init__(self, window_size=30):
        """
        Args:
            window_size: Jumlah frame untuk menghitung rata-rata FPS.
        """
        self.window_size = window_size
        self._timestamps = []
        self._fps = 0.0

    def tick(self):
        """Dipanggil setiap frame untuk mencatat timestamp."""
        now = time.time()
        self._timestamps.append(now)

        # Hanya simpan timestamps dalam window
        if len(self._timestamps) > self.window_size:
            self._timestamps = self._timestamps[-self.window_size:]

        # Hitung FPS
        if len(self._timestamps) >= 2:
            elapsed = self._timestamps[-1] - self._timestamps[0]
            if elapsed > 0:
                self._fps = (len(self._timestamps) - 1) / elapsed

    def get_fps(self):
        """Mengembalikan FPS saat ini."""
        return round(self._fps, 1)
