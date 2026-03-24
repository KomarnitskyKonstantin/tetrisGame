"""
hud.py — Игровой интерфейс: счёт, комбо, уровень эспера, полоска способности.
"""
import tkinter as tk
from config import font_sc, sc, ESPER_LEVELS


class HUD:
    def __init__(self, parent, esper_level, on_ability):
        self._on_ability = on_ability

        hud = tk.Frame(parent, bg="#12122e", pady=sc(6))
        hud.pack(fill="x")

        self.lbl_score = tk.Label(hud, text="Счёт: 0", font=("Consolas", font_sc(13), "bold"),
                                  fg="white", bg="#12122e")
        self.lbl_score.pack(side="left", padx=sc(15))
        self.lbl_combo = tk.Label(hud, text="", font=("Consolas", font_sc(11), "bold"),
                                  fg="#ff6b6b", bg="#12122e")
        self.lbl_combo.pack(side="left", padx=sc(5))
        self.lbl_esper = tk.Label(hud, text="", font=("Consolas", font_sc(11)),
                                  fg="#00d4ff", bg="#12122e")
        self.lbl_esper.pack(side="right", padx=sc(15))

    def create_ability_bar(self, parent):
        self.bar_frame = tk.Frame(parent, bg="#0a0a1a", pady=sc(4))
        self.bar_frame.pack(fill="x", padx=sc(10))
        self.lbl_ability_title = tk.Label(self.bar_frame, text="",
                                          font=("Consolas", font_sc(10)), fg="#888", bg="#0a0a1a")
        self.lbl_ability_title.pack(side="left", padx=(sc(5), sc(5)))
        self.ability_canvas = tk.Canvas(self.bar_frame, width=sc(200), height=sc(18),
                                         bg="#1a1a2e", highlightthickness=1,
                                         highlightbackground="#333")
        self.ability_canvas.pack(side="left", padx=sc(5))
        self.lbl_pct = tk.Label(self.bar_frame, text="0%", font=("Consolas", font_sc(10), "bold"),
                                fg="#888", bg="#0a0a1a")
        self.lbl_pct.pack(side="left", padx=sc(5))
        self.btn_ability = tk.Button(self.bar_frame, text="АКТИВИРОВАТЬ",
                                     font=("Arial", font_sc(9), "bold"),
                                     bg="#333", fg="#555", relief="flat", padx=sc(8),
                                     state="disabled", command=self._on_ability)
        self.btn_ability.pack(side="right", padx=sc(5))

    def update(self, score, combo_lines, esper_level, ability, charge, ready,
               ability_desc=""):
        self.lbl_score.config(text=f"Счёт: {score:,}")
        lvl_info = ESPER_LEVELS.get(esper_level, {})
        self.lbl_esper.config(text=lvl_info.get("label", f"Lv.{esper_level}"))

        if combo_lines > 1:
            self.lbl_combo.config(text=f"COMBO ×{combo_lines}")
        else:
            self.lbl_combo.config(text="")

        cost = ability.cost if ability else 3000
        icon = ability.icon if ability else "?"
        name = ability.name if ability else "???"
        color = ability.color if ability else "#ff8844"
        color_r = ability.color_ready if ability else "#ff4444"

        # название + описание прокачки
        desc = f" ({ability_desc})" if ability_desc else ""
        self.lbl_ability_title.config(text=f"{icon} {name}{desc}:")
        pct = min(1.0, charge / cost) if cost > 0 else 0
        bar_w = sc(200)
        self.ability_canvas.delete("all")
        if pct > 0:
            self.ability_canvas.create_rectangle(0, 0, bar_w * pct, sc(18),
                                                  fill=color_r if ready else color, outline="")
        self.lbl_pct.config(text=f"{int(pct*100)}%", fg=color_r if ready else "#888")
        if ready:
            self.btn_ability.config(state="normal", bg="#c0392b", fg="white")
            self.lbl_ability_title.config(fg=color_r)
        else:
            self.btn_ability.config(state="disabled", bg="#333", fg="#555")
            self.lbl_ability_title.config(fg="#888")
