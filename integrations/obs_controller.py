"""
GestureDeck AI - OBS Controller
Menggunakan obsws-python untuk mengontrol OBS Studio v28+ via WebSocket v5.
"""

import obsws_python as obs
import time


class OBSController:
    """Kontrol OBS Studio menggunakan obsws-python."""

    def __init__(self):
        self.client = None
        self.connected = False
        self._host = "localhost"
        self._port = 4455
        self._password = ""

    def connect(self, host="localhost", port=4455, password=""):
        """Menyambung ke OBS WebSocket."""
        self._host = host
        self._port = port
        self._password = password
        try:
            self.client = obs.ReqClient(host=host, port=port, password=password, timeout=3)
            self.connected = True
            print(f"[OBSController] Successfully connected to OBS at {host}:{port}")
        except Exception as e:
            self.connected = False
            print(f"[OBSController] Failed to connect to OBS: {e}")

    def execute(self, action_name, params):
        """
        Menjalankan aksi ke OBS.

        Args:
            action_name: Nama aksi OBS (e.g., "switch_scene", "toggle_mic").
            params: Parameter aksi.
        """
        if not self.connected:
            # Coba reconnect jika belum terhubung
            self.connect(self._host, self._port, self._password)
            if not self.connected:
                print(f"[OBSController] Cannot execute {action_name}, OBS not connected.")
                return

        try:
            if action_name == "switch_scene":
                scene = params.get("scene_name", "Scene 1")
                self.switch_scene(scene)
            elif action_name == "toggle_mic":
                source = params.get("source_name", "Mic/Aux")
                self.toggle_mute(source)
            elif action_name == "start_recording":
                self.start_recording()
            elif action_name == "stop_recording":
                self.stop_recording()
            else:
                print(f"[OBSController] Unknown OBS action: {action_name}")
        except Exception as e:
            print(f"[OBSController] Error executing OBS action {action_name}: {e}")
            self.connected = False # Anggap disconnect jika ada error parah

    def switch_scene(self, scene_name):
        """Mengganti scene OBS."""
        if self.client:
            self.client.set_current_program_scene(scene_name)
            print(f"[OBSController] Switched to scene: {scene_name}")

    def toggle_mute(self, source_name="Mic/Aux"):
        """Toggle mute input audio."""
        if self.client:
            self.client.toggle_input_mute(source_name)
            print(f"[OBSController] Toggled mute for: {source_name}")

    def start_recording(self):
        """Mulai recording."""
        if self.client:
            self.client.start_record()
            print("[OBSController] Started recording")

    def stop_recording(self):
        """Berhenti recording."""
        if self.client:
            self.client.stop_record()
            print("[OBSController] Stopped recording")

    def disconnect(self):
        """Memutuskan koneksi dari OBS."""
        if self.client:
            self.client = None
        self.connected = False
        print("[OBSController] Disconnected")
