"""
GestureDeck AI - Macro Sequence Engine
Menjalankan serangkaian aksi berurutan dengan delay antar aksi.
Satu gesture bisa trigger multiple actions secara sequential.
"""

import time
import threading
from queue import Queue


class MacroSequence:
    """
    Menjalankan sequence of actions secara berurutan.
    Setiap step bisa memiliki delay sebelum eksekusi.
    """

    def __init__(self):
        self._running_sequences = {}
        self._lock = threading.Lock()
        print("[MacroSequence] Engine initialized")

    def execute_sequence(self, sequence_name, steps, action_executors):
        """
        Menjalankan sequence aksi di background thread.

        Args:
            sequence_name: Nama sequence (untuk tracking).
            steps: List of step dicts:
                [
                    {"action_type": "macro", "action": "press_key", "params": {"key": "f1"}, "delay_ms": 0},
                    {"action_type": "macro", "action": "press_key", "params": {"key": "f2"}, "delay_ms": 500},
                    {"action_type": "system", "action": "volume_up", "params": {"step": 10}, "delay_ms": 200},
                ]
            action_executors: Dict mapping action_type → executor object with execute() method.

        Returns:
            bool: True jika sequence dimulai.
        """
        with self._lock:
            # Jangan jalankan sequence yang sama jika masih berjalan
            if sequence_name in self._running_sequences:
                if self._running_sequences[sequence_name].is_alive():
                    print(f"[MacroSequence] '{sequence_name}' is already running")
                    return False

        thread = threading.Thread(
            target=self._run_sequence,
            args=(sequence_name, steps, action_executors),
            daemon=True,
        )

        with self._lock:
            self._running_sequences[sequence_name] = thread

        thread.start()
        print(f"[MacroSequence] Started sequence: {sequence_name} ({len(steps)} steps)")
        return True

    def _run_sequence(self, sequence_name, steps, action_executors):
        """Worker thread yang menjalankan sequence."""
        for i, step in enumerate(steps):
            delay_ms = step.get("delay_ms", 0)
            if delay_ms > 0:
                time.sleep(delay_ms / 1000.0)

            action_type = step.get("action_type", "macro")
            action_name = step.get("action", "")
            params = step.get("params", {})

            executor = action_executors.get(action_type)
            if executor:
                try:
                    executor.execute(action_name, params)
                    print(f"[MacroSequence] {sequence_name} step {i + 1}/{len(steps)}: "
                          f"{action_type}.{action_name}")
                except Exception as e:
                    print(f"[MacroSequence] Error in {sequence_name} step {i + 1}: {e}")
            else:
                print(f"[MacroSequence] Unknown action_type: {action_type}")

        with self._lock:
            self._running_sequences.pop(sequence_name, None)

        print(f"[MacroSequence] Completed sequence: {sequence_name}")

    def cancel_sequence(self, sequence_name):
        """Cancel sequence yang sedang berjalan (best-effort)."""
        with self._lock:
            self._running_sequences.pop(sequence_name, None)
        print(f"[MacroSequence] Cancelled: {sequence_name}")

    def is_running(self, sequence_name):
        """Cek apakah sequence tertentu sedang berjalan."""
        with self._lock:
            thread = self._running_sequences.get(sequence_name)
            return thread is not None and thread.is_alive()

    def get_running_sequences(self):
        """Mengembalikan daftar sequence yang sedang berjalan."""
        with self._lock:
            return [
                name for name, thread in self._running_sequences.items()
                if thread.is_alive()
            ]
