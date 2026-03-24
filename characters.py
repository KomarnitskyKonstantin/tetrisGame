"""
characters.py — Персонажи с анимацией + инфо-панель уровня эспера.
"""
import os, math, glob
import tkinter as tk
from config import IMAGES_DIR, CHAR_PANEL_WIDTH, CHAR_IMG_HEIGHT, font_sc, sc, ESPER_LEVELS

ANIM_FPS = 30
ANIM_INTERVAL = 1000 // ANIM_FPS
SPRITE_FPS = 6
BREATH_AMPLITUDE = sc(4)
BREATH_SPEED = 2.0

CHARACTER_MAP = {0: "level0", 1: "level1", 2: "level2",
                 3: "level3", 4: "level4", 5: "level5"}
CHARACTER_NAMES = {0: "Новичок", 1: "Ученик", 2: "Боец",
                   3: "Мастер", 4: "Элита", 5: "Акселератор"}

# ══════════════════════════════════════
#  Выбор персонажа на уровне
# ══════════════════════════════════════
# Если на уровне несколько персонажей — игрок выбирает в меню.
# Формат: уровень → список {"file": "имя_файла", "name": "Имя"}
# Если на уровне один персонаж — просто один элемент в списке.
#
# КАК ДОБАВИТЬ ВЫБОР:
# Допиши ещё один dict в список нужного уровня.
# Положи картинку в assets/images/.

CHARACTER_CHOICES = {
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


def get_choices(level):
    """Получить список персонажей для уровня."""
    choices = CHARACTER_CHOICES.get(level, [])
    if not choices:
        # fallback на старый CHARACTER_MAP
        f = CHARACTER_MAP.get(level, f"level{level}")
        n = CHARACTER_NAMES.get(level, f"Lv.{level}")
        return [{"file": f, "name": n}]
    return choices


def get_char_file(level, char_index=0):
    """Получить имя файла персонажа по уровню и индексу выбора."""
    choices = get_choices(level)
    idx = char_index % len(choices) if choices else 0
    return choices[idx]["file"] if choices else f"level{level}"


def get_char_name(level, char_index=0):
    """Получить имя персонажа по уровню и индексу выбора."""
    choices = get_choices(level)
    idx = char_index % len(choices) if choices else 0
    return choices[idx]["name"] if choices else f"Lv.{level}"

def _scale_image(img, max_w, max_h):
    from PIL import Image
    ratio = min(max_w / img.width, max_h / img.height)
    return img.resize((max(1, int(img.width*ratio)), max(1, int(img.height*ratio))), Image.LANCZOS)

def _load_frames(base_name):
    try:
        from PIL import Image
    except ImportError:
        return []
    gif_path = os.path.join(IMAGES_DIR, f"{base_name}.gif")
    if os.path.exists(gif_path):
        try:
            gif = Image.open(gif_path)
            frames = []
            for i in range(getattr(gif, 'n_frames', 1)):
                gif.seek(i)
                frames.append(_scale_image(gif.convert("RGBA"), CHAR_PANEL_WIDTH, CHAR_IMG_HEIGHT))
            if frames: return frames
        except Exception: pass
    frame_files = sorted(glob.glob(os.path.join(IMAGES_DIR, f"{base_name}_frame*")))
    if frame_files:
        frames = []
        for fp in frame_files:
            try:
                from PIL import Image
                frames.append(_scale_image(Image.open(fp).convert("RGBA"), CHAR_PANEL_WIDTH, CHAR_IMG_HEIGHT))
            except Exception: continue
        if frames: return frames
    for ext in (".png", ".jpg", ".jpeg"):
        path = os.path.join(IMAGES_DIR, f"{base_name}{ext}")
        if os.path.exists(path):
            try:
                from PIL import Image
                return [_scale_image(Image.open(path).convert("RGBA"), CHAR_PANEL_WIDTH, CHAR_IMG_HEIGHT)]
            except Exception: continue
    return []


class CharacterPanel:
    def __init__(self, parent, root, esper_level, records_mgr):
        self.root = root
        self.records_mgr = records_mgr
        self.current_level = -1
        self._pil_frames = []
        self._tk_frames = []
        self._frame_idx = 0
        self._tick_count = 0
        self._sprite_tick = 0
        self._anim_id = None
        if not hasattr(root, '_char_photos'):
            root._char_photos = []

        self.frame = tk.Frame(parent, bg="#0a0a1a", width=CHAR_PANEL_WIDTH)
        self.frame.pack(side="left", fill="y", padx=(sc(10), 0))
        self.frame.pack_propagate(False)

        # ── инфо уровня ──
        self.lbl_esper = tk.Label(self.frame, text="", font=("Georgia", font_sc(10), "bold"),
                                  fg="#00d4ff", bg="#0a0a1a", wraplength=CHAR_PANEL_WIDTH - sc(10),
                                  justify="center")
        self.lbl_esper.pack(pady=(sc(8), sc(2)))
        self.lbl_next = tk.Label(self.frame, text="", font=("Arial", font_sc(8)),
                                 fg="#888", bg="#0a0a1a", wraplength=CHAR_PANEL_WIDTH - sc(10),
                                 justify="center")
        self.lbl_next.pack(pady=(0, sc(5)))

        # ── canvas для картинки ──
        self.canvas = tk.Canvas(self.frame, width=CHAR_PANEL_WIDTH, height=CHAR_IMG_HEIGHT,
                                bg="#0a0a1a", highlightthickness=0)
        self.canvas.pack(pady=(0, sc(5)))

        self.lbl_name = tk.Label(self.frame, text="", font=("Georgia", font_sc(11), "bold"),
                                 fg="#ffd700", bg="#0a0a1a")
        self.lbl_name.pack(pady=(0, sc(5)))

        self.set_level(esper_level, 0, 0)

    def set_level(self, level, score=0, char_index=0):
        """Обновить персонажа и текст уровня."""
        self._update_esper_info(level, score)
        cache_key = (level, char_index)
        if cache_key == (self.current_level, getattr(self, '_char_index', -1)):
            return
        self.current_level = level
        self._char_index = char_index
        self._stop_anim()
        base = get_char_file(level, char_index)
        self._pil_frames = _load_frames(base)
        self._tk_frames = []
        self._frame_idx = 0
        self._tick_count = 0
        self._sprite_tick = 0
        if self._pil_frames:
            from PIL import ImageTk
            for pil_img in self._pil_frames:
                photo = ImageTk.PhotoImage(pil_img)
                self._tk_frames.append(photo)
                self.root._char_photos.append(photo)
        self.lbl_name.config(text=get_char_name(level, char_index))
        self._start_anim()

    def update_score(self, level, score):
        """Обновить только текст (без перезагрузки картинки)."""
        self._update_esper_info(level, score)

    def _update_esper_info(self, level, score):
        lvl = ESPER_LEVELS.get(level, {})
        self.lbl_esper.config(text=f"Вы сейчас Эспер\nуровня {level}")
        ns = lvl.get("next_score")
        if ns is not None:
            left = max(0, ns - score)
            self.lbl_next.config(text=f"Для повышения уровня\nнужно очков: {left:,}")
        else:
            rec = self.records_mgr.get_record_score()
            left = max(0, rec - score)
            if left > 0:
                self.lbl_next.config(text=f"Чтобы стать лучшим\nв Академия Сити: {left:,}")
            else:
                self.lbl_next.config(text="Вы лучший\nв Академия Сити! 🏆")

    def _start_anim(self):
        self._animate()

    def _stop_anim(self):
        if self._anim_id:
            try: self.canvas.after_cancel(self._anim_id)
            except Exception: pass
            self._anim_id = None

    def _animate(self):
        if not self.frame.winfo_exists(): return
        self._tick_count += 1
        cv = self.canvas
        cv.delete("all")
        cx, cy = CHAR_PANEL_WIDTH // 2, CHAR_IMG_HEIGHT // 2
        if self._tk_frames:
            if len(self._tk_frames) > 1:
                self._sprite_tick += 1
                if self._sprite_tick >= max(1, ANIM_FPS // SPRITE_FPS):
                    self._sprite_tick = 0
                    self._frame_idx = (self._frame_idx + 1) % len(self._tk_frames)
            photo = self._tk_frames[self._frame_idx]
            t = self._tick_count / ANIM_FPS
            by = math.sin(t * BREATH_SPEED * 2 * math.pi) * BREATH_AMPLITUDE
            bx = math.sin(t * BREATH_SPEED * math.pi + 0.5) * (BREATH_AMPLITUDE * 0.3)
            cv.create_image(cx + bx, cy + by, anchor="center", image=photo)
            for i in range(3):
                a = t * 1.5 + i * 2.094
                pr = sc(60) + math.sin(t * 2 + i) * sc(15)
                px, py = cx + math.cos(a)*pr, cy + math.sin(a)*pr + by
                ps = 1.5 + math.sin(t*3 + i*1.5)
                cv.create_oval(px-ps, py-ps, px+ps, py+ps, fill="#334466", outline="")
        else:
            self._draw_placeholder(cx, cy)
        self._anim_id = cv.after(ANIM_INTERVAL, self._animate)

    def _draw_placeholder(self, cx, cy):
        cv = self.canvas
        t = self._tick_count / ANIM_FPS
        lv = self.current_level
        r = sc(50) + math.sin(t * BREATH_SPEED * 2 * math.pi) * sc(5)
        colors = ["#1a3a5c","#1a4a3c","#3a1a5c","#5c3a1a","#1a5c5c","#5c1a3a"]
        cv.create_oval(cx-r, cy-r, cx+r, cy+r, fill=colors[lv % len(colors)], outline="#444", width=2)
        for i in range(4):
            a = t*1.2 + i*math.pi/2
            ox, oy = cx + math.cos(a)*(r+sc(15)), cy + math.sin(a)*(r+sc(15))
            cv.create_oval(ox-3, oy-3, ox+3, oy+3, fill="#ffd700", outline="")
        icons = ["🌱","🔥","⚡","💎","🌟","👑"]
        cv.create_text(cx, cy-sc(5)+math.sin(t*2)*3, text=icons[lv%len(icons)], font=("Arial", font_sc(36)))
        cv.create_text(cx, cy+sc(45), text=f"Lv.{lv}", font=("Consolas", font_sc(14), "bold"), fill="#888")
        cv.create_rectangle(5, 5, CHAR_PANEL_WIDTH-5, CHAR_IMG_HEIGHT-5, outline="#222", width=1, dash=(3,3))

    # ══════════════════════════════════════
    #  Анимация взмаха (для способности)
    # ══════════════════════════════════════
    def play_swing_animation(self, callback=None):
        """
        Проиграть анимацию взмаха (saten_swing.gif) один раз,
        потом вызвать callback и вернуться к обычной анимации.
        """
        self._stop_anim()

        # загрузить кадры свинга (с кэшем)
        if not hasattr(self, '_swing_frames'):
            self._swing_frames = []
            self._swing_durations = []
            base = get_char_file(self.current_level, getattr(self, '_char_index', 0))
            swing_name = f"{base}_swing"
            try:
                from PIL import Image, ImageTk
                gif_path = os.path.join(IMAGES_DIR, f"{swing_name}.gif")
                if os.path.exists(gif_path):
                    gif = Image.open(gif_path)
                    for i in range(gif.n_frames):
                        gif.seek(i)
                        scaled = _scale_image(gif.convert("RGBA"),
                                              CHAR_PANEL_WIDTH, CHAR_IMG_HEIGHT)
                        photo = ImageTk.PhotoImage(scaled)
                        self._swing_frames.append(photo)
                        self._swing_durations.append(gif.info.get('duration', 70))
                        self.root._char_photos.append(photo)
            except Exception:
                pass

        if not self._swing_frames:
            # нет GIF — сразу callback
            if callback:
                callback()
            self._start_anim()
            return

        self._swing_callback = callback
        self._swing_idx = 0
        self._play_swing_frame()

    def _play_swing_frame(self):
        """Один кадр анимации взмаха."""
        if not self.frame.winfo_exists():
            return
        if self._swing_idx >= len(self._swing_frames):
            # анимация закончилась — callback + вернуть обычную анимацию
            cb = self._swing_callback
            self._swing_callback = None
            self._start_anim()
            if cb:
                cb()
            return

        cv = self.canvas
        cv.delete("all")
        cx, cy = CHAR_PANEL_WIDTH // 2, CHAR_IMG_HEIGHT // 2
        photo = self._swing_frames[self._swing_idx]
        cv.create_image(cx, cy, anchor="center", image=photo)

        delay = self._swing_durations[self._swing_idx]
        self._swing_idx += 1
        self._anim_id = cv.after(delay, self._play_swing_frame)


# ══════════════════════════════════════
#  Превью персонажа для меню
# ══════════════════════════════════════

MENU_PREVIEW_W = sc(280)
MENU_PREVIEW_H = sc(400)


def _load_preview_image(root, base_name):
    """Загрузить одну картинку для превью (уменьшенную)."""
    try:
        from PIL import Image, ImageTk
    except ImportError:
        return None
    for ext in (".png", ".jpg", ".jpeg", ".gif"):
        path = os.path.join(IMAGES_DIR, f"{base_name}{ext}")
        if os.path.exists(path):
            try:
                img = Image.open(path).convert("RGBA")
                img = _scale_image(img, MENU_PREVIEW_W, MENU_PREVIEW_H)
                photo = ImageTk.PhotoImage(img)
                if not hasattr(root, '_menu_photos'):
                    root._menu_photos = []
                root._menu_photos.append(photo)
                return photo
            except Exception:
                continue
    # спрайт-кадры
    frame_files = sorted(glob.glob(os.path.join(IMAGES_DIR, f"{base_name}_frame*")))
    if frame_files:
        try:
            from PIL import Image, ImageTk
            img = Image.open(frame_files[0]).convert("RGBA")
            img = _scale_image(img, MENU_PREVIEW_W, MENU_PREVIEW_H)
            photo = ImageTk.PhotoImage(img)
            if not hasattr(root, '_menu_photos'):
                root._menu_photos = []
            root._menu_photos.append(photo)
            return photo
        except Exception:
            pass
    return None


class MenuCharacterPreview:
    """
    Превью персонажа в меню. Если на уровне несколько персонажей —
    показывает стрелки ◀▶ для выбора.
    """

    def __init__(self, parent, root, esper_level):
        self.root = root
        self.current_level = -1
        self.char_index = 0
        self._photo_cache = {}

        self.frame = tk.Frame(parent, bg="#16213e", width=MENU_PREVIEW_W + sc(40))
        self.frame.pack(fill="both", expand=True, pady=(0, sc(10)))
        self.frame.pack_propagate(False)

        # ── заголовок ──
        self.lbl_title = tk.Label(self.frame, text="Персонаж",
                                  font=("Arial", font_sc(9)), fg="#888", bg="#16213e")
        self.lbl_title.pack(pady=(sc(5), 0))

        # ── canvas ──
        self.canvas = tk.Canvas(self.frame, width=MENU_PREVIEW_W, height=MENU_PREVIEW_H,
                                bg="#16213e", highlightthickness=0)
        self.canvas.pack(pady=(sc(3), sc(2)))

        # ── имя ──
        self.lbl_name = tk.Label(self.frame, text="", font=("Georgia", font_sc(14), "bold"),
                                 fg="#ffd700", bg="#16213e")
        self.lbl_name.pack(pady=(sc(3), sc(2)))

        # ── кнопки выбора ──
        self.btn_frame = tk.Frame(self.frame, bg="#16213e")
        self.btn_frame.pack(pady=(0, sc(8)))
        self.btn_left = tk.Button(self.btn_frame, text="◀", font=("Arial", font_sc(14), "bold"),
                                  bg="#2c3e50", fg="#ffd700", relief="flat", padx=sc(10),
                                  command=lambda: self._switch(-1))
        self.btn_left.pack(side="left", padx=sc(5))
        self.lbl_counter = tk.Label(self.btn_frame, text="", font=("Consolas", font_sc(12)),
                                    fg="#888", bg="#16213e")
        self.lbl_counter.pack(side="left", padx=sc(5))
        self.btn_right = tk.Button(self.btn_frame, text="▶", font=("Arial", font_sc(14), "bold"),
                                   bg="#2c3e50", fg="#ffd700", relief="flat", padx=sc(10),
                                   command=lambda: self._switch(1))
        self.btn_right.pack(side="left", padx=sc(5))

        self._tick_count = 0
        self._anim_id = None

        self.set_level(esper_level)

    def set_level(self, level):
        """Обновить при смене уровня. Сбрасывает выбор на первого персонажа."""
        self.current_level = level
        self.char_index = 0
        self._apply()

    def get_char_index(self):
        """Вернуть текущий выбранный индекс персонажа."""
        return self.char_index

    def _switch(self, delta):
        """Переключить персонажа ◀ / ▶."""
        choices = get_choices(self.current_level)
        if len(choices) <= 1:
            return
        self.char_index = (self.char_index + delta) % len(choices)
        self._apply()

    def _apply(self):
        """Применить текущий выбор: обновить картинку и подписи."""
        self._stop_anim()
        self._tick_count = 0

        level = self.current_level
        idx = self.char_index
        choices = get_choices(level)

        # имя
        self.lbl_name.config(text=get_char_name(level, idx))

        # показать/скрыть кнопки
        if len(choices) > 1:
            self.btn_frame.pack(pady=(0, sc(5)))
            self.lbl_counter.config(text=f"{idx + 1}/{len(choices)}")
        else:
            self.btn_frame.pack_forget()

        # загрузить картинку
        base = get_char_file(level, idx)
        if base not in self._photo_cache:
            self._photo_cache[base] = _load_preview_image(self.root, base)
        self._photo = self._photo_cache[base]

        self._start_anim()

    def _start_anim(self):
        self._animate()

    def _stop_anim(self):
        if self._anim_id:
            try:
                self.canvas.after_cancel(self._anim_id)
            except Exception:
                pass
            self._anim_id = None

    def _animate(self):
        if not self.frame.winfo_exists():
            return
        self._tick_count += 1
        cv = self.canvas
        cv.delete("all")
        cx, cy = MENU_PREVIEW_W // 2, MENU_PREVIEW_H // 2
        t = self._tick_count / ANIM_FPS

        if self._photo:
            by = math.sin(t * BREATH_SPEED * 2 * math.pi) * sc(3)
            cv.create_image(cx, cy + by, anchor="center", image=self._photo)
        else:
            lv = self.current_level
            r = sc(60) + math.sin(t * 2) * sc(4)
            colors = ["#1a3a5c", "#1a4a3c", "#3a1a5c", "#5c3a1a", "#1a5c5c", "#5c1a3a"]
            cv.create_oval(cx-r, cy-r, cx+r, cy+r,
                           fill=colors[lv % len(colors)], outline="#444", width=2)
            icons = ["🌱", "🔥", "⚡", "💎", "🌟", "👑"]
            bob = math.sin(t * 2) * 3
            cv.create_text(cx, cy - sc(5) + bob, text=icons[lv % len(icons)],
                           font=("Arial", font_sc(42)))
            cv.create_text(cx, cy + sc(50), text=f"Lv.{lv}",
                           font=("Consolas", font_sc(16), "bold"), fill="#888")

        self._anim_id = cv.after(ANIM_INTERVAL, self._animate)
