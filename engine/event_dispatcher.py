"""
GestureDeck AI - Event Dispatcher Module
Event bus sederhana untuk komunikasi antar modul secara loose-coupled.
"""

import threading
from collections import defaultdict


class EventDispatcher:
    """
    Event dispatcher sederhana (Observer pattern).
    Modul lain bisa subscribe ke event tertentu dan akan di-notify saat event terjadi.
    """

    def __init__(self):
        self._listeners = defaultdict(list)
        self._lock = threading.Lock()

    def subscribe(self, event_type, callback):
        """
        Subscribe ke event tertentu.

        Args:
            event_type: String nama event (e.g., "gesture_confirmed", "action_executed").
            callback: Callable yang akan dipanggil saat event terjadi.
        """
        with self._lock:
            self._listeners[event_type].append(callback)

    def unsubscribe(self, event_type, callback):
        """Unsubscribe dari event tertentu."""
        with self._lock:
            if callback in self._listeners[event_type]:
                self._listeners[event_type].remove(callback)

    def emit(self, event_type, data=None):
        """
        Emit event ke semua subscriber.

        Args:
            event_type: String nama event.
            data: Data yang dikirim ke subscriber.
        """
        with self._lock:
            listeners = list(self._listeners.get(event_type, []))

        for callback in listeners:
            try:
                callback(data)
            except Exception as e:
                print(f"[EventDispatcher] Error in listener for '{event_type}': {e}")
