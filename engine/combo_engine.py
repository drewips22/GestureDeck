"""
GestureDeck AI - Combo Engine
Mendeteksi gesture combos (urutan gesture dalam waktu tertentu).
Contoh: PEACE → FIST dalam 2 detik = aksi spesial.
"""

import time
import threading


class ComboEngine:
    """
    Mendeteksi urutan gesture (combos) dan trigger aksi khusus.
    Combo didefinisikan sebagai sequence gesture yang harus dilakukan
    dalam waktu tertentu secara berurutan.
    """

    def __init__(self, combos=None):
        """
        Args:
            combos: List of combo definitions. Setiap combo:
                {
                    "name": "combo_name",
                    "sequence": ["PEACE", "FIST"],
                    "timeout_ms": 2000,
                    "action_type": "macro",
                    "action": "press_hotkey",
                    "params": {"hotkey": "ctrl+shift+n"},
                    "description": "Open new window",
                    "enabled": True
                }
        """
        self.combos = combos or []
        self._gesture_history = []  # List of (gesture_name, timestamp)
        self._lock = threading.Lock()
        self._last_combo_time = 0
        self._cooldown_ms = 2000

        print(f"[ComboEngine] Initialized with {len(self.combos)} combos")

    def feed_gesture(self, gesture_name):
        """
        Feed gesture yang baru dikonfirmasi ke combo engine.

        Args:
            gesture_name: Nama gesture yang terkonfirmasi.

        Returns:
            Dict combo result jika combo terdeteksi, None jika tidak.
        """
        if not gesture_name or gesture_name == "NONE":
            return None

        now = time.time()

        # Cek cooldown
        if (now - self._last_combo_time) * 1000 < self._cooldown_ms:
            return None

        with self._lock:
            self._gesture_history.append((gesture_name, now))

            # Bersihkan history yang sudah expired (lebih dari 5 detik)
            self._gesture_history = [
                (g, t) for g, t in self._gesture_history
                if now - t < 5.0
            ]

            # Cek setiap combo
            for combo in self.combos:
                if not combo.get("enabled", True):
                    continue

                result = self._check_combo(combo, now)
                if result:
                    self._last_combo_time = now
                    self._gesture_history.clear()
                    return result

        return None

    def _check_combo(self, combo, now):
        """
        Cek apakah gesture history cocok dengan combo tertentu.

        Args:
            combo: Combo definition dict.
            now: Current timestamp.

        Returns:
            Dict result jika combo match, None jika tidak.
        """
        sequence = combo.get("sequence", [])
        timeout_ms = combo.get("timeout_ms", 2000)

        if len(sequence) < 2:
            return None

        if len(self._gesture_history) < len(sequence):
            return None

        # Cek dari belakang history
        recent = self._gesture_history[-len(sequence):]

        # Cek apakah sequence cocok
        for i, (gesture, _) in enumerate(recent):
            if gesture != sequence[i]:
                return None

        # Cek apakah dalam timeout
        time_span = (recent[-1][1] - recent[0][1]) * 1000
        if time_span > timeout_ms:
            return None

        return {
            "combo_name": combo["name"],
            "sequence": sequence,
            "action_type": combo.get("action_type", "macro"),
            "action": combo.get("action", ""),
            "params": combo.get("params", {}),
            "description": combo.get("description", combo["name"]),
            "time_span_ms": time_span,
        }

    def add_combo(self, combo):
        """Menambahkan combo baru."""
        with self._lock:
            self.combos.append(combo)
        print(f"[ComboEngine] Added combo: {combo['name']}")

    def remove_combo(self, combo_name):
        """Menghapus combo berdasarkan nama."""
        with self._lock:
            self.combos = [c for c in self.combos if c["name"] != combo_name]
        print(f"[ComboEngine] Removed combo: {combo_name}")

    def update_combo(self, combo_name, data):
        """Update combo tertentu."""
        with self._lock:
            for i, combo in enumerate(self.combos):
                if combo["name"] == combo_name:
                    self.combos[i].update(data)
                    return True
        return False

    def get_all_combos(self):
        """Mengembalikan semua combo yang terdaftar."""
        with self._lock:
            return list(self.combos)

    def set_combos(self, combos):
        """Set ulang semua combos."""
        with self._lock:
            self.combos = combos
        print(f"[ComboEngine] Updated: {len(combos)} combos loaded")

    def reset(self):
        """Reset gesture history."""
        with self._lock:
            self._gesture_history.clear()
