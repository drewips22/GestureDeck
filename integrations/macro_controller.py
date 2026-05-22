"""
GestureDeck AI - Macro Controller
Menggunakan pyautogui untuk menjalankan keyboard shortcut dan makro sistem.
"""

import pyautogui


# Keamanan: mencegah pyautogui dari menggerakkan mouse ke ujung layar (failsafe)
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1


class MacroController:
    """Menjalankan keyboard shortcut dan makro menggunakan pyautogui."""

    def __init__(self):
        self.enabled = True

    def execute(self, action_name, params):
        """
        Menjalankan aksi makro.

        Args:
            action_name: Nama aksi (e.g., "switch_scene", "toggle_mic").
            params: Dict parameter (e.g., {"key": "f1"}).
        """
        if not self.enabled:
            print(f"[MacroController] Disabled, skipping: {action_name}")
            return

        key = params.get("key")
        hotkey = params.get("hotkey")

        if hotkey:
            # Untuk kombinasi tombol seperti "ctrl+shift+f1"
            keys = hotkey.split("+")
            print(f"[MacroController] Pressing hotkey: {hotkey}")
            pyautogui.hotkey(*keys)
        elif key:
            print(f"[MacroController] Pressing key: {key}")
            pyautogui.press(key)
        else:
            print(f"[MacroController] No key/hotkey specified for action: {action_name}")

    def toggle(self):
        """Mengaktifkan/menonaktifkan macro controller."""
        self.enabled = not self.enabled
        state = "enabled" if self.enabled else "disabled"
        print(f"[MacroController] {state}")
        return self.enabled
