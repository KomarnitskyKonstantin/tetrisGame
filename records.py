"""
records.py — Таблица рекордов: хранение, ввод имени, отображение.
"""
import json, os
import tkinter as tk
from config import RECORDS_PATH, MAX_RECORDS, DEFAULT_RECORDS, font_sc, sc


class RecordsManager:
    def __init__(self):
        self.path = RECORDS_PATH
        self.data = self._load()

    def _load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        # первый запуск — вписать дефолтные рекорды
        data = list(DEFAULT_RECORDS)
        self._save_data(data)
        return data

    def _save_data(self, data=None):
        if data is None:
            data = self.data
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except IOError:
            pass

    def _save(self):
        self._save_data()

    def is_highscore(self, score):
        if len(self.data) < MAX_RECORDS:
            return True
        return score > min(r["score"] for r in self.data)

    def get_record_score(self):
        """Вернуть лучший счёт (для фразы '5 эспер')."""
        if not self.data:
            return 100_000
        return max(r["score"] for r in self.data)

    def add(self, name, score, max_combo):
        self.data.append({"name": name, "score": score, "max_combo": max_combo})
        self.data.sort(key=lambda r: r["score"], reverse=True)
        self.data = self.data[:MAX_RECORDS]
        self._save()

    def get_all(self):
        return list(self.data)


class RecordsWindow:
    """Полная таблица рекордов (из меню)."""
    def __init__(self, parent, records_mgr):
        self.win = tk.Toplevel(parent)
        self.win.title("Таблица рекордов")
        self.win.configure(bg="#0a0a1a")
        self.win.resizable(False, False)
        self._build(records_mgr.get_all())
        tk.Button(self.win, text="Закрыть", font=("Arial", font_sc(12)),
                  bg="#2c3e50", fg="white", relief="flat", padx=sc(20), pady=sc(6),
                  command=self.win.destroy).pack(pady=(sc(5), sc(15)))
        self.win.focus_force()

    def _build(self, records):
        tk.Label(self.win, text="🏆  ТАБЛИЦА РЕКОРДОВ  🏆",
                 font=("Georgia", font_sc(18), "bold"), fg="#ffd700",
                 bg="#0a0a1a").pack(pady=(sc(20), sc(10)))
        header = tk.Frame(self.win, bg="#12122e")
        header.pack(fill="x", padx=sc(20))
        for text, w in [("Место", 6), ("Имя", 14), ("Счёт", 10), ("Комбо", 8)]:
            tk.Label(header, text=text, font=("Consolas", font_sc(11), "bold"),
                     fg="#00d4ff", bg="#12122e", width=w,
                     anchor="center").pack(side="left", padx=2, pady=sc(4))
        if not records:
            tk.Label(self.win, text="Пока пусто — сыграй первую игру!",
                     font=("Arial", font_sc(12)), fg="#666",
                     bg="#0a0a1a").pack(pady=sc(20))
        else:
            for i, rec in enumerate(records):
                bg = "#1a1a3e" if i % 2 == 0 else "#16163a"
                medal = {0: "🥇", 1: "🥈", 2: "🥉"}.get(i, "  ")
                row_f = tk.Frame(self.win, bg=bg)
                row_f.pack(fill="x", padx=sc(20))
                fg_s = "#ffd700" if i == 0 else ("#c0c0c0" if i == 1 else (
                    "#cd7f32" if i == 2 else "white"))
                tk.Label(row_f, text=f"{medal} {i+1}", font=("Consolas", font_sc(11)),
                         fg=fg_s, bg=bg, width=6).pack(side="left", padx=2, pady=sc(3))
                tk.Label(row_f, text=rec["name"], font=("Consolas", font_sc(11)),
                         fg="white", bg=bg, width=14, anchor="w").pack(side="left", padx=2)
                tk.Label(row_f, text=f"{rec['score']:,}", font=("Consolas", font_sc(11)),
                         fg=fg_s, bg=bg, width=10, anchor="e").pack(side="left", padx=2)
                tk.Label(row_f, text=f"×{rec['max_combo']}", font=("Consolas", font_sc(11)),
                         fg="#ff6b6b", bg=bg, width=8).pack(side="left", padx=2)


class GameOverDialog:
    """Окно после Game Over: итоги + ввод имени + таблица."""
    def __init__(self, parent, records_mgr, score, max_combo, on_close):
        self.records_mgr = records_mgr
        self.score = score
        self.max_combo = max_combo
        self.on_close = on_close
        self.is_record = records_mgr.is_highscore(score)
        self.win = tk.Toplevel(parent)
        self.win.title("Игра окончена")
        self.win.configure(bg="#0a0a1a")
        self.win.resizable(False, False)
        self.win.protocol("WM_DELETE_WINDOW", self._close)

        tk.Label(self.win, text="GAME OVER", font=("Arial", font_sc(24), "bold"),
                 fg="white", bg="#0a0a1a").pack(pady=(sc(20), sc(5)))
        stats = tk.Frame(self.win, bg="#12122e", padx=sc(20), pady=sc(10))
        stats.pack(padx=sc(20), pady=sc(5))
        tk.Label(stats, text=f"Счёт: {score:,}", font=("Consolas", font_sc(16), "bold"),
                 fg="#ffd700", bg="#12122e").pack()
        tk.Label(stats, text=f"Макс. комбо: ×{max_combo}", font=("Consolas", font_sc(13)),
                 fg="#ff6b6b", bg="#12122e").pack()

        if self.is_record:
            tk.Label(self.win, text="🏆 Новый рекорд! Введите имя:",
                     font=("Arial", font_sc(13), "bold"), fg="#ffd700",
                     bg="#0a0a1a").pack(pady=(sc(10), sc(3)))
            nf = tk.Frame(self.win, bg="#0a0a1a")
            nf.pack(pady=sc(5))
            self.name_entry = tk.Entry(nf, font=("Consolas", font_sc(14)),
                                       width=16, bg="#1a1a3e", fg="white",
                                       insertbackground="white", relief="flat", justify="center")
            self.name_entry.pack(side="left", padx=sc(5))
            self.name_entry.insert(0, "Эспер")
            self.name_entry.select_range(0, "end")
            self.name_entry.focus_set()
            tk.Button(nf, text="Сохранить", font=("Arial", font_sc(11), "bold"),
                      bg="#27ae60", fg="white", relief="flat", padx=sc(12),
                      command=self._save_record).pack(side="left", padx=sc(5))
            self.win.bind("<Return>", lambda e: self._save_record())
            self.saved = False
        else:
            tk.Label(self.win, text="Не хватило до рекорда — в следующий раз!",
                     font=("Arial", font_sc(11)), fg="#888", bg="#0a0a1a").pack(pady=sc(8))
            self.saved = True
            self._show_table()

    def _save_record(self):
        if self.saved:
            return
        name = self.name_entry.get().strip() or "Эспер"
        self.records_mgr.add(name[:20], self.score, self.max_combo)
        self.saved = True
        self.win.unbind("<Return>")
        self._show_table()

    def _show_table(self):
        tk.Frame(self.win, bg="#ffd700", height=1).pack(fill="x", padx=sc(30), pady=(sc(10), sc(5)))
        tk.Label(self.win, text=f"ТОП-{MAX_RECORDS}", font=("Georgia", font_sc(13), "bold"),
                 fg="#ffd700", bg="#0a0a1a").pack()
        for i, rec in enumerate(self.records_mgr.get_all()[:MAX_RECORDS]):
            bg = "#1a1a3e" if i % 2 == 0 else "#16163a"
            medal = {0: "🥇", 1: "🥈", 2: "🥉"}.get(i, f" {i+1}")
            row_f = tk.Frame(self.win, bg=bg)
            row_f.pack(fill="x", padx=sc(30))
            fg = "#00ff88" if (rec["score"] == self.score and rec["max_combo"] == self.max_combo) \
                else ("#ffd700" if i == 0 else "white")
            tk.Label(row_f, text=f"{medal}", font=("Consolas", font_sc(11)),
                     fg=fg, bg=bg, width=4).pack(side="left", padx=2, pady=sc(2))
            tk.Label(row_f, text=rec["name"], font=("Consolas", font_sc(11)),
                     fg=fg, bg=bg, width=12, anchor="w").pack(side="left", padx=2)
            tk.Label(row_f, text=f"{rec['score']:,}", font=("Consolas", font_sc(11)),
                     fg=fg, bg=bg, width=9, anchor="e").pack(side="left", padx=2)
            tk.Label(row_f, text=f"×{rec['max_combo']}", font=("Consolas", font_sc(11)),
                     fg="#ff6b6b", bg=bg, width=6).pack(side="left", padx=2)
        tk.Button(self.win, text="В меню", font=("Arial", font_sc(13), "bold"),
                  bg="#c0392b", fg="white", relief="flat", padx=sc(25), pady=sc(6),
                  command=self._close).pack(pady=(sc(12), sc(15)))

    def _close(self):
        self.win.destroy()
        if self.on_close:
            self.on_close()
