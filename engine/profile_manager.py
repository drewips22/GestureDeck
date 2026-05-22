"""
GestureDeck AI - Profile Manager
Mengelola multiple profile konfigurasi gesture.
User bisa switch antar profile (Gaming, Streaming, Productivity, dll).
"""

import json
import os
import shutil
import threading


class ProfileManager:
    """Mengelola profile konfigurasi gesture."""

    PROFILES_DIR = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "config", "profiles"
    )
    GESTURES_PATH = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "config", "gestures.json"
    )

    def __init__(self):
        self._lock = threading.Lock()
        self._active_profile = "default"
        self._ensure_profiles_dir()
        self._ensure_default_profile()
        print(f"[ProfileManager] Initialized. Active: {self._active_profile}")

    def _ensure_profiles_dir(self):
        """Pastikan folder profiles ada."""
        os.makedirs(self.PROFILES_DIR, exist_ok=True)

    def _ensure_default_profile(self):
        """Buat profile default dari gestures.json jika belum ada."""
        default_path = os.path.join(self.PROFILES_DIR, "default.json")
        if not os.path.exists(default_path):
            if os.path.exists(self.GESTURES_PATH):
                shutil.copy2(self.GESTURES_PATH, default_path)
                print("[ProfileManager] Created default profile from gestures.json")

    def get_profiles(self):
        """Mengembalikan daftar semua profile yang tersedia."""
        profiles = []
        if os.path.exists(self.PROFILES_DIR):
            for f in os.listdir(self.PROFILES_DIR):
                if f.endswith(".json"):
                    name = f[:-5]  # Remove .json
                    profiles.append({
                        "name": name,
                        "active": name == self._active_profile,
                        "path": os.path.join(self.PROFILES_DIR, f),
                    })
        return profiles

    def get_active_profile(self):
        """Mengembalikan nama profile aktif."""
        return self._active_profile

    def switch_profile(self, profile_name):
        """
        Switch ke profile tertentu.
        Menyalin isi profile ke gestures.json aktif.

        Args:
            profile_name: Nama profile.

        Returns:
            Dict config dari profile, atau None jika gagal.
        """
        profile_path = os.path.join(self.PROFILES_DIR, f"{profile_name}.json")
        if not os.path.exists(profile_path):
            print(f"[ProfileManager] Profile not found: {profile_name}")
            return None

        with self._lock:
            try:
                # Simpan profile aktif saat ini dulu
                self._save_current_to_profile()

                # Load profile baru
                with open(profile_path, "r", encoding="utf-8") as f:
                    config = json.load(f)

                # Tulis ke gestures.json
                with open(self.GESTURES_PATH, "w", encoding="utf-8") as f:
                    json.dump(config, f, indent=2, ensure_ascii=False)

                self._active_profile = profile_name
                print(f"[ProfileManager] Switched to profile: {profile_name}")
                return config
            except Exception as e:
                print(f"[ProfileManager] Error switching profile: {e}")
                return None

    def create_profile(self, profile_name, base_profile=None):
        """
        Membuat profile baru.

        Args:
            profile_name: Nama profile baru.
            base_profile: Nama profile yang dijadikan template (opsional).

        Returns:
            bool: True jika berhasil.
        """
        profile_path = os.path.join(self.PROFILES_DIR, f"{profile_name}.json")
        if os.path.exists(profile_path):
            print(f"[ProfileManager] Profile already exists: {profile_name}")
            return False

        with self._lock:
            try:
                if base_profile:
                    base_path = os.path.join(self.PROFILES_DIR, f"{base_profile}.json")
                    if os.path.exists(base_path):
                        shutil.copy2(base_path, profile_path)
                    else:
                        shutil.copy2(self.GESTURES_PATH, profile_path)
                else:
                    shutil.copy2(self.GESTURES_PATH, profile_path)

                print(f"[ProfileManager] Created profile: {profile_name}")
                return True
            except Exception as e:
                print(f"[ProfileManager] Error creating profile: {e}")
                return False

    def delete_profile(self, profile_name):
        """
        Menghapus profile.

        Args:
            profile_name: Nama profile yang akan dihapus.

        Returns:
            bool: True jika berhasil.
        """
        if profile_name == "default":
            print("[ProfileManager] Cannot delete default profile")
            return False

        profile_path = os.path.join(self.PROFILES_DIR, f"{profile_name}.json")
        if not os.path.exists(profile_path):
            return False

        with self._lock:
            try:
                os.remove(profile_path)
                if self._active_profile == profile_name:
                    self._active_profile = "default"
                print(f"[ProfileManager] Deleted profile: {profile_name}")
                return True
            except Exception as e:
                print(f"[ProfileManager] Error deleting profile: {e}")
                return False

    def save_current_as(self, profile_name):
        """
        Simpan konfigurasi saat ini sebagai profile baru/overwrite.

        Args:
            profile_name: Nama profile.

        Returns:
            bool: True jika berhasil.
        """
        profile_path = os.path.join(self.PROFILES_DIR, f"{profile_name}.json")
        with self._lock:
            try:
                shutil.copy2(self.GESTURES_PATH, profile_path)
                self._active_profile = profile_name
                print(f"[ProfileManager] Saved current config as: {profile_name}")
                return True
            except Exception as e:
                print(f"[ProfileManager] Error saving profile: {e}")
                return False

    def _save_current_to_profile(self):
        """Simpan gestures.json saat ini ke profile aktif."""
        if self._active_profile:
            profile_path = os.path.join(
                self.PROFILES_DIR, f"{self._active_profile}.json"
            )
            try:
                if os.path.exists(self.GESTURES_PATH):
                    shutil.copy2(self.GESTURES_PATH, profile_path)
            except Exception as e:
                print(f"[ProfileManager] Error auto-saving profile: {e}")

    def rename_profile(self, old_name, new_name):
        """Rename profile."""
        if old_name == "default":
            return False

        old_path = os.path.join(self.PROFILES_DIR, f"{old_name}.json")
        new_path = os.path.join(self.PROFILES_DIR, f"{new_name}.json")

        if not os.path.exists(old_path) or os.path.exists(new_path):
            return False

        with self._lock:
            try:
                os.rename(old_path, new_path)
                if self._active_profile == old_name:
                    self._active_profile = new_name
                return True
            except Exception as e:
                print(f"[ProfileManager] Error renaming: {e}")
                return False
