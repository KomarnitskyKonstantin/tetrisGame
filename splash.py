"""
splash.py — Приветственный экран.
"""
import tkinter as tk
from config import font_sc, sc


class Splash:
    def __init__(self, parent, bg_photo, on_continue):
        self.parent = parent
        self.on_continue = on_continue
        self.frame = tk.Frame(parent, bg="#0a0a1a")
        self.frame.pack(fill="both", expand=True)

        cw, ch = sc(1400), sc(600)
        cv = tk.Canvas(self.frame, width=cw, height=ch,
                       highlightthickness=0, bg="#0a0a1a")
        cv.pack(expand=True)
        if bg_photo:
            cv.create_image(cw // 2, ch // 2, anchor="center", image=bg_photo)
            cv.create_rectangle(0, 0, cw, ch, fill="black", stipple="gray50")

        greeting = ("Привет, дорогой эспер!\n\n"
                    "Хочешь улучшить свой уровень\n"
                    "и стать самым сильным\n"
                    "в Академия Сити?\n\n"
                    "Тогда вперёд!")
        cv.create_text(cw // 2, ch // 2 - sc(20), text=greeting,
                       font=("Georgia", font_sc(22), "bold"), fill="#ffffff",
                       justify="center", width=sc(700))
        cv.create_text(cw // 2, sc(50), text="⚡ ⚡ ⚡",
                       font=("Arial", font_sc(28)), fill="#ffd700")
        cv.create_text(cw // 2, ch - sc(50), text="⚡ ⚡ ⚡",
                       font=("Arial", font_sc(28)), fill="#ffd700")

        tk.Button(self.frame, text="Продолжить  →", font=("Arial", font_sc(18), "bold"),
                  bg="#27ae60", fg="white", activebackground="#2ecc71",
                  relief="flat", padx=sc(35), pady=sc(12), cursor="hand2",
                  command=self._go).pack(pady=sc(25))
        parent.bind("<Return>", lambda e: self._go())
        parent.bind("<space>", lambda e: self._go())

    def _go(self):
        self.parent.unbind("<Return>")
        self.parent.unbind("<space>")
        self.frame.destroy()
        self.on_continue()
