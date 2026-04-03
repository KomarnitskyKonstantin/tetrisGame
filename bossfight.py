"""
bossfight.py — Система босс-раундов.

Босс появляется когда набраны очки для перехода на следующий уровень.
Для победы нужно сжечь N линий (= HP босса).
После победы — уровень повышается.

КАК ДОБАВИТЬ БОССА:
1. Добавь запись в BOSS_DATA: уровень → {name, hp, image}
2. Для привязки к персонажу — добавь в CHAR_BOSS_MAP
3. Положи картинку в assets/images/bosses/
"""
import os
import tkinter as tk
from config import IMAGES_DIR, font_sc, sc


# ══════════════════════════════════════
#  Данные боссов по уровням
# ══════════════════════════════════════

# Дефолтные боссы (если нет привязки к персонажу)
# hp = сколько ОЧКОВ нужно набрать для победы над боссом
BOSS_DATA = {
    0: {"name": "Босс Lv.0",    "hp": 2000,  "image": "boss_0"},
    1: {"name": "Босс Lv.1",    "hp": 3000,  "image": "boss_1"},
    2: {"name": "Босс Lv.2",    "hp": 5000,  "image": "boss_2"},
    3: {"name": "Босс Lv.3",    "hp": 7000,  "image": "boss_3"},
    4: {"name": "Босс Lv.4",    "hp": 10000, "image": "boss_4"},
    5: {"name": "Финальный босс", "hp": 15000, "image": "boss_5"},
}

# Привязка боссов к персонажам: char_file → {уровень → {name, hp, image}}
# hp = очки для победы. Если персонаж не найден — используется BOSS_DATA
CHAR_BOSS_MAP = {
    "saten": {
        0: {"name": "Скилл-Аут",      "hp": 2000,  "image": "boss_skillout"},
        1: {"name": "Кияма Харуми",    "hp": 3000,  "image": "boss_kiyama"},
        2: {"name": "Тэрэстина",      "hp": 5000,  "image": "boss_therestina"},
        3: {"name": "Аритоми",         "hp": 7000,  "image": "boss_aritomi"},
        4: {"name": "Джейлбрейкер",    "hp": 10000, "image": "boss_jailbreaker"},
        5: {"name": "???",             "hp": 15000, "image": "boss_saten_final"},
    },
    "toma": {
        0: {"name": "Стил Магнус",     "hp": 2000,  "image": "boss_stiyl"},
        1: {"name": "Аурэолус",        "hp": 3000,  "image": "boss_aureolus"},
        2: {"name": "Акселератор",      "hp": 5000,  "image": "boss_accelerator"},
        3: {"name": "Венто",            "hp": 7000,  "image": "boss_vento"},
        4: {"name": "Аква",             "hp": 10000, "image": "boss_acqua"},
        5: {"name": "Фиамма",           "hp": 15000, "image": "boss_fiamma"},
    },
}


def get_boss_data(esper_level, char_file=""):
    """Получить данные босса для уровня и персонажа."""
    if char_file in CHAR_BOSS_MAP:
        char_bosses = CHAR_BOSS_MAP[char_file]
        if esper_level in char_bosses:
            return char_bosses[esper_level]
    return BOSS_DATA.get(esper_level, {"name": "Босс", "hp": 10, "image": ""})


# ══════════════════════════════════════
#  Загрузка картинки босса
# ══════════════════════════════════════

BOSS_IMG_DIR = os.path.join(IMAGES_DIR, "bosses")


def _load_boss_image(root, image_name, max_w, max_h):
    """Загрузить и масштабировать картинку босса."""
    if not image_name:
        return None
    try:
        from PIL import Image, ImageTk
        for ext in (".png", ".jpg", ".jpeg", ".gif"):
            path = os.path.join(BOSS_IMG_DIR, f"{image_name}{ext}")
            if os.path.exists(path):
                img = Image.open(path).convert("RGBA")
                ratio = min(max_w / img.width, max_h / img.height)
                img = img.resize((max(1, int(img.width * ratio)),
                                  max(1, int(img.height * ratio))),
                                 Image.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                if not hasattr(root, '_boss_photos'):
                    root._boss_photos = []
                root._boss_photos.append(photo)
                return photo
    except Exception:
        pass
    return None


# ══════════════════════════════════════
#  Класс босс-раунда
# ══════════════════════════════════════

class BossFight:
    """
    Управляет состоянием босс-раунда.
    
    Использование в game.py:
        self.boss = BossFight(self.esper_level, self.char_file)
        self.boss.hit(points)      # нанести урон (очками)
        self.boss.is_defeated()    # проверить победу
        self.boss.hp / .max_hp     # для полоски здоровья
    """

    def __init__(self, esper_level, char_file="", root=None):
        data = get_boss_data(esper_level, char_file)
        self.name = data["name"]
        self.max_hp = data["hp"]
        self.hp = data["hp"]
        self.image_name = data.get("image", "")
        self.level = esper_level
        self.photo = None
        if root:
            self.photo = _load_boss_image(root, self.image_name, sc(120), sc(120))

    def hit(self, points):
        """Нанести урон боссу. Урон = набранные очки."""
        self.hp = max(0, self.hp - points)

    def is_defeated(self):
        return self.hp <= 0

    def get_hp_fraction(self):
        """Доля оставшегося HP (0.0 — 1.0)."""
        return self.hp / self.max_hp if self.max_hp > 0 else 0


# ══════════════════════════════════════
#  Виджет полоски HP босса
# ══════════════════════════════════════

class BossHPBar:
    """
    Панель здоровья босса — показывается сверху поля во время босс-раунда.
    Создаётся в game.py, обновляется через update().
    """

    def __init__(self, parent):
        self.frame = tk.Frame(parent, bg="#2d0a0a", pady=sc(6))
        # НЕ pack сразу — будет показан только при босс-раунде

        self.lbl_icon = tk.Label(self.frame, text="👹", font=("Arial", font_sc(18)),
                                 bg="#2d0a0a")
        self.lbl_icon.pack(side="left", padx=(sc(10), sc(5)))

        info = tk.Frame(self.frame, bg="#2d0a0a")
        info.pack(side="left", fill="x", expand=True)

        self.lbl_name = tk.Label(info, text="", font=("Georgia", font_sc(12), "bold"),
                                 fg="#ff4444", bg="#2d0a0a")
        self.lbl_name.pack(anchor="w")

        bar_frame = tk.Frame(info, bg="#2d0a0a")
        bar_frame.pack(fill="x", pady=(sc(2), 0))

        self.hp_canvas = tk.Canvas(bar_frame, width=sc(250), height=sc(16),
                                   bg="#1a0a0a", highlightthickness=1,
                                   highlightbackground="#660000")
        self.hp_canvas.pack(side="left", padx=(0, sc(5)))

        self.lbl_hp = tk.Label(bar_frame, text="", font=("Consolas", font_sc(10), "bold"),
                               fg="#ff6666", bg="#2d0a0a")
        self.lbl_hp.pack(side="left")

    def show(self):
        """Показать панель босса."""
        self.frame.pack(fill="x", padx=sc(10), pady=(sc(5), 0), before=None)

    def hide(self):
        """Скрыть панель босса."""
        self.frame.pack_forget()

    def update(self, boss):
        """Обновить полоску по данным BossFight."""
        if not boss:
            return
        self.lbl_name.config(text=f"⚔ {boss.name}")
        self.lbl_hp.config(text=f"{boss.hp:,}/{boss.max_hp:,}")

        frac = boss.get_hp_fraction()
        bar_w = sc(250)
        self.hp_canvas.delete("all")

        # цвет зависит от оставшегося HP
        if frac > 0.5:
            color = "#cc0000"
        elif frac > 0.25:
            color = "#ff6600"
        else:
            color = "#ff0000"

        if frac > 0:
            self.hp_canvas.create_rectangle(0, 0, bar_w * frac, sc(16),
                                            fill=color, outline="")

        # иконка босса (если есть картинка)
        if boss.photo:
            self.lbl_icon.config(image=boss.photo, text="")
        else:
            self.lbl_icon.config(text="👹", image="")
