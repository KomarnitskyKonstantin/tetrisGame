"""
pygame_demo.py — Демонстрация кнопки, фона и персонажа на Pygame.
Запускай отдельно: python3 pygame_demo.py
Основной проект (main.py) не затрагивается.

Сравни этот файл с menu.py — там то же самое, но на tkinter.
"""

import pygame
import os

pygame.init()

# ── Пути к файлам (как в config.py) ──────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))  # папка тетриса
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
IMAGES_DIR = os.path.join(ASSETS_DIR, "images")

# ── Окно ─────────────────────────────────────────────────────────────
SCREEN_W, SCREEN_H = 700, 450
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("Pygame — демо с фоном и персонажем")

# ── Цвета ─────────────────────────────────────────────────────────────
BG_COLOR     = (10, 10, 26)
BTN_COLOR    = (39, 174, 96)
BTN_HOVER    = (46, 204, 113)
BTN_CLICK    = (30, 130, 70)
TEXT_COLOR   = (255, 255, 255)
TITLE_COLOR  = (0, 212, 255)
GOLD_COLOR   = (255, 215, 0)
DARK_PANEL   = (22, 33, 62, 180)  # тёмная панель с прозрачностью (R,G,B,A)

# ── Шрифты ────────────────────────────────────────────────────────────
font_title  = pygame.font.SysFont("Arial", 40, bold=True)
font_button = pygame.font.SysFont("Arial", 22, bold=True)
font_hint   = pygame.font.SysFont("Arial", 14)
font_label  = pygame.font.SysFont("Arial", 16, bold=True)

# ══════════════════════════════════════════════════════════════════════
#  ЗАГРУЗКА ИЗОБРАЖЕНИЙ
#  В tkinter это делалось через PIL (сторонняя библиотека).
#  В Pygame — встроенными средствами, без PIL.
# ══════════════════════════════════════════════════════════════════════

# ── Фон ───────────────────────────────────────────────────────────────
# pygame.image.load(путь) — загружает PNG/JPG в Surface (поверхность).
# .convert() — конвертирует в формат экрана, ускоряет отрисовку.
bg_path = os.path.join(ASSETS_DIR, "bg.png")
if os.path.exists(bg_path):
    bg_raw = pygame.image.load(bg_path).convert()
    # pygame.transform.scale(изображение, (ширина, высота)) — растяжка.
    # Аналог Image.resize() из PIL, но встроенный в Pygame.
    bg_image = pygame.transform.scale(bg_raw, (SCREEN_W, SCREEN_H))
else:
    bg_image = None  # если файл не найден — рисуем просто цветом

# ── Персонаж ──────────────────────────────────────────────────────────
# .convert_alpha() — то же что .convert(), но сохраняет прозрачность PNG.
# Используй convert_alpha() для всех PNG с прозрачным фоном.
char_path = os.path.join(IMAGES_DIR, "touma.png")
if os.path.exists(char_path):
    char_raw = pygame.image.load(char_path).convert_alpha()
    # Масштабируем персонажа под нужную высоту (сохраняем пропорции)
    orig_w, orig_h = char_raw.get_size()  # get_size() → (ширина, высота) оригинала
    char_h = 380                           # желаемая высота
    char_w = int(orig_w * char_h / orig_h) # ширина с сохранением пропорций
    char_image = pygame.transform.scale(char_raw, (char_w, char_h))
else:
    char_image = None

# ── Полупрозрачная панель для меню ────────────────────────────────────
# pygame.Surface((ш, в), pygame.SRCALPHA) — поверхность с поддержкой прозрачности.
# pygame.SRCALPHA — флаг, означает "у каждого пикселя есть канал прозрачности".
panel = pygame.Surface((320, 420), pygame.SRCALPHA)
panel.fill(DARK_PANEL)  # заливаем тёмным с прозрачностью (4-й компонент = 180 из 255)

# ── Кнопка ────────────────────────────────────────────────────────────
btn_rect = pygame.Rect(190, 270, 220, 55)

click_count = 0
clock = pygame.time.Clock()
running = True

while running:

    mouse_pos     = pygame.mouse.get_pos()
    mouse_pressed = pygame.mouse.get_pressed()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and btn_rect.collidepoint(event.pos):
                click_count += 1

    # ══════════════════════════════════════════════════════════════════
    #  ПОРЯДОК ОТРИСОВКИ ВАЖЕН: каждый следующий blit() рисует ПОВЕРХ.
    #  Думай об этом как о стопке листов бумаги.
    # ══════════════════════════════════════════════════════════════════

    # 1. Фон — самый нижний слой
    if bg_image:
        # blit(что_рисуем, куда) — (0, 0) значит левый верхний угол
        screen.blit(bg_image, (0, 0))
        # Затемняющий слой поверх фона — чтобы текст был читаемым
        # pygame.Surface без SRCALPHA не поддерживает прозрачность через fill,
        # поэтому используем set_alpha() — прозрачность всей поверхности.
        overlay = pygame.Surface((SCREEN_W, SCREEN_H))
        overlay.set_alpha(160)        # 0 = невидимый, 255 = непрозрачный
        overlay.fill((10, 10, 26))    # тёмный цвет
        screen.blit(overlay, (0, 0))
    else:
        screen.fill(BG_COLOR)

    # 2. Персонаж — поверх фона, справа
    if char_image:
        char_x = SCREEN_W - char_image.get_width() - 20
        char_y = SCREEN_H - char_image.get_height() - 10
        screen.blit(char_image, (char_x, char_y))

        # Подпись под персонажем
        name_surf = font_label.render("Тома Камидзё", True, GOLD_COLOR)
        name_rect = name_surf.get_rect(centerx=char_x + char_image.get_width() // 2,
                                       y=char_y - 22)
        screen.blit(name_surf, name_rect)

    # 3. Полупрозрачная панель меню — поверх фона, но под текстом
    screen.blit(panel, (30, 20))

    # 4. Заголовок
    title_surf = font_title.render("ТЕТРИС", True, TITLE_COLOR)
    title_rect = title_surf.get_rect(centerx=190, y=45)
    screen.blit(title_surf, title_rect)

    sub_surf = font_hint.render("A C A D E M Y   C I T Y", True, GOLD_COLOR)
    sub_rect = sub_surf.get_rect(centerx=190, y=100)
    screen.blit(sub_surf, sub_rect)

    pygame.draw.line(screen, TITLE_COLOR, (50, 125), (330, 125), 2)

    # 5. Кнопка — самый верхний слой
    hovering = btn_rect.collidepoint(mouse_pos)
    pressing = hovering and mouse_pressed[0]
    if pressing:
        color = BTN_CLICK
    elif hovering:
        color = BTN_HOVER
    else:
        color = BTN_COLOR

    pygame.draw.rect(screen, color, btn_rect, border_radius=12)
    btn_text = font_button.render("⚡  Начать игру", True, TEXT_COLOR)
    screen.blit(btn_text, btn_text.get_rect(center=btn_rect.center))

    # Счётчик нажатий
    if click_count > 0:
        cnt_surf = font_label.render(f"Нажато раз: {click_count}", True, GOLD_COLOR)
        screen.blit(cnt_surf, cnt_surf.get_rect(centerx=300, y=345))

    # Подсказка
    hint_surf = font_hint.render("Escape — закрыть", True, (100, 100, 100))
    screen.blit(hint_surf, hint_surf.get_rect(centerx=300, y=425))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
