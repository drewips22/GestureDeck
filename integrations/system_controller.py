"""
GestureDeck AI - System Controller
Kontrol sistem OS: volume, media playback, brightness, dan lainnya.
Menggunakan platform-specific APIs (Windows via pycaw/comtypes, fallback ke pyautogui).
"""

import platform
import subprocess

import pyautogui


class SystemController:
    """Kontrol sistem operasi: volume, media, brightness."""

    def __init__(self):
        self.platform = platform.system()
        self._volume_interface = None
        self._init_volume()
        print(f"[SystemController] Initialized on {self.platform}")

    def _init_volume(self):
        """Inisialisasi volume control interface (Windows-specific)."""
        if self.platform == "Windows":
            try:
                from ctypes import cast, POINTER
                from comtypes import CLSCTX_ALL
                from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

                devices = AudioUtilities.GetSpeakers()
                interface = devices.Activate(
                    IAudioEndpointVolume._iid_, CLSCTX_ALL, None
                )
                self._volume_interface = cast(interface, POINTER(IAudioEndpointVolume))
                print("[SystemController] Volume control initialized (pycaw)")
            except ImportError:
                print("[SystemController] pycaw not available, using key-based volume control")
            except Exception as e:
                print(f"[SystemController] Volume init error: {e}")

    def execute(self, action_name, params):
        """
        Menjalankan aksi sistem.

        Args:
            action_name: Nama aksi.
            params: Parameter aksi.
        """
        actions = {
            "volume_up": self.volume_up,
            "volume_down": self.volume_down,
            "volume_mute": self.volume_mute,
            "media_play_pause": self.media_play_pause,
            "media_next": self.media_next,
            "media_prev": self.media_prev,
            "media_stop": self.media_stop,
            "brightness_up": self.brightness_up,
            "brightness_down": self.brightness_down,
            "screenshot": self.screenshot,
            "lock_screen": self.lock_screen,
        }

        action_fn = actions.get(action_name)
        if action_fn:
            try:
                action_fn(params)
            except Exception as e:
                print(f"[SystemController] Error executing {action_name}: {e}")
        else:
            print(f"[SystemController] Unknown action: {action_name}")

    # ─── Volume Control ──────────────────────────────────────────────────────

    def volume_up(self, params=None):
        """Naikkan volume sistem."""
        step = int((params or {}).get("step", 10))
        if self._volume_interface:
            current = self._volume_interface.GetMasterVolumeLevelScalar()
            new_vol = min(1.0, current + step / 100.0)
            self._volume_interface.SetMasterVolumeLevelScalar(new_vol, None)
            print(f"[SystemController] Volume up: {new_vol:.0%}")
        else:
            # Fallback: gunakan media key
            for _ in range(step // 2):
                pyautogui.press("volumeup")
            print(f"[SystemController] Volume up (key-based, +{step})")

    def volume_down(self, params=None):
        """Turunkan volume sistem."""
        step = int((params or {}).get("step", 10))
        if self._volume_interface:
            current = self._volume_interface.GetMasterVolumeLevelScalar()
            new_vol = max(0.0, current - step / 100.0)
            self._volume_interface.SetMasterVolumeLevelScalar(new_vol, None)
            print(f"[SystemController] Volume down: {new_vol:.0%}")
        else:
            for _ in range(step // 2):
                pyautogui.press("volumedown")
            print(f"[SystemController] Volume down (key-based, -{step})")

    def volume_mute(self, params=None):
        """Toggle mute volume sistem."""
        if self._volume_interface:
            muted = self._volume_interface.GetMute()
            self._volume_interface.SetMute(not muted, None)
            print(f"[SystemController] Mute toggled: {'muted' if not muted else 'unmuted'}")
        else:
            pyautogui.press("volumemute")
            print("[SystemController] Mute toggled (key-based)")

    # ─── Media Control ───────────────────────────────────────────────────────

    def media_play_pause(self, params=None):
        """Toggle play/pause media."""
        pyautogui.press("playpause")
        print("[SystemController] Media: Play/Pause")

    def media_next(self, params=None):
        """Skip ke track berikutnya."""
        pyautogui.press("nexttrack")
        print("[SystemController] Media: Next Track")

    def media_prev(self, params=None):
        """Kembali ke track sebelumnya."""
        pyautogui.press("prevtrack")
        print("[SystemController] Media: Previous Track")

    def media_stop(self, params=None):
        """Stop media playback."""
        pyautogui.press("stop")
        print("[SystemController] Media: Stop")

    # ─── Brightness Control ──────────────────────────────────────────────────

    def brightness_up(self, params=None):
        """Naikkan brightness layar (Windows only via WMI)."""
        step = int((params or {}).get("step", 10))
        if self.platform == "Windows":
            try:
                result = subprocess.run(
                    ["powershell", "-Command",
                     f"$b = (Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness).CurrentBrightness;"
                     f"$new = [Math]::Min(100, $b + {step});"
                     f"(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1, $new)"],
                    capture_output=True, text=True, timeout=5
                )
                print(f"[SystemController] Brightness up (+{step})")
            except Exception as e:
                print(f"[SystemController] Brightness control error: {e}")
        else:
            print("[SystemController] Brightness control not supported on this platform")

    def brightness_down(self, params=None):
        """Turunkan brightness layar (Windows only via WMI)."""
        step = int((params or {}).get("step", 10))
        if self.platform == "Windows":
            try:
                result = subprocess.run(
                    ["powershell", "-Command",
                     f"$b = (Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness).CurrentBrightness;"
                     f"$new = [Math]::Max(0, $b - {step});"
                     f"(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1, $new)"],
                    capture_output=True, text=True, timeout=5
                )
                print(f"[SystemController] Brightness down (-{step})")
            except Exception as e:
                print(f"[SystemController] Brightness control error: {e}")
        else:
            print("[SystemController] Brightness control not supported on this platform")

    # ─── Utility ─────────────────────────────────────────────────────────────

    def screenshot(self, params=None):
        """Ambil screenshot."""
        pyautogui.hotkey("win", "shift", "s")
        print("[SystemController] Screenshot: Snipping Tool opened")

    def lock_screen(self, params=None):
        """Kunci layar."""
        if self.platform == "Windows":
            subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], timeout=5)
            print("[SystemController] Screen locked")
        else:
            print("[SystemController] Lock screen not supported on this platform")

    def get_volume_level(self):
        """Mendapatkan level volume saat ini (0.0 - 1.0)."""
        if self._volume_interface:
            return self._volume_interface.GetMasterVolumeLevelScalar()
        return None
