"""
menu.py — Главное меню (1200×1000).
"""
import tkinter as tk
from config import (COLS_MIN, COLS_MAX, ROWS_MIN, ROWS_MAX,
                    ESPER_MIN, ESPER_MAX, ESPER_LEVELS,
                    DEFAULT_COLS, DEFAULT_ROWS, DEFAULT_ESPER,
                    font_sc, sc)
from records import RecordsWindow
from characters import MenuCharacterPreview

# ── размеры меню ──
MENU_W = 1200
MENU_H = 1000


class Menu:
    def __init__(self, parent, bg_photo, on_start, records_mgr, music=None):
        self.parent = parent
        self.on_start = on_start
        self.records_mgr = records_mgr
        self.music = music
        self.cols = DEFAULT_COLS
        self.rows = DEFAULT_ROWS
        self.esper = DEFAULT_ESPER

        self.frame = tk.Frame(parent, bg="#0a0a1a")
        self.frame.pack(fill="both", expand=True)

        # ── фон-баннер сверху ──
        bw, bh = sc(MENU_W), sc(280)
        if bg_photo:
            bg_cv = tk.Canvas(self.frame, width=bw, height=bh, highlightthickness=0)
            bg_cv.pack()
            bg_cv.create_image(bw // 2, bh // 2, anchor="center", image=bg_photo)
            bg_cv.create_rectangle(0, 0, bw, bh, fill="black", stipple="gray25")
            bg_cv.create_text(bw // 2, sc(60), text="ТЕТРИС",
                              font=("Arial", font_sc(42), "bold"), fill="#00d4ff")
            bg_cv.create_text(bw // 2, sc(105), text="A C A D E M Y   C I T Y",
                              font=("Arial", font_sc(16)), fill="#ffd700")
            bg_cv.create_line(bw // 2 - sc(200), sc(130),
                              bw // 2 + sc(200), sc(130), fill="#00d4ff", width=2)
        else:
            tk.Label(self.frame, text="ТЕТРИС", font=("Arial", font_sc(42), "bold"),
                     fg="#00d4ff", bg="#0a0a1a").pack(pady=(sc(30), sc(10)))

        # ── основной контейнер: настройки слева + персонаж справа ──
        body = tk.Frame(self.frame, bg="#0a0a1a")
        body.pack(fill="both", expand=True, padx=sc(30), pady=(sc(10), sc(5)))

        # ── левая колонка: настройки + кнопки ──
        left = tk.Frame(body, bg="#0a0a1a")
        left.pack(side="left", fill="y", padx=(sc(20), sc(10)))

        settings = tk.Frame(left, bg="#16213e", padx=sc(35), pady=sc(20))
        settings.pack(pady=(sc(5), sc(10)))

        self.lbl_cols = self._row(settings, "Столбцы:", self.cols, "#00d4ff", "cols")
        self.lbl_rows = self._row(settings, "Строки:", self.rows, "#00d4ff", "rows")
        self.lbl_esper = self._row(settings, "Уровень:", self.esper, "#ffd700", "esper")

        self.esper_bar = tk.Label(settings, font=("Consolas", font_sc(12)),
                                  fg="#ffd700", bg="#16213e")
        self.esper_bar.pack(pady=(sc(4), 0))
        self._update_esper_bar()

        if self.music and self.music.is_available():
            tk.Frame(settings, bg="#333", height=1).pack(fill="x", pady=(sc(10), sc(6)))
            vr = tk.Frame(settings, bg="#16213e")
            vr.pack(fill="x", pady=sc(4))
            tk.Label(vr, text="🔊 Музыка:", font=("Arial", font_sc(13)), fg="white",
                     bg="#16213e", width=10, anchor="w").pack(side="left")
            self.vol_val = int(self.music.get_volume() * 10)
            self.lbl_vol = tk.Label(vr, text=str(self.vol_val),
                                    font=("Consolas", font_sc(16), "bold"),
                                    fg="#00ff88", bg="#16213e", width=4)
            self.lbl_vol.pack(side="left", padx=sc(5))
            tk.Button(vr, text="◀", font=("Arial", font_sc(12), "bold"), bg="#2c3e50",
                      fg="white", relief="flat", padx=sc(8),
                      command=lambda: self._adj_vol(-1)).pack(side="left", padx=3)
            tk.Button(vr, text="▶", font=("Arial", font_sc(12), "bold"), bg="#2c3e50",
                      fg="white", relief="flat", padx=sc(8),
                      command=lambda: self._adj_vol(1)).pack(side="left", padx=3)
            self.vol_bar = tk.Label(settings, font=("Consolas", font_sc(11)),
                                    fg="#00ff88", bg="#16213e")
            self.vol_bar.pack(pady=(2, 0))
            self._update_vol_bar()

        # кнопки
        btn = tk.Frame(left, bg="#0a0a1a")
        btn.pack(pady=sc(15))
        tk.Button(btn, text="⚡  Начать игру", font=("Arial", font_sc(18), "bold"),
                  bg="#27ae60", fg="white", activebackground="#2ecc71",
                  relief="flat", padx=sc(35), pady=sc(12), cursor="hand2",
                  command=self._start).pack(pady=sc(6))
        tk.Button(btn, text="🏆  Рекорды", font=("Arial", font_sc(15), "bold"),
                  bg="#2c3e50", fg="#ffd700", activebackground="#34495e",
                  relief="flat", padx=sc(35), pady=sc(8), cursor="hand2",
                  command=self._show_records).pack(pady=sc(6))
        tk.Button(btn, text="🚪  Выйти", font=("Arial", font_sc(15)),
                  bg="#c0392b", fg="white", activebackground="#e74c3c",
                  relief="flat", padx=sc(35), pady=sc(8), cursor="hand2",
                  command=parent.destroy).pack(pady=sc(6))

        tk.Label(left, text="← → ↑ ↓ / WASD — управление\nПробел — сброс   B — способность",
                 font=("Arial", font_sc(10)), fg="#555", bg="#0a0a1a",
                 justify="center").pack(pady=(sc(5), 0))

        # ── правая колонка: выбор персонажа ──
        right = tk.Frame(body, bg="#0a0a1a")
        right.pack(side="left", fill="both", expand=True, padx=(sc(10), sc(20)))

        tk.Label(right, text="За какого эспера хотите играть?",
                 font=("Georgia", font_sc(16), "bold"), fg="#00d4ff",
                 bg="#0a0a1a").pack(pady=(sc(5), sc(10)))

        self.char_preview = MenuCharacterPreview(right, parent, self.esper)

    def _row(self, parent, label, initial, color, param):
        r = tk.Frame(parent, bg="#16213e")
        r.pack(fill="x", pady=sc(5))
        tk.Label(r, text=label, font=("Arial", font_sc(14)), fg="white",
                 bg="#16213e", width=10, anchor="w").pack(side="left")
        lbl = tk.Label(r, text=str(initial), font=("Consolas", font_sc(16), "bold"),
                       fg=color, bg="#16213e", width=4)
        lbl.pack(side="left", padx=sc(8))
        tk.Button(r, text="◀", font=("Arial", font_sc(12), "bold"), bg="#2c3e50", fg="white",
                  relief="flat", padx=sc(8), command=lambda: self._adj(param, -1)).pack(side="left", padx=3)
        tk.Button(r, text="▶", font=("Arial", font_sc(12), "bold"), bg="#2c3e50", fg="white",
                  relief="flat", padx=sc(8), command=lambda: self._adj(param, 1)).pack(side="left", padx=3)
        return lbl

    def _adj(self, param, delta):
        if param == "cols":
            self.cols = max(COLS_MIN, min(COLS_MAX, self.cols + delta))
            self.lbl_cols.config(text=str(self.cols))
        elif param == "rows":
            self.rows = max(ROWS_MIN, min(ROWS_MAX, self.rows + delta))
            self.lbl_rows.config(text=str(self.rows))
        elif param == "esper":
            self.esper = max(ESPER_MIN, min(ESPER_MAX, self.esper + delta))
            self.lbl_esper.config(text=str(self.esper))
            self._update_esper_bar()
            self.char_preview.set_level(self.esper)

    def _update_esper_bar(self):
        filled = "▰" * (self.esper + 1) + "▱" * (ESPER_MAX - self.esper)
        lvl = ESPER_LEVELS.get(self.esper, {})
        self.esper_bar.config(text=f"{filled}  {lvl.get('label', '')}")

    def _adj_vol(self, delta):
        self.vol_val = max(0, min(10, self.vol_val + delta))
        self.music.set_volume(self.vol_val / 10.0)
        self.lbl_vol.config(text=str(self.vol_val))
        self._update_vol_bar()

    def _update_vol_bar(self):
        filled = "▰" * self.vol_val + "▱" * (10 - self.vol_val)
        self.vol_bar.config(text=f"{filled}  {'ВЫКЛ' if self.vol_val == 0 else ''}")

    def _start(self):
        char_index = self.char_preview.get_char_index()
        self.on_start(self.cols, self.rows, self.esper, char_index)

    def _show_records(self):
        RecordsWindow(self.parent, self.records_mgr)
