"""
GestureDeck AI - Soundboard
Menggunakan pygame.mixer untuk memutar efek suara secara realtime.
Mendukung multiple sound channels dan volume control.
"""

import os
import threading

import pygame


class Soundboard:
    """Soundboard untuk memutar efek suara berdasarkan gesture."""

    SOUNDS_DIR = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "frontend", "static", "sounds"
    )

    def __init__(self):
        self.initialized = False
        self.volume = 0.7
        self._channels = {}
        self._lock = threading.Lock()
        self._init_mixer()

    def _init_mixer(self):
        """Inisialisasi pygame mixer."""
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(8)
            self.initialized = True
            print("[Soundboard] Initialized successfully")
        except Exception as e:
            self.initialized = False
            print(f"[Soundboard] Failed to initialize: {e}")

    def execute(self, action_name, params):
        """
        Menjalankan aksi soundboard.

        Args:
            action_name: Nama aksi (play_sound, stop_all, set_volume).
            params: Parameter aksi.
        """
        if action_name == "play_sound":
            sound_file = params.get("sound", "")
            self.play_sound(sound_file)
        elif action_name == "stop_all":
            self.stop_all()
        elif action_name == "set_volume":
            vol = params.get("volume", 0.7)
            self.set_volume(float(vol))
        else:
            print(f"[Soundboard] Unknown action: {action_name}")

    def play_sound(self, sound_file):
        """
        Memutar file audio.

        Args:
            sound_file: Nama file audio (relatif terhadap sounds directory).
        """
        if not self.initialized:
            print("[Soundboard] Not initialized, cannot play sound")
            return

        filepath = os.path.join(self.SOUNDS_DIR, sound_file)

        if not os.path.exists(filepath):
            print(f"[Soundboard] Sound file not found: {filepath}")
            return

        try:
            with self._lock:
                sound = pygame.mixer.Sound(filepath)
                sound.set_volume(self.volume)
                channel = sound.play()
                if channel:
                    self._channels[sound_file] = channel
                    print(f"[Soundboard] Playing: {sound_file}")
                else:
                    print(f"[Soundboard] No available channel for: {sound_file}")
        except Exception as e:
            print(f"[Soundboard] Error playing {sound_file}: {e}")

    def stop_sound(self, sound_file):
        """Menghentikan sound tertentu."""
        with self._lock:
            channel = self._channels.get(sound_file)
            if channel and channel.get_busy():
                channel.stop()
                print(f"[Soundboard] Stopped: {sound_file}")

    def stop_all(self):
        """Menghentikan semua audio yang sedang diputar."""
        if self.initialized:
            pygame.mixer.stop()
            with self._lock:
                self._channels.clear()
            print("[Soundboard] Stopped all sounds")

    def set_volume(self, volume):
        """
        Mengatur volume global soundboard.

        Args:
            volume: Float 0.0 - 1.0
        """
        self.volume = max(0.0, min(1.0, volume))
        print(f"[Soundboard] Volume set to: {self.volume:.0%}")

    def get_available_sounds(self):
        """Mengembalikan daftar file audio yang tersedia."""
        sounds = []
        if os.path.exists(self.SOUNDS_DIR):
            for f in os.listdir(self.SOUNDS_DIR):
                if f.lower().endswith(('.wav', '.ogg', '.mp3', '.flac')):
                    sounds.append(f)
        return sorted(sounds)

    def is_playing(self):
        """Cek apakah ada sound yang sedang diputar."""
        if self.initialized:
            return pygame.mixer.get_busy()
        return False

    def cleanup(self):
        """Membersihkan resource pygame mixer."""
        if self.initialized:
            pygame.mixer.quit()
            self.initialized = False
            print("[Soundboard] Cleaned up")
