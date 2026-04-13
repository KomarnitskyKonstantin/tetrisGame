"""
bossfight.py — Система босс-раундов.

Босс появляется когда набраны очки для перехода на следующий уровень.
Для победы нужно нанести N очков урона (= HP босса).
После победы — уровень повышается.

ОТЛИЧИЕ ОТ tkinter-версии:
  BossHPBar раньше был виджетом tkinter (tk.Frame + tk.Canvas + tk.Label).
  Теперь это класс с методом draw(screen, x, y, w, h), который рисует
  полоску здоровья прямо на pygame.Surface.

  Нет show()/hide() — вместо этого BossHPBar просто рисуется или нет,
  в зависимости от того, активен ли босс-раунд.

  _load_boss_image() теперь возвращает pygame.Surface вместо ImageTk.PhotoImage.
"""
import os
import pygame
from config import IMAGES_DIR, SCREEN_W


# ══════════════════════════════════════
#  Данные боссов по уровням
# ══════════════════════════════════════

BOSS_DATA = {
    0: {"name": "Босс Lv.0",      "hp": 2000,  "image": "boss_0"},
    1: {"name": "Босс Lv.1",      "hp": 3000,  "image": "boss_1"},
    2: {"name": "Босс Lv.2",      "hp": 5000,  "image": "boss_2"},
    3: {"name": "Босс Lv.3",      "hp": 7000,  "image": "boss_3"},
    4: {"name": "Босс Lv.4",      "hp": 10000, "image": "boss_4"},
    5: {"name": "Финальный босс", "hp": 15000, "image": "boss_5"},
}

CHAR_BOSS_MAP = {
    "saten": {
        0: {"name": "Скилл-Аут",      "hp": 2000,  "image": "boss_skillout"},
        1: {"name": "Кияма Харуми",    "hp": 3000,  "image": "boss_kiyama"},
        2: {"name": "Тэрэстина",       "hp": 5000,  "image": "boss_therestina"},
        3: {"name": "Аритоми",         "hp": 7000,  "image": "boss_aritomi"},
        4: {"name": "Джейлбрейкер",    "hp": 10000, "image": "boss_jailbreaker"},
        5: {"name": "???",             "hp": 15000, "image": "boss_saten_final"},
    },
    "toma": {
        0: {"name": "Стил Магнус",     "hp": 2000,  "image": "boss_stiyl"},
        1: {"name": "Аурэолус",        "hp": 3000,  "image": "boss_aureolus"},
        2: {"name": "Акселератор",     "hp": 5000,  "image": "boss_accelerator"},
        3: {"name": "Венто",           "hp": 7000,  "image": "boss_vento"},
        4: {"name": "Аква",            "hp": 10000, "image": "boss_acqua"},
        5: {"name": "Фиамма",          "hp": 15000, "image": "boss_fiamma"},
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
#  Загрузка картинки босса (pygame)
# ══════════════════════════════════════

BOSS_IMG_DIR = os.path.join(IMAGES_DIR, "bosses")


def _load_boss_image(image_name, max_w, max_h):
    """
    Загрузить и масштабировать картинку босса.

    БЫЛО (tkinter): возвращал ImageTk.PhotoImage
    СТАЛО (pygame): возвращает pygame.Surface

    pygame.image.load() загружает картинку в Surface.
    pygame.transform.scale() масштабирует Surface.
    """
    if not image_name:
        return None
    try:
        from PIL import Image
        for ext in (".png", ".jpg", ".jpeg", ".gif"):
            path = os.path.join(BOSS_IMG_DIR, f"{image_name}{ext}")
            if os.path.exists(path):
                img = Image.open(path).convert("RGBA")
                ratio = min(max_w / img.width, max_h / img.height)
                new_w = max(1, int(img.width * ratio))
                new_h = max(1, int(img.height * ratio))
                img = img.resize((new_w, new_h), Image.LANCZOS)
                # Конвертация PIL → pygame.Surface
                data = img.tobytes()
                surf = pygame.image.frombuffer(data, img.size, "RGBA").convert_alpha()
                return surf
    except Exception:
        pass

    # Попробовать загрузить напрямую через pygame (без PIL)
    try:
        for ext in (".png", ".jpg", ".jpeg"):
            path = os.path.join(BOSS_IMG_DIR, f"{image_name}{ext}")
            if os.path.exists(path):
                surf = pygame.image.load(path).convert_alpha()
                ratio = min(max_w / surf.get_width(), max_h / surf.get_height())
                new_w = max(1, int(surf.get_width() * ratio))
                new_h = max(1, int(surf.get_height() * ratio))
                return pygame.transform.scale(surf, (new_w, new_h))
    except Exception:
        pass
    return None


# ══════════════════════════════════════
#  Класс босс-раунда (логика без изменений)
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

    def __init__(self, esper_level, char_file=""):
        data = get_boss_data(esper_level, char_file)
        self.name = data["name"]
        self.max_hp = data["hp"]
        self.hp = data["hp"]
        self.image_name = data.get("image", "")
        self.level = esper_level
        # Загрузить изображение как pygame.Surface
        self.image = _load_boss_image(self.image_name, 80, 80)

    def hit(self, points):
        """Нанести урон боссу. Урон = набранные очки."""
        self.hp = max(0, self.hp - points)

    def is_defeated(self):
        return self.hp <= 0

    def get_hp_fraction(self):
        """Доля оставшегося HP (0.0 — 1.0)."""
        return self.hp / self.max_hp if self.max_hp > 0 else 0


# ══════════════════════════════════════
#  Полоска HP босса (pygame)
# ══════════════════════════════════════

class BossHPBar:
    """
    Отображает полоску здоровья босса на экране.

    ОТЛИЧИЕ ОТ tkinter-версии:
      В tkinter BossHPBar был виджетом (tk.Frame) с отдельным tk.Canvas для полоски.
      В pygame это просто класс с методом draw(), который рисует всё в нужном месте.
      Нет show()/hide() — game.py просто вызывает draw() только при boss_active=True.
    """

    def __init__(self):
        # Шрифты для текста на полоске
        self._font_name = pygame.font.SysFont("Georgia", 14, bold=True)
        self._font_hp = pygame.font.SysFont("Consolas", 12, bold=True)

    def draw(self, screen, boss, x, y, w, h):
        """
        Нарисовать полоску HP босса.

        screen — pygame.Surface (экран)
        boss   — объект BossFight
        x,y    — левый верхний угол области рисования
        w,h    — ширина и высота области
        """
        if not boss:
            return

        # Фон панели
        panel_rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(screen, (45, 10, 10), panel_rect, border_radius=6)
        pygame.draw.rect(screen, (102, 0, 0), panel_rect, 1, border_radius=6)

        # Иконка босса (картинка или текст)
        icon_x = x + 8
        icon_y = y + h // 2 - 20
        if boss.image:
            # Если есть загруженная картинка
            screen.blit(boss.image, (icon_x, y + (h - boss.image.get_height()) // 2))
            text_x = icon_x + boss.image.get_width() + 8
        else:
            # Заглушка — красный квадрат с «B»
            pygame.draw.rect(screen, (150, 0, 0), (icon_x, icon_y, 40, 40))
            font_icon = pygame.font.SysFont("Arial", 20, bold=True)
            bi = font_icon.render("B", True, (255, 255, 255))
            screen.blit(bi, (icon_x + 12, icon_y + 10))
            text_x = icon_x + 48

        # Имя босса
        name_surf = self._font_name.render(f"  {boss.name}", True, (255, 68, 68))
        screen.blit(name_surf, (text_x, y + 6))

        # Полоска HP
        bar_x = text_x
        bar_y = y + 28
        bar_w = w - text_x + x - 80  # ширина полоски
        bar_h = 14

        if bar_w > 0:
            # Фон полоски
            pygame.draw.rect(screen, (26, 10, 10), (bar_x, bar_y, bar_w, bar_h))

            # Заполненная часть
            frac = boss.get_hp_fraction()
            if frac > 0:
                if frac > 0.5:
                    color = (204, 0, 0)
                elif frac > 0.25:
                    color = (255, 102, 0)
                else:
                    color = (255, 0, 0)
                fill_w = max(1, int(bar_w * frac))
                pygame.draw.rect(screen, color, (bar_x, bar_y, fill_w, bar_h))

            # Рамка полоски
            pygame.draw.rect(screen, (102, 0, 0), (bar_x, bar_y, bar_w, bar_h), 1)

            # Текст HP
            hp_text = f"{boss.hp:,}/{boss.max_hp:,}"
            hp_surf = self._font_hp.render(hp_text, True, (255, 102, 102))
            screen.blit(hp_surf, (bar_x + bar_w + 5, bar_y))
