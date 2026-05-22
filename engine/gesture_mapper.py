"""
GestureDeck AI - Gesture Mapper Module
Memuat konfigurasi mapping gesture → aksi dari file JSON.
Mendukung update real-time dan penyimpanan kembali ke disk.
"""

import json
import os
import threading


class GestureMapper:
    """Memuat dan menyediakan mapping antara gesture dan aksi."""

    # Katalog aksi yang tersedia per action_type, untuk ditampilkan di UI
    ACTION_CATALOG = {
        "obs": {
            "label": "OBS Studio",
            "actions": {
                "switch_scene": {
                    "label": "Switch Scene",
                    "params": {"scene_name": {"type": "text", "label": "Scene Name", "default": "Scene 1"}},
                },
                "toggle_mic": {
                    "label": "Toggle Mic Mute",
                    "params": {"source_name": {"type": "text", "label": "Audio Source", "default": "Mic/Aux"}},
                },
                "start_recording": {"label": "Start Recording", "params": {}},
                "stop_recording": {"label": "Stop Recording", "params": {}},
            },
        },
        "macro": {
            "label": "Keyboard Macro",
            "actions": {
                "press_key": {
                    "label": "Press Key",
                    "params": {"key": {"type": "text", "label": "Key (e.g. f1, ctrl+c)", "default": "f1"}},
                },
                "press_hotkey": {
                    "label": "Press Hotkey Combo",
                    "params": {"hotkey": {"type": "text", "label": "Hotkey (e.g. ctrl+shift+f1)", "default": "ctrl+alt+t"}},
                },
            },
        },
        "soundboard": {
            "label": "Soundboard",
            "actions": {
                "play_sound": {
                    "label": "Play Sound",
                    "params": {"sound": {"type": "text", "label": "Sound File", "default": "applause.wav"}},
                },
                "stop_all": {"label": "Stop All Sounds", "params": {}},
            },
        },
        "system": {
            "label": "System Control",
            "actions": {
                "volume_up": {
                    "label": "Volume Up",
                    "params": {"step": {"type": "text", "label": "Step (1-50)", "default": "10"}},
                },
                "volume_down": {
                    "label": "Volume Down",
                    "params": {"step": {"type": "text", "label": "Step (1-50)", "default": "10"}},
                },
                "volume_mute": {"label": "Toggle Mute", "params": {}},
                "media_play_pause": {"label": "Play/Pause Media", "params": {}},
                "media_next": {"label": "Next Track", "params": {}},
                "media_prev": {"label": "Previous Track", "params": {}},
                "media_stop": {"label": "Stop Media", "params": {}},
                "brightness_up": {
                    "label": "Brightness Up",
                    "params": {"step": {"type": "text", "label": "Step (1-50)", "default": "10"}},
                },
                "brightness_down": {
                    "label": "Brightness Down",
                    "params": {"step": {"type": "text", "label": "Step (1-50)", "default": "10"}},
                },
                "screenshot": {"label": "Screenshot", "params": {}},
                "lock_screen": {"label": "Lock Screen", "params": {}},
            },
        },
        "disabled": {
            "label": "Disabled",
            "actions": {},
        },
    }

    def __init__(self, config_path=None):
        """
        Args:
            config_path: Path ke file gestures.json.
        """
        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)), "config", "gestures.json"
            )

        self.config_path = config_path
        self.gestures = {}
        self.settings = {}
        self._lock = threading.Lock()
        self._load_config()

    def _load_config(self):
        """Memuat konfigurasi dari file JSON."""
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                config = json.load(f)
                self.gestures = config.get("gestures", {})
                self.settings = config.get("settings", {})
                print(f"[GestureMapper] Loaded {len(self.gestures)} gesture mappings.")
        except FileNotFoundError:
            print(f"[GestureMapper] Config file not found: {self.config_path}")
        except json.JSONDecodeError as e:
            print(f"[GestureMapper] Error parsing config: {e}")

    def get_action(self, gesture_name):
        """
        Mendapatkan aksi untuk gesture tertentu.

        Args:
            gesture_name: Nama gesture (e.g., "PEACE").

        Returns:
            Dict aksi jika ditemukan dan enabled, None jika tidak ada atau dinonaktifkan.
        """
        with self._lock:
            config = self.gestures.get(gesture_name)
        if not config:
            return None
        # Cek field enabled
        if not config.get("enabled", True):
            return None
        return config

    def get_all_gestures(self):
        """Mengembalikan semua gesture yang terdaftar (termasuk yang disabled)."""
        with self._lock:
            return dict(self.gestures)

    def get_setting(self, key, default=None):
        """Mendapatkan pengaturan tertentu."""
        return self.settings.get(key, default)

    def update_gesture(self, gesture_name, data):
        """
        Update konfigurasi gesture tertentu di memory.

        Args:
            gesture_name: Nama gesture (e.g., "PEACE").
            data: Dict dengan field yang ingin diupdate.

        Returns:
            bool: True jika berhasil.
        """
        with self._lock:
            if gesture_name not in self.gestures:
                return False
            # Allowed fields yang bisa diupdate dari UI
            allowed = {"enabled", "action_type", "action", "params", "description", "cooldown_ms"}
            for key, value in data.items():
                if key in allowed:
                    self.gestures[gesture_name][key] = value
            return True

    def toggle_gesture(self, gesture_name):
        """
        Toggle enabled/disabled untuk gesture tertentu.

        Returns:
            bool: State enabled yang baru, atau None jika gesture tidak ditemukan.
        """
        with self._lock:
            if gesture_name not in self.gestures:
                return None
            current = self.gestures[gesture_name].get("enabled", True)
            self.gestures[gesture_name]["enabled"] = not current
            return not current

    def save_config(self):
        """Menyimpan state saat ini ke file JSON."""
        try:
            with self._lock:
                config = {
                    "gestures": self.gestures,
                    "settings": self.settings,
                }
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            print(f"[GestureMapper] Config saved to {self.config_path}")
            return True
        except Exception as e:
            print(f"[GestureMapper] Error saving config: {e}")
            return False

    def get_action_catalog(self):
        """Kembalikan katalog semua tipe aksi dan aksi yang tersedia."""
        return self.ACTION_CATALOG

    def reload(self):
        """Memuat ulang konfigurasi dari file."""
        self._load_config()
