"""
animations.py — Визуальные эффекты: молния при сжигании линий, Game Over экран.
"""
import random


def lightning_anim(game, rows_to_flash, frame):
    """
    Анимация молнии по сжигаемым строкам.
    game — экземпляр Tetris с доступом к canvas, win, cols, SZ.
    """
    if not game.win.winfo_exists():
        return

    max_frames = 10
    if frame >= max_frames:
        game.apply_line_clear()
        return

    from config import SZ
    cv = game.canvas
    game.draw()

    w = game.cols * SZ

    for row in rows_to_flash:
        y_center = row * SZ + SZ // 2

        # вспышка белым через кадр
        if frame % 2 == 0:
            cv.create_rectangle(0, row * SZ, w, row * SZ + SZ,
                                fill="white", stipple="gray50")

        # молния — зигзагообразная линия через всю строку
        bolt_pts = []
        segments = 12
        for i in range(segments + 1):
            bx = (w * i) / segments
            intensity = 12 * (1 - abs(frame - max_frames / 2) / (max_frames / 2))
            offset = random.uniform(-intensity, intensity)
            if 0 < i < segments:
                offset += random.choice([-6, 6])
            bolt_pts.extend([bx, y_center + offset])

        if len(bolt_pts) >= 4:
            # ореол (толстый, цветной)
            glow_colors = ["#4444ff", "#8888ff", "#ffffff", "#ffff44", "#ff4444"]
            cv.create_line(bolt_pts, fill=glow_colors[frame % len(glow_colors)],
                           width=6, smooth=True)
            # ядро (тонкое, белое)
            cv.create_line(bolt_pts, fill="white", width=2, smooth=True)

        # искры
        for _ in range(4):
            sx = random.randint(0, w)
            sy = y_center + random.randint(-SZ // 2, SZ // 2)
            sr = random.randint(1, 3)
            cv.create_oval(sx - sr, sy - sr, sx + sr, sy + sr,
                           fill="#ffff88", outline="")

    game.win.after(50, lambda: lightning_anim(game, rows_to_flash, frame + 1))


def show_game_over(game):
    """
    Экран Game Over с итогами и кнопкой «В меню».
    game — экземпляр Tetris.
    """
    from config import SZ
    cv = game.canvas
    cx = game.cols * SZ // 2
    cy = game.rows * SZ // 2

    cv.create_rectangle(cx - 150, cy - 65, cx + 150, cy + 65,
                         fill="#0a0a1a", outline="red", width=2)
    cv.create_text(cx, cy - 38, text="GAME OVER",
                    fill="white", font=("Arial", 24, "bold"))
    cv.create_text(cx, cy - 10, text=f"Счёт: {game.score:,}",
                    fill="#ffd700", font=("Arial", 14))
    cv.create_text(cx, cy + 12, text=f"Макс. комбо: ×{game.max_combo}",
                    fill="#ff6b6b", font=("Arial", 11))

    # кнопка «В меню»
    bx1, by1 = cx - 80, cy + 30
    bx2, by2 = cx + 80, cy + 55
    cv.create_rectangle(bx1, by1, bx2, by2, fill="#c0392b", outline="#e74c3c", width=1)
    cv.create_text(cx, (by1 + by2) // 2, text="В меню",
                   fill="white", font=("Arial", 12, "bold"))

    def on_click(event):
        if bx1 <= event.x <= bx2 and by1 <= event.y <= by2:
            game.win.destroy()

    cv.tag_bind("all", "<Button-1>", on_click)
