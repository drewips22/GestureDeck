"""
GestureDeck AI - Action Engine Module
Menghubungkan gesture yang terdeteksi dengan aksi yang sesuai.
Menggunakan cooldown untuk mencegah aksi berulang terlalu cepat.
Mendukung: macro, OBS, soundboard, system control, combos, dan sequences.
"""

import time
from engine.gesture_mapper import GestureMapper
from engine.event_dispatcher import EventDispatcher
from engine.combo_engine import ComboEngine
from engine.macro_sequence import MacroSequence
from integrations.macro_controller import MacroController
from integrations.obs_controller import OBSController
from integrations.soundboard import Soundboard
from integrations.system_controller import SystemController


class ActionEngine:
    """
    Engine utama yang menghubungkan gesture → aksi.
    Mengelola cooldown, combos, sequences, dan dispatch ke integrasi.
    """

    def __init__(self, gesture_mapper: GestureMapper, event_dispatcher: EventDispatcher):
        """
        Args:
            gesture_mapper: Instance GestureMapper.
            event_dispatcher: Instance EventDispatcher.
        """
        self.mapper = gesture_mapper
        self.dispatcher = event_dispatcher

        # Integrasi
        self.macro = MacroController()
        self.obs = OBSController()
        self.soundboard = Soundboard()
        self.system = SystemController()

        # Macro Sequence engine
        self.sequence_engine = MacroSequence()

        # Combo engine
        combos_config = self.mapper.get_setting("combos", [])
        self.combo_engine = ComboEngine(combos_config)

        # Action executors map (untuk sequence engine)
        self._executors = {
            "macro": self.macro,
            "obs": self.obs,
            "soundboard": self.soundboard,
            "system": self.system,
        }

        # Inisialisasi koneksi OBS
        obs_config = self.mapper.get_setting("obs", {})
        self.obs_host = obs_config.get("host", "localhost")
        self.obs_port = obs_config.get("port", 4455)
        self.obs_password = obs_config.get("password", "")
        self.obs.connect(self.obs_host, self.obs_port, self.obs_password)

        # Cooldown tracking
        self._cooldowns = {}

    def process_gesture(self, gesture_data):
        """
        Memproses gesture yang sudah terkonfirmasi dan menjalankan aksi.

        Args:
            gesture_data: Dict {"gesture": str, "confidence": float, "confirmed": bool}

        Returns:
            Dict hasil aksi, atau None jika tidak ada aksi.
        """
        if not gesture_data.get("confirmed"):
            return None

        gesture_name = gesture_data["gesture"]
        if gesture_name == "NONE":
            return None

        # Cek combo dulu
        combo_result = self.combo_engine.feed_gesture(gesture_name)
        if combo_result:
            return self._execute_combo(combo_result)

        # Cek mapping — get_action() sudah handle pengecekan `enabled`
        action_config = self.mapper.get_action(gesture_name)
        if not action_config:
            return None

        # Cek cooldown
        cooldown_ms = action_config.get("cooldown_ms", 1500)
        now = time.time()
        last_trigger = self._cooldowns.get(gesture_name, 0)
        if (now - last_trigger) * 1000 < cooldown_ms:
            return None

        # Update cooldown
        self._cooldowns[gesture_name] = now

        # Cek apakah ada sequence
        sequence = action_config.get("sequence")
        if sequence:
            return self._execute_sequence(gesture_name, action_config, now)

        # Dispatch aksi tunggal
        return self._execute_single(gesture_name, action_config, now)

    def _execute_single(self, gesture_name, action_config, now):
        """Eksekusi aksi tunggal."""
        action_type = action_config.get("action_type", "macro")
        action_name = action_config.get("action", "")
        params = action_config.get("params", {})
        description = action_config.get("description", "Unknown Action")

        result = {
            "gesture": gesture_name,
            "action": action_name,
            "description": description,
            "timestamp": now,
            "success": False,
        }

        try:
            if action_type == "macro":
                if action_name in ("press_key", "stop_all"):
                    self.macro.execute("press_key", params)
                elif action_name == "press_hotkey":
                    self.macro.execute("press_hotkey", params)
                else:
                    self.macro.execute(action_name, params)
                result["success"] = True

            elif action_type == "obs":
                self.obs.execute(action_name, params)
                result["success"] = True

            elif action_type == "soundboard":
                self.soundboard.execute(action_name, params)
                result["success"] = True

            elif action_type == "system":
                self.system.execute(action_name, params)
                result["success"] = True

            elif action_type == "disabled":
                return None

            else:
                print(f"[ActionEngine] Unknown action type: {action_type}")

        except Exception as e:
            print(f"[ActionEngine] Error executing action: {e}")
            result["error"] = str(e)

        # Emit event
        self.dispatcher.emit("action_executed", result)
        return result

    def _execute_sequence(self, gesture_name, action_config, now):
        """Eksekusi macro sequence (multi-step actions)."""
        sequence = action_config.get("sequence", [])
        description = action_config.get("description", "Macro Sequence")

        result = {
            "gesture": gesture_name,
            "action": "sequence",
            "description": description,
            "timestamp": now,
            "success": False,
        }

        try:
            self.sequence_engine.execute_sequence(
                gesture_name, sequence, self._executors
            )
            result["success"] = True
        except Exception as e:
            print(f"[ActionEngine] Sequence error: {e}")
            result["error"] = str(e)

        self.dispatcher.emit("action_executed", result)
        return result

    def _execute_combo(self, combo_result):
        """Eksekusi combo action."""
        now = time.time()
        action_type = combo_result.get("action_type", "macro")
        action_name = combo_result.get("action", "")
        params = combo_result.get("params", {})
        description = combo_result.get("description", combo_result["combo_name"])

        result = {
            "gesture": f"COMBO:{combo_result['combo_name']}",
            "action": action_name,
            "description": f"⚡ {description}",
            "timestamp": now,
            "success": False,
        }

        try:
            executor = self._executors.get(action_type)
            if executor:
                executor.execute(action_name, params)
                result["success"] = True
            else:
                print(f"[ActionEngine] Unknown combo action_type: {action_type}")
        except Exception as e:
            print(f"[ActionEngine] Combo error: {e}")
            result["error"] = str(e)

        self.dispatcher.emit("action_executed", result)
        return result

    def process_dynamic_gesture(self, dynamic_result):
        """
        Memproses dynamic gesture (swipe, circle, pinch).

        Args:
            dynamic_result: Dict dari DynamicGestureTracker.

        Returns:
            Dict hasil aksi, atau None.
        """
        if not dynamic_result or not dynamic_result.get("confirmed"):
            return None

        gesture_name = dynamic_result["gesture"]

        # Cek mapping untuk dynamic gestures
        action_config = self.mapper.get_action(gesture_name)
        if not action_config:
            return None

        now = time.time()
        cooldown_ms = action_config.get("cooldown_ms", 1500)
        last_trigger = self._cooldowns.get(gesture_name, 0)
        if (now - last_trigger) * 1000 < cooldown_ms:
            return None

        self._cooldowns[gesture_name] = now
        return self._execute_single(gesture_name, action_config, now)

    def process_face_expression(self, expression_data):
        """
        Memproses ekspresi wajah yang terkonfirmasi.

        Args:
            expression_data: Dict dari FaceDetector.get_expression().

        Returns:
            Dict hasil aksi, atau None.
        """
        if not expression_data or not expression_data.get("confirmed"):
            return None

        expression = expression_data["expression"]
        if expression == "NONE":
            return None

        # Prefix face expressions dengan "FACE_"
        gesture_name = f"FACE_{expression}"

        action_config = self.mapper.get_action(gesture_name)
        if not action_config:
            return None

        now = time.time()
        cooldown_ms = action_config.get("cooldown_ms", 2000)
        last_trigger = self._cooldowns.get(gesture_name, 0)
        if (now - last_trigger) * 1000 < cooldown_ms:
            return None

        self._cooldowns[gesture_name] = now
        return self._execute_single(gesture_name, action_config, now)
