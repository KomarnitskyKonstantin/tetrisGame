"""
characters.py — Персонажи с анимацией + инфо-панель уровня эспера.

ОТЛИЧИЕ ОТ tkinter-версии:
  В tkinter CharacterPanel использовал Canvas + after() для анимации.
  В pygame нет after() — анимация продвигается через update(dt) каждый кадр,
  а draw() рисует текущее состояние на Surface.

  PIL (Pillow) по-прежнему используется для загрузки GIF-файлов —
  pygame не умеет читать анимированные GIF. PIL загружает кадры,
  а pil_to_surf() конвертирует их в pygame.Surface.

  Swing-анимация (взмах битой Сатэн):
    play_swing_animation(callback) — запускает анимацию, сохраняет callback
    update(dt) — продвигает кадры, вызывает callback когда закончено
"""
import os
import math
import glob
import pygame
from config import IMAGES_DIR, CHAR_PANEL_WIDTH, CHAR_IMG_HEIGHT, ESPER_LEVELS

# ── Параметры анимации ──
ANIM_FPS = 30              # кадров в секунду для анимации персонажа
ANIM_INTERVAL_MS = 1000 // ANIM_FPS   # мс между кадрами (≈33 мс)
SPRITE_FPS = 6             # скорость смены кадров спрайта
BREATH_AMPLITUDE = 4       # амплитуда «дыхания» в пикселях
BREATH_SPEED = 2.0         # скорость дыхания

CHARACTER_MAP = {0: "level0", 1: "level1", 2: "level2",
                 3: "level3", 4: "level4", 5: "level5"}
CHARACTER_NAMES = {0: "Новичок", 1: "Ученик", 2: "Боец",
                   3: "Мастер", 4: "Элита", 5: "Акселератор"}

# ══════════════════════════════════════
#  Играбельные персонажи
# ══════════════════════════════════════

PLAYABLE_CHARACTERS = {
    0: [
        {"file": "saten", "name": "Сатэн Руико"},
        {"file": "touma", "name": "Тоума Камидзё"},
    ],
    1: [{"file": "level1", "name": "Ученик"}],
    2: [{"file": "level2", "name": "Боец"}],
    3: [{"file": "level3", "name": "Мастер"}],
    4: [{"file": "level4", "name": "Элита"}],
    5: [{"file": "level5", "name": "Акселератор"}],
}


def get_choices_for_level(level):
    choices = PLAYABLE_CHARACTERS.get(level, [])
    if not choices:
        f = CHARACTER_MAP.get(level, f"level{level}")
        n = CHARACTER_NAMES.get(level, f"Lv.{level}")
        return [{"file": f, "name": n}]
    return choices


def get_num_characters(level=0):
    return len(get_choices_for_level(level))


def get_char_file_by_index(char_index=0, level=0):
    choices = get_choices_for_level(level)
    idx = char_index % len(choices) if choices else 0
    return choices[idx]["file"] if choices else f"level{level}"


def get_char_name_by_index(char_index=0, level=0):
    choices = get_choices_for_level(level)
    idx = char_index % len(choices) if choices else 0
    return choices[idx]["name"] if choices else f"Lv.{level}"


def get_char_file(level=0, char_index=0):
    return get_char_file_by_index(char_index, level)


def get_char_name(level=0, char_index=0):
    return get_char_name_by_index(char_index, level)


# ══════════════════════════════════════
#  Конвертация PIL → pygame.Surface
# ══════════════════════════════════════

def pil_to_surf(pil_img):
    """
    Конвертировать PIL.Image в pygame.Surface.

    pygame.image.frombuffer() создаёт Surface из байтового массива.
    .convert_alpha() оптимизирует Surface для рисования с прозрачностью.
    """
    pil_img = pil_img.convert("RGBA")
    data = pil_img.tobytes()
    return pygame.image.frombuffer(data, pil_img.size, "RGBA").convert_alpha()


def _scale_pil(img, max_w, max_h):
    """Масштабировать PIL.Image с сохранением пропорций."""
    from PIL import Image
    ratio = min(max_w / img.width, max_h / img.height)
    return img.resize((max(1, int(img.width * ratio)),
                       max(1, int(img.height * ratio))), Image.LANCZOS)


def _load_frames(base_name, max_w=CHAR_PANEL_WIDTH, max_h=CHAR_IMG_HEIGHT):
    """
    Загрузить кадры анимации персонажа.
    Возвращает список pygame.Surface.

    Приоритет:
    1. GIF-файл (многокадровая анимация)
    2. Серия файлов *_frame*
    3. Одиночный PNG/JPG/JPEG
    """
    try:
        from PIL import Image
    except ImportError:
        return []

    # Попробовать GIF
    gif_path = os.path.join(IMAGES_DIR, f"{base_name}.gif")
    if os.path.exists(gif_path):
        try:
            gif = Image.open(gif_path)
            frames = []
            for i in range(getattr(gif, 'n_frames', 1)):
                gif.seek(i)
                scaled = _scale_pil(gif.convert("RGBA"), max_w, max_h)
                frames.append(pil_to_surf(scaled))
            if frames:
                return frames
        except Exception:
            pass

    # Попробовать серию кадров
    frame_files = sorted(glob.glob(os.path.join(IMAGES_DIR, f"{base_name}_frame*")))
    if frame_files:
        frames = []
        for fp in frame_files:
            try:
                from PIL import Image
                img = Image.open(fp).convert("RGBA")
                frames.append(pil_to_surf(_scale_pil(img, max_w, max_h)))
            except Exception:
                continue
        if frames:
            return frames

    # Попробовать статичное изображение
    for ext in (".png", ".jpg", ".jpeg"):
        path = os.path.join(IMAGES_DIR, f"{base_name}{ext}")
        if os.path.exists(path):
            try:
                from PIL import Image
                img = Image.open(path).convert("RGBA")
                return [pil_to_surf(_scale_pil(img, max_w, max_h))]
            except Exception:
                continue

    return []


# ══════════════════════════════════════
#  Панель персонажа (игровая)
# ══════════════════════════════════════

class CharacterPanel:
    """
    Панель персонажа — показывает анимированный спрайт + информацию об уровне.

    ОТЛИЧИЕ ОТ tkinter-версии:
      Раньше: Canvas + after(ANIM_INTERVAL, _animate) — рекурсивные таймеры
      Теперь: update(dt) продвигает анимацию, draw() рисует текущий кадр

      Вся анимация привязана ко времени (dt), а не к таймерам tkinter.
    """

    def __init__(self, esper_level, records_mgr, char_index=0):
        self.records_mgr = records_mgr
        self.current_level = esper_level
        self._char_file = ""
        self._frames = []        # список pygame.Surface (кадры анимации)
        self._frame_idx = 0      # текущий кадр
        self._anim_timer = 0     # накопленное время (мс) с последней смены кадра
        self._sprite_timer = 0   # счётчик для замедления смены кадров спрайта
        self._tick_count = 0     # общий счётчик тиков (для дыхания)
        self._time_sec = 0.0     # время в секундах (для синусоиды дыхания)

        # Swing-анимация
        self._swing_frames = []
        self._swing_durations = []
        self._swing_idx = 0
        self._swing_timer = 0
        self._is_swinging = False
        self._swing_callback = None

        # Шрифты
        self._font_esper = pygame.font.SysFont("Georgia", 12, bold=True)
        self._font_next = pygame.font.SysFont("Arial", 10)
        self._font_name = pygame.font.SysFont("Georgia", 13, bold=True)
        self._font_placeholder = pygame.font.SysFont("Arial", 36)
        self._font_lv = pygame.font.SysFont("Consolas", 14, bold=True)

        self.set_character(char_index, esper_level)

    def set_character(self, char_index, level=0):
        """Установить персонажа и загрузить его кадры."""
        self._char_index = char_index
        base = get_char_file_by_index(char_index, level)
        self._char_file = base
        self._char_name = get_char_name_by_index(char_index, level)
        # Загружаем кадры анимации (список pygame.Surface)
        self._frames = _load_frames(base)
        self._frame_idx = 0
        self._anim_timer = 0
        self._sprite_timer = 0
        # Сбросить кэш swing-анимации при смене персонажа
        self._swing_frames = []
        self._swing_durations = []

    def update_level(self, level, score=0, level_score=0, boss_active=False):
        """Обновить отображаемый уровень эспера."""
        self.current_level = level
        self._level_score = level_score
        self._score = score
        self._boss_active = boss_active

    def update_score(self, level, score, level_score=0, boss_active=False):
        """Обновить только очки (без перезагрузки персонажа)."""
        self.update_level(level, score, level_score, boss_active)

    def update(self, dt):
        """
        Продвинуть анимацию.

        dt — миллисекунды с прошлого кадра (delta time).

        БЫЛО (tkinter): after(ANIM_INTERVAL, _animate) — tkinter вызывал каждые 33мс
        СТАЛО (pygame): сами считаем время и решаем когда менять кадр
        """
        self._time_sec += dt / 1000.0

        if self._is_swinging:
            # Обновить swing-анимацию
            self._swing_timer += dt
            if self._swing_frames:
                delay = self._swing_durations[self._swing_idx] if self._swing_durations else 70
                if self._swing_timer >= delay:
                    self._swing_timer = 0
                    self._swing_idx += 1
                    if self._swing_idx >= len(self._swing_frames):
                        # Swing-анимация закончилась
                        self._is_swinging = False
                        self._swing_idx = 0
                        cb = self._swing_callback
                        self._swing_callback = None
                        if cb:
                            cb()
        else:
            # Обновить обычную анимацию спрайта
            if len(self._frames) > 1:
                frames_per_sprite = max(1, ANIM_FPS // SPRITE_FPS)
                ms_per_sprite = frames_per_sprite * ANIM_INTERVAL_MS
                self._anim_timer += dt
                if self._anim_timer >= ms_per_sprite:
                    self._anim_timer = 0
                    self._frame_idx = (self._frame_idx + 1) % len(self._frames)

    def draw(self, screen, panel_x, panel_y, panel_w, panel_h,
             score=0, level_score=0, boss_active=False):
        """
        Нарисовать панель персонажа на экране.

        БЫЛО (tkinter): _animate() рисовала в Canvas через create_image()
        СТАЛО (pygame): draw() рисует на Surface через screen.blit()

        panel_x, panel_y — левый верхний угол панели на экране
        panel_w, panel_h — ширина и высота панели
        """
        # Фон панели
        pygame.draw.rect(screen, (10, 10, 26),
                         (panel_x, panel_y, panel_w, panel_h))

        # ── Текст уровня эспера ──
        lvl = ESPER_LEVELS.get(self.current_level, {})
        esper_text = f"Вы сейчас Эспер\nуровня {self.current_level}"
        ty = panel_y + 8
        for line in esper_text.split("\n"):
            s = self._font_esper.render(line, True, (0, 212, 255))
            screen.blit(s, (panel_x + panel_w // 2 - s.get_width() // 2, ty))
            ty += s.get_height() + 2

        # ── Подсказка «до босса» ──
        ty += 2
        if boss_active:
            hint = "БОСС-РАУНД!"
            hint_color = (255, 68, 68)
        else:
            ns = lvl.get("next_score")
            if ns is not None:
                left = max(0, ns - level_score)
                hint = f"До босса: {left:,}"
                hint_color = (136, 136, 136)
            else:
                rec = self.records_mgr.get_record_score()
                left = max(0, rec - score)
                if left > 0:
                    hint = f"До рекорда: {left:,}"
                    hint_color = (136, 136, 136)
                else:
                    hint = "Лучший в Академ. Сити!"
                    hint_color = (255, 215, 0)

        hint_surf = self._font_next.render(hint, True, hint_color)
        screen.blit(hint_surf, (panel_x + panel_w // 2 - hint_surf.get_width() // 2, ty))

        # ── Изображение персонажа ──
        img_y = panel_y + 65    # Y начала изображения
        img_h = CHAR_IMG_HEIGHT  # высота области изображения
        cx = panel_x + panel_w // 2
        cy = img_y + img_h // 2

        # Дыхательная анимация: синусоида по времени
        t = self._time_sec
        by = math.sin(t * BREATH_SPEED * 2 * math.pi) * BREATH_AMPLITUDE
        bx = math.sin(t * BREATH_SPEED * math.pi + 0.5) * (BREATH_AMPLITUDE * 0.3)

        if self._is_swinging and self._swing_frames:
            # Swing-анимация Сатэн
            frame_surf = self._swing_frames[min(self._swing_idx, len(self._swing_frames) - 1)]
            fx = cx - frame_surf.get_width() // 2
            fy = cy - frame_surf.get_height() // 2
            screen.blit(frame_surf, (fx, fy))
        elif self._frames:
            # Обычная анимация персонажа
            frame_surf = self._frames[self._frame_idx]
            fx = int(cx + bx - frame_surf.get_width() // 2)
            fy = int(cy + by - frame_surf.get_height() // 2)
            screen.blit(frame_surf, (fx, fy))

            # Частицы (орбитальные точки вокруг персонажа)
            for i in range(3):
                a = t * 1.5 + i * 2.094
                pr = 60 + math.sin(t * 2 + i) * 15
                px = cx + math.cos(a) * pr
                py = cy + math.sin(a) * pr + by
                ps = max(1, int(1.5 + math.sin(t * 3 + i * 1.5)))
                pygame.draw.circle(screen, (51, 68, 102), (int(px), int(py)), ps)
        else:
            # Заглушка (нет изображения)
            self._draw_placeholder(screen, cx, cy, t)

        # ── Имя персонажа ──
        name_y = img_y + img_h + 5
        name_surf = self._font_name.render(self._char_name, True, (255, 215, 0))
        screen.blit(name_surf, (panel_x + panel_w // 2 - name_surf.get_width() // 2, name_y))

    def _draw_placeholder(self, screen, cx, cy, t):
        """Нарисовать заглушку если нет изображения персонажа."""
        lv = self.current_level
        r = int(50 + math.sin(t * BREATH_SPEED * 2 * math.pi) * 5)
        colors = [(26,58,92),(26,74,60),(58,26,92),(92,58,26),(26,92,92),(92,26,58)]
        color = colors[lv % len(colors)]
        pygame.draw.circle(screen, color, (cx, cy), r)
        pygame.draw.circle(screen, (68, 68, 68), (cx, cy), r, 2)

        # Орбитальные точки
        for i in range(4):
            a = t * 1.2 + i * math.pi / 2
            ox = int(cx + math.cos(a) * (r + 15))
            oy = int(cy + math.sin(a) * (r + 15))
            pygame.draw.circle(screen, (255, 215, 0), (ox, oy), 3)

        # Буква уровня
        icons = ["N", "F", "L", "M", "E", "A"]
        icon_surf = self._font_placeholder.render(icons[lv % len(icons)], True, (255, 255, 255))
        screen.blit(icon_surf, (cx - icon_surf.get_width() // 2,
                                cy - 5 + int(math.sin(t * 2) * 3) - icon_surf.get_height() // 2))

        lv_surf = self._font_lv.render(f"Lv.{lv}", True, (136, 136, 136))
        screen.blit(lv_surf, (cx - lv_surf.get_width() // 2, cy + 45))

    def play_swing_animation(self, callback=None):
        """
        Запустить анимацию взмаха (saten_swing.gif).

        БЫЛО (tkinter): after() вызывал _play_swing_frame каждые N мс
        СТАЛО (pygame): устанавливаем флаг _is_swinging=True,
                        update() сам продвигает кадры по dt
        """
        if not self._swing_frames:
            # Загрузить кадры swing (с кэшированием)
            base = getattr(self, '_char_file', 'saten')
            swing_name = f"{base}_swing"
            try:
                from PIL import Image
                gif_path = os.path.join(IMAGES_DIR, f"{swing_name}.gif")
                if os.path.exists(gif_path):
                    gif = Image.open(gif_path)
                    for i in range(gif.n_frames):
                        gif.seek(i)
                        scaled = _scale_pil(gif.convert("RGBA"),
                                            CHAR_PANEL_WIDTH, CHAR_IMG_HEIGHT)
                        self._swing_frames.append(pil_to_surf(scaled))
                        self._swing_durations.append(gif.info.get('duration', 70))
            except Exception:
                pass

        if not self._swing_frames:
            # Нет GIF — сразу вызываем callback
            if callback:
                callback()
            return

        # Запускаем swing-анимацию
        self._is_swinging = True
        self._swing_idx = 0
        self._swing_timer = 0
        self._swing_callback = callback


# ══════════════════════════════════════
#  Превью персонажа для меню
# ══════════════════════════════════════

MENU_PREVIEW_W = 220
MENU_PREVIEW_H = 320


def _load_preview_frames(base_name):
    """Загрузить кадры для превью меню (pygame.Surface)."""
    return _load_frames(base_name, MENU_PREVIEW_W, MENU_PREVIEW_H)


class MenuCharacterPreview:
    """
    Превью персонажа в меню: анимированный спрайт + кнопки смены персонажа.

    В pygame-версии нет отдельного окна — это часть экрана меню.
    Рисуется через draw(), обновляется через update().
    """

    def __init__(self, x, y, esper_level=0):
        # Позиция превью на экране
        self._x = x
        self._y = y
        self.current_level = esper_level
        self.char_index = 0
        self._frames_cache = {}   # кэш кадров: base_name → [pygame.Surface]
        self._frames = []         # текущие кадры
        self._frame_idx = 0
        self._anim_timer = 0
        self._time_sec = 0.0

        # Кнопки «◀» и «▶»
        btn_y = y + MENU_PREVIEW_H + 40
        self._btn_left = pygame.Rect(x, btn_y, 40, 36)
        self._btn_right = pygame.Rect(x + MENU_PREVIEW_W - 40, btn_y, 40, 36)

        # Шрифты
        self._font_name = pygame.font.SysFont("Georgia", 16, bold=True)
        self._font_btn = pygame.font.SysFont("Arial", 16, bold=True)
        self._font_counter = pygame.font.SysFont("Consolas", 13)
        self._font_title = pygame.font.SysFont("Arial", 11)
        self._font_placeholder = pygame.font.SysFont("Arial", 44)
        self._font_lv = pygame.font.SysFont("Consolas", 16, bold=True)

        self._apply()

    def set_level(self, level):
        """Сменить уровень (обновить список персонажей)."""
        if level != self.current_level:
            self.current_level = level
            self.char_index = 0
            self._apply()

    def get_char_index(self):
        return self.char_index

    def handle_events(self, events):
        """Обработать клики по кнопкам ◀ ▶."""
        for event in events:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                total = get_num_characters(self.current_level)
                if total > 1:
                    if self._btn_left.collidepoint(event.pos):
                        self.char_index = (self.char_index - 1) % total
                        self._apply()
                    elif self._btn_right.collidepoint(event.pos):
                        self.char_index = (self.char_index + 1) % total
                        self._apply()

    def _apply(self):
        """Загрузить кадры для текущего персонажа."""
        base = get_char_file_by_index(self.char_index, self.current_level)
        if base not in self._frames_cache:
            self._frames_cache[base] = _load_preview_frames(base)
        self._frames = self._frames_cache[base]
        self._frame_idx = 0
        self._anim_timer = 0

    def update(self, dt):
        """Продвинуть анимацию превью."""
        self._time_sec += dt / 1000.0
        if len(self._frames) > 1:
            frames_per_sprite = max(1, ANIM_FPS // SPRITE_FPS)
            ms_per_sprite = frames_per_sprite * ANIM_INTERVAL_MS
            self._anim_timer += dt
            if self._anim_timer >= ms_per_sprite:
                self._anim_timer = 0
                self._frame_idx = (self._frame_idx + 1) % len(self._frames)

    def draw(self, screen):
        """Нарисовать превью персонажа."""
        x, y = self._x, self._y
        t = self._time_sec
        cx = x + MENU_PREVIEW_W // 2
        cy = y + MENU_PREVIEW_H // 2

        # Фон области
        pygame.draw.rect(screen, (22, 33, 62), (x, y, MENU_PREVIEW_W, MENU_PREVIEW_H),
                         border_radius=8)

        # Заголовок «Персонаж»
        title_s = self._font_title.render("Персонаж", True, (136, 136, 136))
        screen.blit(title_s, (cx - title_s.get_width() // 2, y + 5))

        if self._frames:
            # Дыхательная анимация
            by = math.sin(t * BREATH_SPEED * 2 * math.pi) * 3
            frame_surf = self._frames[self._frame_idx]
            fx = cx - frame_surf.get_width() // 2
            fy = int(cy + by - frame_surf.get_height() // 2)
            screen.blit(frame_surf, (fx, fy))
        else:
            # Заглушка
            lv = self.current_level
            r = int(60 + math.sin(t * 2) * 4)
            colors = [(26,58,92),(26,74,60),(58,26,92),(92,58,26),(26,92,92),(92,26,58)]
            pygame.draw.circle(screen, colors[lv % len(colors)], (cx, cy), r)
            pygame.draw.circle(screen, (68, 68, 68), (cx, cy), r, 2)
            icons = ["N", "F", "L", "M", "E", "A"]
            bob = int(math.sin(t * 2) * 3)
            icon_s = self._font_placeholder.render(icons[lv % len(icons)], True, (255, 255, 255))
            screen.blit(icon_s, (cx - icon_s.get_width() // 2,
                                 cy - 5 + bob - icon_s.get_height() // 2))
            lv_s = self._font_lv.render(f"Lv.{lv}", True, (136, 136, 136))
            screen.blit(lv_s, (cx - lv_s.get_width() // 2, cy + 55))

        # Имя персонажа
        name = get_char_name_by_index(self.char_index, self.current_level)
        name_s = self._font_name.render(name, True, (255, 215, 0))
        screen.blit(name_s, (cx - name_s.get_width() // 2, y + MENU_PREVIEW_H + 8))

        # Кнопки ◀ ▶
        total = get_num_characters(self.current_level)
        if total > 1:
            mouse = pygame.mouse.get_pos()
            for btn_rect, label in [(self._btn_left, "<"), (self._btn_right, ">")]:
                hover = btn_rect.collidepoint(mouse)
                bg = (68, 78, 100) if hover else (44, 62, 80)
                pygame.draw.rect(screen, bg, btn_rect, border_radius=6)
                s = self._font_btn.render(label, True, (255, 215, 0))
                screen.blit(s, (btn_rect.centerx - s.get_width() // 2,
                                btn_rect.centery - s.get_height() // 2))

            # Счётчик
            counter_s = self._font_counter.render(
                f"{self.char_index + 1}/{total}", True, (136, 136, 136))
            screen.blit(counter_s, (cx - counter_s.get_width() // 2,
                                    self._btn_left.centery - counter_s.get_height() // 2))
