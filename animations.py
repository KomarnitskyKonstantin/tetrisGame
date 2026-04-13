"""
animations.py — Визуальные эффекты: молния при сжигании линий.

ОТЛИЧИЕ ОТ tkinter-версии:
  В tkinter анимация была реализована через рекурсивные вызовы win.after(50, callback).
  win.after() — это tkinter-таймер: «через 50мс вызови эту функцию».

  В pygame таймеры не используются для анимации. Вместо этого:
  - В game.py есть поля: animating, anim_frame, anim_timer
  - Каждый кадр game.update(dt) прибавляет dt к anim_timer
  - Когда anim_timer >= 50мс — вызывается advance_lightning_frame()
  - Когда кадры закончились — вызывается game.apply_line_clear()

  Функция lightning_anim() теперь просто ИНИЦИАЛИЗИРУЕТ анимацию,
  а не запускает рекурсивную цепочку таймеров.
"""
import random
import pygame
from config import SZ

# Максимальное количество кадров анимации молнии
LIGHTNING_MAX_FRAMES = 10
# Длительность одного кадра (мс)
LIGHTNING_FRAME_MS = 50


def lightning_anim(game, rows_to_flash):
    """
    Инициализировать анимацию молнии.

    БЫЛО (tkinter): запускала рекурсивную цепочку через win.after()
    СТАЛО (pygame): устанавливает флаги — game.update() сам продвигает анимацию

    Вызывается один раз при начале анимации.
    """
    # Устанавливаем состояние анимации в объекте game
    game.animating = True
    game.anim_rows = rows_to_flash   # какие строки мигают
    game.anim_frame = 0              # текущий кадр (0..LIGHTNING_MAX_FRAMES-1)
    game.anim_timer = 0              # накопленное время (мс) с начала кадра


def draw_lightning_frame(screen, game, board_x, board_y):
    """
    Нарисовать один кадр анимации молнии на экране.

    Вызывается из game.draw() пока game.animating == True.

    screen  — pygame.Surface
    game    — объект Tetris
    board_x — X-координата левого края игрового поля на экране
    board_y — Y-координата верхнего края игрового поля на экране
    """
    frame = game.anim_frame
    rows_to_flash = game.anim_rows
    w = game.cols * SZ   # ширина поля в пикселях

    glow_colors = [
        pygame.Color("#4444ff"),
        pygame.Color("#8888ff"),
        pygame.Color("#ffffff"),
        pygame.Color("#ffff44"),
        pygame.Color("#ff4444"),
    ]

    for row in rows_to_flash:
        # y-координата центра строки на экране
        y_center = board_y + row * SZ + SZ // 2

        # Вспышка белым каждый второй кадр
        if frame % 2 == 0:
            # Полупрозрачный белый прямоугольник поверх строки
            flash_surf = pygame.Surface((w, SZ), pygame.SRCALPHA)
            flash_surf.fill((255, 255, 255, 100))
            screen.blit(flash_surf, (board_x, board_y + row * SZ))

        # Молния — зигзагообразная линия через всю строку
        bolt_pts = []
        segments = 12
        for i in range(segments + 1):
            # X: равномерно от 0 до w
            bx = board_x + (w * i) / segments
            # Y: центр строки + случайное отклонение
            # intensity: максимум в середине анимации, 0 в начале и конце
            intensity = 12 * (1 - abs(frame - LIGHTNING_MAX_FRAMES / 2) / (LIGHTNING_MAX_FRAMES / 2))
            offset = random.uniform(-intensity, intensity)
            if 0 < i < segments:
                offset += random.choice([-6, 6])
            bolt_pts.append((bx, y_center + offset))

        if len(bolt_pts) >= 2:
            # Ореол (толстый, цветной)
            glow_color = glow_colors[frame % len(glow_colors)]
            pygame.draw.lines(screen, glow_color, False, bolt_pts, 6)
            # Ядро (тонкое, белое)
            pygame.draw.lines(screen, (255, 255, 255), False, bolt_pts, 2)

        # Искры (случайные точки вокруг строки)
        for _ in range(4):
            sx = board_x + random.randint(0, w)
            sy = y_center + random.randint(-SZ // 2, SZ // 2)
            sr = random.randint(1, 3)
            pygame.draw.circle(screen, (255, 255, 136), (int(sx), int(sy)), sr)


def advance_lightning(game):
    """
    Продвинуть анимацию молнии на один кадр.

    Вызывается из game.update() когда прошло достаточно времени (>= LIGHTNING_FRAME_MS).
    Возвращает True если анимация закончилась.
    """
    game.anim_frame += 1
    if game.anim_frame >= LIGHTNING_MAX_FRAMES:
        # Анимация закончилась — применить удаление строк
        game.animating = False
        game.apply_line_clear()
        return True
    return False
