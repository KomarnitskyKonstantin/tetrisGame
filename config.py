"""
config.py — Все константы, баланс и настройки игры.
Чтобы изменить баланс, скорость, размеры — правь только этот файл.
"""
import os
import sys
import tkinter as tk

# ══════════════════════════════════════
#  Масштабирование под разрешение
# ══════════════════════════════════════
def get_scale():
    """Вычислить коэффициент масштабирования от 1080p (базовое)."""
    try:
        _tmp = tk.Tk()
        _tmp.withdraw()
        h = _tmp.winfo_screenheight()
        _tmp.destroy()
    except Exception:
        h = 1080
    return max(0.7, min(2.5, h / 1080))

SCALE = get_scale()

def sc(px):
    """Масштабировать пиксели: sc(30) → 30 на 1080p, 60 на 4K."""
    return int(px * SCALE)

def font_sc(size):
    """Масштабировать размер шрифта."""
    return max(8, int(size * SCALE))

# ══════════════════════════════════════
#  Поле
# ══════════════════════════════════════
SZ = sc(30)  # размер клетки

SHAPES = [
    [(0,0),(1,0),(2,0),(3,0)],  # I
    [(0,0),(1,0),(0,1),(1,1)],  # O
    [(0,0),(1,0),(2,0),(1,1)],  # T
    [(0,0),(1,0),(1,1),(2,1)],  # S
    [(1,0),(2,0),(0,1),(1,1)],  # Z
    [(0,0),(0,1),(1,1),(2,1)],  # J
    [(2,0),(0,1),(1,1),(2,1)],  # L
]
COLORS = ["cyan", "yellow", "purple", "green", "red", "blue", "orange"]

# ══════════════════════════════════════
#  Система уровней эспера (0–5)
# ══════════════════════════════════════
ESPER_LEVELS = {
    # уровень: {delay_ms, label, очков_для_следующего}
    0: {"delay": 700, "label": "Уровень 0 — Новичок",       "next_score": 5000},
    1: {"delay": 550, "label": "Уровень 1 — Ученик",        "next_score": 15000},
    2: {"delay": 420, "label": "Уровень 2 — Боец",          "next_score": 30000},
    3: {"delay": 300, "label": "Уровень 3 — Мастер",        "next_score": 50000},
    4: {"delay": 200, "label": "Уровень 4 — Элита",         "next_score": 80000},
    5: {"delay": 120, "label": "Уровень 5 — Акселератор",   "next_score": None},
}
ESPER_MIN, ESPER_MAX = 0, 5
DEFAULT_ESPER = 0

# ── очки за убранные линии (базовые, до комбо-множителя) ──
LINE_SCORES = {0: 0, 1: 100, 2: 200, 3: 500, 4: 1000}

# ══════════════════════════════════════
#  Настройки меню
# ══════════════════════════════════════
COLS_MIN, COLS_MAX = 10, 30
ROWS_MIN, ROWS_MAX = 20, 60
DEFAULT_COLS = 10
DEFAULT_ROWS = 20

# ══════════════════════════════════════
#  Таблица рекордов
# ══════════════════════════════════════
MAX_RECORDS = 8

# Начальные рекорды (вписываются при первом запуске)
DEFAULT_RECORDS = [
    {"name": "Акселератор", "score": 100_000, "max_combo": 10},
]

# ══════════════════════════════════════
#  Пути к файлам
# ══════════════════════════════════════
_BASE_DIR = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
_PERSISTENT_DIR = os.path.dirname(os.path.abspath(sys.argv[0])) \
    if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))

ASSETS_DIR = os.path.join(_BASE_DIR, "assets")
BG_PATH = os.path.join(ASSETS_DIR, "bg.png")
IMAGES_DIR = os.path.join(ASSETS_DIR, "images")
SOUNDS_DIR = os.path.join(ASSETS_DIR, "sounds")
RECORDS_PATH = os.path.join(_PERSISTENT_DIR, "records.json")

# ══════════════════════════════════════
#  Звук
# ══════════════════════════════════════
MUSIC_MENU = os.path.join(SOUNDS_DIR, "menu.mp3")
MUSIC_GAME = os.path.join(SOUNDS_DIR, "game.mp3")
MUSIC_VOLUME = 0.5

# ══════════════════════════════════════
#  Панель персонажа (процент от высоты экрана)
# ══════════════════════════════════════
CHAR_PANEL_WIDTH = sc(180)
CHAR_IMG_HEIGHT = sc(400)
