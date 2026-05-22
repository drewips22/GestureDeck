"""
GestureDeck AI - Helper Utilities
Fungsi-fungsi pendukung yang digunakan di berbagai modul.
"""

import json
import os


def load_json(filepath):
    """Memuat file JSON dan mengembalikan dict."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"[Helpers] Error loading {filepath}: {e}")
        return {}


def save_json(filepath, data):
    """Menyimpan dict ke file JSON."""
    try:
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[Helpers] Error saving {filepath}: {e}")


def format_timestamp(timestamp):
    """Format Unix timestamp menjadi string waktu yang mudah dibaca."""
    from datetime import datetime
    return datetime.fromtimestamp(timestamp).strftime("%H:%M:%S")
