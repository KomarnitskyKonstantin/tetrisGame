"""
game.py — Основная игровая логика + рендеринг в pygame.

ОТЛИЧИЕ ОТ tkinter-версии:
  Раньше: Tetris создавал tk.Toplevel с Canvas, tick() через win.after().
  Теперь: GameScreen — класс-экран для state machine в main.py.

  Интерфейс экрана:
    handle_events(events) → None или следующее состояние ("menu")
    update(dt)            → обновить логику (dt в миллисекундах)
    draw(screen)          → нарисовать на pygame.Surface

  Таймеры заменены на dt-счётчики:
    fall_timer   += dt → сдвинуть фигуру вниз когда >= get_delay()
    anim_timer   += dt → следующий кадр молнии когда >= LIGHTNING_FRAME_MS
    boss_timer_ms+= dt → тик секунды таймера босса когда >= 1000

  ВАЖНО: вся игровая ЛОГИКА (spawn, valid, rotate, action, drop, lock,
  apply_line_clear и т.д.) сохранена без изменений.
"""
import pygame
import random
from config import (SZ, SHAPES, COLORS, ESPER_LEVELS, LINE_SCORES, LEVEL_SCORE_MULT,
                    HARD_SHAPES, HARD_SHAPE_CHANCE, INDESTRUCTIBLE,
                    INDESTRUCTIBLE_COLOR, INDESTRUCTIBLE_OUTLINE, BOSS_TIMER,
                    SCREEN_W, SCREEN_H, DEFAULT_COLS, DEFAULT_ROWS)
from hud import HUD
from animations import lightning_anim, draw_lightning_frame, advance_lightning, LIGHTNING_FRAME_MS
from records import GameOverScreen
from abilities import AbilityManager
from characters import CharacterPanel, get_char_file
from bossfight import BossFight, BossHPBar

# ── Раскладка экрана ──
# HUD bar: y=0..55
# Body: y=55..655 (высота 600)
#   CharPanel: x=0..220
#   GameBoard: x=220..520 (300px = 10col*30px, 600px = 20row*30px)
#   RightPanel: x=520..1100
# StatusBar: y=655..720

HUD_H = 55          # высота верхней HUD-полосы
BODY_Y = HUD_H      # начало игровой области
BODY_H = 600        # высота игровой области (= rows * SZ = 20 * 30)
BOARD_X = 220       # X начала игрового поля
BOARD_Y = BODY_Y    # Y начала игрового поля
RIGHT_X = 520       # X начала правой панели
STATUS_Y = 655      # Y строки подсказок


class GameScreen:
    """
    Экран игры (тетрис). Полная замена класса Tetris (tkinter-версия).

    Используется из main.py как часть state machine.
    """

    def __init__(self, cols, rows, esper_level, records_mgr, char_index=0):
        # ── Параметры игры ──
        self.records_mgr = records_mgr
        self.cols = cols
        self.rows = rows
        self.esper_level = esper_level
        self.start_esper = esper_level
        self.char_index = char_index
        self.char_file = get_char_file(esper_level, char_index)

        # ── Способности ──
        self.abilities = AbilityManager(esper_level, self.char_file)
        self.ability_active = False
        self.row_select_mode = False
        self.swing_playing = False
        self.color_select_mode = False
        self._row_select_ability = None
        self._color_select_ability = None
        self._hover_row = -1
        self._hover_cell = (-1, -1)

        # ── HUD и панели ──
        self.hud = HUD()
        self.boss_hp_bar = BossHPBar()

        # ── Персонаж ──
        self.char_panel = CharacterPanel(esper_level, records_mgr, char_index)

        # ── Босс ──
        self.boss = None
        self.boss_active = False
        self.boss_timer_ms = 0        # накопленное время в мс (для тиков секунды)
        self.boss_timer_left = 0      # секунд осталось
        self.boss_min_damage = 0      # минимум урона за цикл
        self.boss_hp_at_timer_start = 0
        self.boss_damage_this_cycle = 0

        # ── Состояние игры ──
        self.board = [[None] * cols for _ in range(rows)]
        self.score = 0
        self.combo_lines = 0
        self.max_combo = 0
        self.running = True
        self.last_cleared = False
        self.animating = False
        self.level_score = 0

        # ── Таймеры (dt-based) ──
        self.fall_timer = 0    # накапливает dt для падения фигуры
        self.anim_timer = 0    # накапливает dt для анимации молнии
        self.anim_rows = []    # строки в анимации
        self.anim_frame = 0    # текущий кадр анимации

        # ── Флаги ──
        self.draw_flag = True  # нужно ли перерисовывать (для отладки)

        # ── Экран Game Over ──
        self._gameover_screen = None

        # ── Пауза ──
        # paused=True — игра остановлена, показывается меню паузы
        self.paused = False
        # Кнопки меню паузы — по центру экрана
        cx = SCREEN_W // 2
        cy = SCREEN_H // 2
        btn_w, btn_h = 280, 55
        self._pause_btn_continue = pygame.Rect(cx - btn_w//2, cy,       btn_w, btn_h)
        self._pause_btn_quit     = pygame.Rect(cx - btn_w//2, cy + 72,  btn_w, btn_h)

        # ── Ключи нажаты (для повтора) ──
        self._held_keys = {}
        self._key_repeat_delay = 150  # мс до начала повтора
        self._key_repeat_interval = 50  # мс между повторами

        # Шрифты для рисования
        self._font_status = pygame.font.SysFont("Arial", 12)
        self._font_timer = pygame.font.SysFont("Consolas", 13, bold=True)
        self._font_hint = pygame.font.SysFont("Arial", 13, bold=True)
        self._font_go = pygame.font.SysFont("Arial", 36, bold=True)
        self._font_right = pygame.font.SysFont("Consolas", 14)
        self._font_right_bold = pygame.font.SysFont("Consolas", 13, bold=True)
        self._font_pause_title = pygame.font.SysFont("Arial", 44, bold=True)
        self._font_pause_btn   = pygame.font.SysFont("Arial", 20, bold=True)

        # Замёрзшее поле (для отрисовки под Game Over экраном)
        self._frozen_surface = None

        self.spawn()

    # ══════════════════════════════════════
    #  Интерфейс экрана (для state machine)
    # ══════════════════════════════════════

    def handle_events(self, events):
        """
        Обработать события pygame.

        Возвращает None (остаться) или "menu" (вернуться в меню).

        БЫЛО (tkinter): win.bind("<Left>", ...) и canvas.bind("<Button-1>", ...)
        СТАЛО (pygame): проверяем event.type == pygame.KEYDOWN и MOUSEBUTTONDOWN
        """
        # Если идёт экран Game Over — отдаём события ему
        if self._gameover_screen:
            result = self._gameover_screen.handle_events(events)
            if result == "menu":
                return "menu"
            return None

        # ── Меню паузы ──
        # Пока игра на паузе — обрабатываем только кнопки паузы и Esc
        if self.paused:
            for event in events:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    # Повторное нажатие Esc = продолжить игру
                    self.paused = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self._pause_btn_continue.collidepoint(event.pos):
                        # «Продолжить» — снять паузу
                        self.paused = False
                    elif self._pause_btn_quit.collidepoint(event.pos):
                        # «Выйти из игры» — открыть экран рекордов
                        # Для этого завершаем игру: update() сам создаст GameOverScreen
                        self.paused = False
                        self.running = False
            return None  # пока пауза — больше ничего не обрабатываем

        for event in events:
            if event.type == pygame.KEYDOWN:
                self._handle_keydown(event)

            elif event.type == pygame.KEYUP:
                # Убрать клавишу из словаря удерживаемых
                self._held_keys.pop(event.key, None)

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._handle_click(event.pos)

            elif event.type == pygame.MOUSEMOTION:
                self._handle_motion(event.pos)

        return None

    def _handle_keydown(self, event):
        """Обработать нажатие клавиши."""
        key = event.key

        if key == pygame.K_ESCAPE:
            # Escape → поставить игру на паузу
            # Сбрасываем удерживаемые клавиши, чтобы фигура не двигалась после снятия паузы
            self._held_keys.clear()
            self.paused = True
            return

        if key == pygame.K_b:
            self._on_ability_btn()
            return

        # Движения — регистрируем для repeat
        moves = {
            pygame.K_LEFT: (-1, 0, 0),
            pygame.K_RIGHT: (1, 0, 0),
            pygame.K_DOWN: (0, 1, 0),
            pygame.K_UP: (0, 0, 1),
            pygame.K_a: (-1, 0, 0),
            pygame.K_d: (1, 0, 0),
            pygame.K_s: (0, 1, 0),
            pygame.K_w: (0, 0, 1),
        }
        if key in moves:
            dx, dy, rot = moves[key]
            self.action(dx, dy, rot)
            self._held_keys[key] = {"timer": 0, "dx": dx, "dy": dy, "rot": rot}

        if key == pygame.K_SPACE:
            self.drop()

    def _handle_click(self, pos):
        """Обработать клик мышью."""
        mx, my = pos

        # Режим выбора строки (BatSwingAbility)
        if self.row_select_mode and self._row_select_ability:
            # Пересчитать координаты относительно поля
            row = (my - BOARD_Y) // SZ
            self._on_row_click(row)
            return

        # Режим выбора цвета (ImagineBreakerAbility)
        if self.color_select_mode and self._color_select_ability:
            col = (mx - BOARD_X) // SZ
            row = (my - BOARD_Y) // SZ
            self._on_color_click(col, row)
            return

        # Кнопка способности
        if self.hud.ability_btn_rect.collidepoint(pos):
            self._on_ability_btn()

    def _handle_motion(self, pos):
        """Обработать движение мыши (для подсветки)."""
        mx, my = pos
        if self.row_select_mode:
            self._hover_row = (my - BOARD_Y) // SZ
        elif self.color_select_mode:
            col = (mx - BOARD_X) // SZ
            row = (my - BOARD_Y) // SZ
            self._hover_cell = (row, col)

    def update(self, dt):
        """
        Обновить игровую логику.

        dt — миллисекунды с прошлого кадра (delta time).

        БЫЛО (tkinter): tick() вызывался через win.after(delay, tick)
        СТАЛО (pygame): update() вызывается каждый кадр, сами считаем время
        """
        # Обновить экран Game Over если активен
        if self._gameover_screen:
            self._gameover_screen.update(dt)
            return

        # Пауза — ничего не обновляем, персонаж всё равно дышит
        if self.paused:
            self.char_panel.update(dt)
            return

        # Повтор удерживаемых клавиш
        keys_to_remove = []
        for key, data in self._held_keys.items():
            data["timer"] += dt
            threshold = (self._key_repeat_delay if data["timer"] == dt
                         else self._key_repeat_interval)
            if data["timer"] >= self._key_repeat_delay:
                repeat_count = (data["timer"] - self._key_repeat_delay) // self._key_repeat_interval
                if repeat_count > 0:
                    self.action(data["dx"], data["dy"], data["rot"])
                    data["timer"] = self._key_repeat_delay  # сброс чтобы не повторялось сразу

        # Обновить анимацию персонажа
        self.char_panel.update(dt)

        if self.animating:
            # Продвигаем анимацию молнии по таймеру
            self.anim_timer += dt
            if self.anim_timer >= LIGHTNING_FRAME_MS:
                self.anim_timer -= LIGHTNING_FRAME_MS
                # advance_lightning() вызовет apply_line_clear() когда закончится
                advance_lightning(self)
            return  # пока анимация — логику не трогаем

        if self.swing_playing or self.row_select_mode or self.color_select_mode:
            return  # в режиме выбора — логику не трогаем

        if not self.running:
            # Игра окончена
            if self._gameover_screen is None:
                self._frozen_surface = None  # сбросим для создания при draw
                self._gameover_screen = GameOverScreen(
                    self.records_mgr, self.score, self.max_combo
                )
            return

        # Таймер падения фигуры
        self.fall_timer += dt
        delay = self.get_delay()
        if self.fall_timer >= delay:
            self.fall_timer -= delay
            if self.valid(self.piece, self.px, self.py + 1):
                self.py += 1
            else:
                self.lock()

        # Таймер секунды для босса
        if self.boss_active and self.boss:
            self.boss_timer_ms += dt
            if self.boss_timer_ms >= 1000:
                self.boss_timer_ms -= 1000
                self._boss_timer_tick_dt()

    # ══════════════════════════════════════
    #  Кнопка способности
    # ══════════════════════════════════════

    def _on_ability_btn(self):
        if self.row_select_mode or self.swing_playing or self.color_select_mode:
            return
        if self.abilities.try_activate(self):
            if not (self.ability_active or self.swing_playing
                    or self.row_select_mode or self.color_select_mode):
                pass  # обновится при следующем draw()

    # ══════════════════════════════════════
    #  Режим выбора строки
    # ══════════════════════════════════════

    def start_row_select(self, ability):
        """Вызывается после анимации взмаха."""
        self.swing_playing = False
        self.row_select_mode = True
        self._row_select_ability = ability
        self._hover_row = -1

    def _on_row_click(self, row):
        """Игрок выбрал строку."""
        if not (0 <= row < self.rows):
            return
        ability = self._row_select_ability
        ability.on_row_selected(self, row)
        # Проверить — нужно ли ещё выбирать
        if hasattr(ability, 'get_rows_remaining') and ability.get_rows_remaining() > 0:
            return
        # Все строки выбраны — выйти из режима
        self.row_select_mode = False
        self._hover_row = -1
        self._row_select_ability = None
        self.abilities.finish_instant()

    # ══════════════════════════════════════
    #  Режим выбора цвета
    # ══════════════════════════════════════

    def start_color_select(self, ability):
        self.color_select_mode = True
        self._color_select_ability = ability
        self._hover_cell = (-1, -1)

    def _on_color_click(self, col, row):
        if not (0 <= row < self.rows and 0 <= col < self.cols):
            return
        color = self.board[row][col]
        if not color:
            return
        self.color_select_mode = False
        self._hover_cell = (-1, -1)
        ability = self._color_select_ability
        self._color_select_ability = None
        self.abilities.finish_instant()
        ability.on_color_selected(self, color)

    # ══════════════════════════════════════
    #  Логика (БЕЗ ИЗМЕНЕНИЙ — чистый Python)
    # ══════════════════════════════════════

    def _collapse_empty(self):
        new = [r for r in self.board if any(r)]
        self.board = [[None]*self.cols for _ in range(self.rows - len(new))] + new

    def spawn(self):
        chances = HARD_SHAPE_CHANCE.get(self.esper_level, {"normal": 0, "boss": 0})
        hard_chance = chances["boss"] if self.boss_active else chances["normal"]

        force_hard = getattr(self, 'boss_first_piece', False)
        if force_hard:
            self.boss_first_piece = False

        if HARD_SHAPES and (force_hard or random.random() < hard_chance):
            shape = random.choice(HARD_SHAPES)
            self.piece = list(shape)
            self.color = random.choice(COLORS)
        else:
            i = random.randrange(len(SHAPES))
            self.piece = list(SHAPES[i])
            self.color = COLORS[i]

        self.ability_active = False
        self.px, self.py = self.cols // 2 - 1, 0
        if not self.valid(self.piece, self.px, self.py):
            self.running = False

    def valid(self, piece, px, py):
        return all(0 <= px+x < self.cols and py+y < self.rows
                   and (py+y < 0 or not self.board[py+y][px+x])
                   for x, y in piece)

    def rotate(self, piece):
        return [(-y, x) for x, y in piece]

    def action(self, dx, dy, rot):
        if not self.running or self.animating or self.row_select_mode or self.swing_playing or self.color_select_mode:
            return
        if self.ability_active and rot and not self.abilities.can_rotate():
            return
        p = self.rotate(self.piece) if rot else self.piece
        if self.valid(p, self.px+dx, self.py+dy):
            self.piece, self.px, self.py = p, self.px+dx, self.py+dy

    def drop(self):
        if not self.running or self.animating or self.row_select_mode or self.swing_playing or self.color_select_mode:
            return
        while self.valid(self.piece, self.px, self.py+1):
            self.py += 1
        self.lock()

    def lock(self):
        if self.ability_active:
            cx = self.px + self.piece[0][0]
            cy = self.py + self.piece[0][1]
            self.abilities.on_land(self, cx, cy)
            self._collapse_empty()
            full = [r for r in range(self.rows) if all(self.board[r])]
            if full:
                self.ability_active = False
                lightning_anim(self, full)
                return
            self.ability_active = False
            self.last_cleared = False
            self.combo_lines = 0
            self.spawn()
            return

        for x, y in self.piece:
            r = self.py + y
            if 0 <= r < self.rows:
                self.board[r][self.px + x] = self.color

        full = [r for r in range(self.rows)
                if all(self.board[r])
                and not any(cell == INDESTRUCTIBLE for cell in self.board[r])]
        if full:
            lightning_anim(self, full)
            return
        self.last_cleared = False
        self.combo_lines = 0
        self._finish_lock()

    def apply_line_clear(self):
        """Применить удаление заполненных строк (вызывается после анимации)."""
        full = self.anim_rows        # строки которые горели в анимации
        lines = len(full)            # количество строк
        for r in sorted(full, reverse=True):
            del self.board[r]
            self.board.insert(0, [None] * self.cols)
        if self.last_cleared:
            self.combo_lines += 1
        else:
            self.combo_lines = 1
        self.last_cleared = True
        self.max_combo = max(self.max_combo, self.combo_lines)

        base = LINE_SCORES.get(lines, 1000)
        mult = self.combo_lines
        level_mult = LEVEL_SCORE_MULT.get(self.esper_level, 1.0)
        gained = int(base * mult * level_mult)
        self.score += gained
        self.level_score += gained
        self.abilities.add_charge(gained)

        if self.boss_active and self.boss:
            self.boss.hit(gained)
            if self.boss.is_defeated():
                self._on_boss_defeated()
                return

        if not self.boss_active:
            self._check_boss_trigger()

        new_full = [r for r in range(self.rows)
                    if all(self.board[r])
                    and not any(cell == INDESTRUCTIBLE for cell in self.board[r])]
        if new_full:
            lightning_anim(self, new_full)   # anim_rows обновится внутри
            return

        self.animating = False
        self._finish_lock()

    def _check_boss_trigger(self):
        if self.boss_active or self.esper_level >= 5:
            return
        lvl_info = ESPER_LEVELS.get(self.esper_level, {})
        ns = lvl_info.get("next_score")
        if ns is not None and self.level_score >= ns:
            self._start_boss_fight()

    def _start_boss_fight(self):
        self.boss = BossFight(self.esper_level, self.char_file)
        self.boss_active = True
        self.boss_first_piece = True
        # Запустить таймер
        self._start_boss_timer()

    def _start_boss_timer(self):
        """Сбросить таймер босса на начало нового цикла."""
        timer_cfg = BOSS_TIMER.get(self.esper_level, {"timer_sec": 30, "min_damage": 200})
        self.boss_timer_left = timer_cfg["timer_sec"]
        self.boss_min_damage = timer_cfg.get("min_damage", 0)
        self.boss_hp_at_timer_start = self.boss.hp if self.boss else 0
        self.boss_damage_this_cycle = 0
        self.boss_timer_ms = 0  # сбросить накопленное время

    def _boss_timer_tick_dt(self):
        """
        Тик секунды таймера босса.

        БЫЛО (tkinter): win.after(1000, _boss_timer_tick)
        СТАЛО (pygame): вызывается из update() когда накопилось >= 1000мс
        """
        if not self.boss_active:
            return
        self.boss_timer_left -= 1

        hp_now = self.boss.hp if self.boss else 0
        self.boss_damage_this_cycle = self.boss_hp_at_timer_start - hp_now

        if self.boss_timer_left <= 0:
            if self.boss_damage_this_cycle >= self.boss_min_damage:
                self.abilities.add_charge(self.boss_damage_this_cycle)
            else:
                self._spawn_penalty_blocks()
            if self.boss_active:
                self._start_boss_timer()

    def _spawn_penalty_blocks(self):
        positions = [1, self.cols // 2 - 1, self.cols - 3]
        shape = [(0,0),(1,0),(0,1),(1,1)]

        for px in positions:
            py = 0
            while py < self.rows - 1:
                can_place = True
                for sx, sy in shape:
                    nr, nc = py + 1 + sy, px + sx
                    if nr >= self.rows or (0 <= nr < self.rows and 0 <= nc < self.cols
                                           and self.board[nr][nc] is not None):
                        can_place = False
                        break
                if not can_place:
                    break
                py += 1

            for sx, sy in shape:
                r, c = py + sy, px + sx
                if 0 <= r < self.rows and 0 <= c < self.cols:
                    if self.board[r][c] is None:
                        self.board[r][c] = INDESTRUCTIBLE
                    elif r <= 1:
                        self.running = False
                        return

    def _on_boss_defeated(self):
        self.boss_active = False
        self.boss = None
        self.level_score = 0
        self.boss_timer_ms = 0

        for r in range(self.rows):
            for c in range(self.cols):
                if self.board[r][c] == INDESTRUCTIBLE:
                    self.board[r][c] = None
        self._collapse_empty()

        full = [r for r in range(self.rows)
                if all(self.board[r])
                and not any(cell == INDESTRUCTIBLE for cell in self.board[r])]
        if full:
            if self.esper_level < 5:
                self.esper_level += 1
                self.abilities.set_level(self.esper_level)
                self.char_panel.update_level(self.esper_level, self.score,
                                             self.level_score, self.boss_active)
            lightning_anim(self, full)
            return

        if self.esper_level < 5:
            self.esper_level += 1
            self.abilities.set_level(self.esper_level)
            self.char_panel.update_level(self.esper_level, self.score,
                                         self.level_score, self.boss_active)

        self.animating = False
        self._finish_lock()

    def _finish_lock(self):
        self.spawn()
        self.fall_timer = 0  # сбросить таймер после блокировки

    def get_delay(self):
        lvl = ESPER_LEVELS.get(self.esper_level, {})
        return lvl.get("delay", 400)

    # ══════════════════════════════════════
    #  Отрисовка (pygame)
    # ══════════════════════════════════════

    def draw(self, screen):
        """
        Нарисовать весь игровой экран.

        БЫЛО (tkinter): draw() рисовал в self.canvas (tk.Canvas)
        СТАЛО (pygame): draw() рисует на screen (pygame.Surface)

        Вызывается каждый кадр из main.py.
        """
        # Если есть экран Game Over — рисуем его поверх замёрзшего поля
        if self._gameover_screen:
            if self._frozen_surface is None:
                # Запомнить текущее состояние экрана как фон
                self._frozen_surface = screen.copy()
                # Нарисовать основной экран один раз
                self._draw_game(screen)
                self._frozen_surface = screen.copy()
            else:
                screen.blit(self._frozen_surface, (0, 0))
            self._gameover_screen.draw(screen)
            return

        self._draw_game(screen)

        # Поверх игры рисуем меню паузы (если активно)
        if self.paused:
            self._draw_pause_overlay(screen)

    def _draw_pause_overlay(self, screen):
        """
        Нарисовать меню паузы поверх игры.

        Состоит из:
          1. Полупрозрачного тёмного слоя — «замораживает» картинку
          2. Панели с заголовком «ПАУЗА»
          3. Кнопки «Продолжить игру»
          4. Кнопки «Выйти из игры» (откроет экран рекордов)
        """
        # ── Полупрозрачное затемнение всего экрана ──
        # pygame.SRCALPHA позволяет задать прозрачность (4-й компонент цвета)
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 10, 180))   # тёмно-синий, 70% непрозрачности
        screen.blit(overlay, (0, 0))

        # ── Панель по центру ──
        panel_w, panel_h = 360, 240
        panel_x = SCREEN_W // 2 - panel_w // 2
        panel_y = SCREEN_H // 2 - panel_h // 2 - 20
        pygame.draw.rect(screen, (18, 18, 46), (panel_x, panel_y, panel_w, panel_h),
                         border_radius=14)
        pygame.draw.rect(screen, (0, 212, 255), (panel_x, panel_y, panel_w, panel_h),
                         3, border_radius=14)   # голубая рамка

        # ── Заголовок «ПАУЗА» ──
        title = self._font_pause_title.render("ПАУЗА", True, (0, 212, 255))
        screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, panel_y + 22))

        # Тонкая разделительная линия под заголовком
        pygame.draw.line(screen, (0, 212, 255),
                         (panel_x + 30, panel_y + 80),
                         (panel_x + panel_w - 30, panel_y + 80), 1)

        mouse = pygame.mouse.get_pos()

        # ── Кнопка «Продолжить игру» ──
        hover_c = self._pause_btn_continue.collidepoint(mouse)
        c_color = (46, 204, 113) if hover_c else (39, 174, 96)   # зелёная
        pygame.draw.rect(screen, c_color, self._pause_btn_continue, border_radius=10)
        c_text = self._font_pause_btn.render("Продолжить игру", True, (255, 255, 255))
        screen.blit(c_text, (
            self._pause_btn_continue.centerx - c_text.get_width() // 2,
            self._pause_btn_continue.centery - c_text.get_height() // 2,
        ))

        # ── Кнопка «Выйти из игры» ──
        hover_q = self._pause_btn_quit.collidepoint(mouse)
        q_color = (210, 70, 60) if hover_q else (192, 57, 43)    # красная
        pygame.draw.rect(screen, q_color, self._pause_btn_quit, border_radius=10)
        q_text = self._font_pause_btn.render("Выйти из игры", True, (255, 255, 255))
        screen.blit(q_text, (
            self._pause_btn_quit.centerx - q_text.get_width() // 2,
            self._pause_btn_quit.centery - q_text.get_height() // 2,
        ))

        # ── Подсказка ──
        hint = self._font_status.render("Esc — продолжить", True, (85, 85, 85))
        screen.blit(hint, (SCREEN_W // 2 - hint.get_width() // 2,
                            self._pause_btn_quit.bottom + 12))

    def _draw_game(self, screen):
        """Нарисовать игровое поле и все панели."""
        # ── Фон ──
        screen.fill((10, 10, 26))  # тёмно-синий фон

        # ── HUD (верхняя полоса) ──
        ab = self.abilities
        self.hud.draw(screen,
                      score=self.score,
                      combo_lines=self.combo_lines,
                      esper_level=self.esper_level,
                      ability=ab.ability,
                      charge=ab.charge,
                      ready=ab.ready,
                      ability_desc=ab.get_description())

        # ── Панель персонажа (левая) ──
        self.char_panel.draw(screen,
                             panel_x=0, panel_y=BODY_Y,
                             panel_w=BOARD_X, panel_h=BODY_H,
                             score=self.score,
                             level_score=self.level_score,
                             boss_active=self.boss_active)

        # ── Игровое поле ──
        self._draw_board(screen)

        # ── Правая панель ──
        self._draw_right_panel(screen)

        # ── Строка подсказок (снизу) ──
        self._draw_status_bar(screen)

    def _draw_board(self, screen):
        """Нарисовать игровое поле (клетки + анимация + текущая фигура)."""
        bx = BOARD_X
        by = BOARD_Y
        board_w = self.cols * SZ
        board_h = self.rows * SZ

        # Фон поля
        pygame.draw.rect(screen, (0, 0, 0), (bx, by, board_w, board_h))

        # Сетка (тонкие линии)
        grid_color = (20, 20, 30)
        for c in range(self.cols + 1):
            pygame.draw.line(screen, grid_color,
                             (bx + c * SZ, by), (bx + c * SZ, by + board_h))
        for r in range(self.rows + 1):
            pygame.draw.line(screen, grid_color,
                             (bx, by + r * SZ), (bx + board_w, by + r * SZ))

        # Заблокированные блоки
        for r in range(self.rows):
            for c in range(self.cols):
                cell = self.board[r][c]
                if cell == INDESTRUCTIBLE:
                    # Неразрушаемый блок — серый с красной рамкой
                    rect = (bx + c*SZ, by + r*SZ, SZ, SZ)
                    pygame.draw.rect(screen, pygame.Color(INDESTRUCTIBLE_COLOR), rect)
                    pygame.draw.rect(screen, pygame.Color(INDESTRUCTIBLE_OUTLINE), rect, 2)
                    # Крестик
                    font = pygame.font.SysFont("Arial", max(8, SZ // 3), bold=True)
                    x_surf = font.render("x", True, pygame.Color(INDESTRUCTIBLE_OUTLINE))
                    screen.blit(x_surf, (bx + c*SZ + SZ//2 - x_surf.get_width()//2,
                                         by + r*SZ + SZ//2 - x_surf.get_height()//2))
                elif cell:
                    rect = (bx + c*SZ, by + r*SZ, SZ, SZ)
                    try:
                        pygame.draw.rect(screen, pygame.Color(cell), rect)
                    except Exception:
                        pygame.draw.rect(screen, (128, 128, 128), rect)
                    pygame.draw.rect(screen, (150, 150, 150), rect, 1)

        # Таймер босса (поверх поля)
        if self.boss_active and self.boss_timer_left > 0:
            timer_rect = pygame.Rect(bx, by, board_w, SZ)
            timer_surf = pygame.Surface((board_w, SZ), pygame.SRCALPHA)
            timer_surf.fill((10, 10, 26, 180))
            screen.blit(timer_surf, (bx, by))

            timer_color = (255, 68, 68) if self.boss_timer_left <= 10 else (255, 165, 0)
            dmg = getattr(self, 'boss_damage_this_cycle', 0)
            req = getattr(self, 'boss_min_damage', 0)
            dmg_color = (0, 255, 136) if dmg >= req else (255, 204, 0)

            t_surf = self._font_timer.render(f"T: {self.boss_timer_left}s", True, timer_color)
            screen.blit(t_surf, (bx + 4, by + SZ//2 - t_surf.get_height()//2))

            d_surf = self._font_timer.render(f"Urон: {dmg:,}/{req:,}", True, dmg_color)
            screen.blit(d_surf, (bx + board_w - d_surf.get_width() - 4,
                                  by + SZ//2 - d_surf.get_height()//2))

        # Режим выбора строки
        if self.row_select_mode and self._row_select_ability:
            ab = self._row_select_ability
            # Затемнить всё поле
            dark = pygame.Surface((board_w, board_h), pygame.SRCALPHA)
            dark.fill((0, 0, 0, 150))
            screen.blit(dark, (bx, by))

            selected = ab.get_selected_rows() if hasattr(ab, 'get_selected_rows') else []
            for sr in selected:
                if 0 <= sr < self.rows:
                    row_surf = pygame.Surface((board_w, SZ), pygame.SRCALPHA)
                    row_surf.fill((39, 174, 96, 130))
                    screen.blit(row_surf, (bx, by + sr * SZ))
                    pygame.draw.rect(screen, (46, 204, 113),
                                     (bx, by + sr*SZ, board_w, SZ), 2)
                    check = self._font_hint.render("V", True, (255, 255, 255))
                    screen.blit(check, (bx + board_w//2 - check.get_width()//2,
                                        by + sr*SZ + SZ//2 - check.get_height()//2))

            hr = self._hover_row
            if 0 <= hr < self.rows and hr not in selected:
                hover_surf = pygame.Surface((board_w, SZ), pygame.SRCALPHA)
                hover_surf.fill((253, 121, 168, 130))
                screen.blit(hover_surf, (bx, by + hr * SZ))
                pygame.draw.rect(screen, (232, 67, 147),
                                 (bx, by + hr*SZ, board_w, SZ), 2)
                hint_s = self._font_hint.render("Нажмите для выбора", True, (255, 255, 255))
                screen.blit(hint_s, (bx + board_w//2 - hint_s.get_width()//2,
                                      by + hr*SZ + SZ//2 - hint_s.get_height()//2))

            # Подсказка вверху поля
            remaining = ab.get_rows_remaining() if hasattr(ab, 'get_rows_remaining') else 1
            n_sel = len(selected)
            if remaining > 1:
                hint_text = f"Выберите {remaining} строки ({n_sel} выбрано)"
            elif remaining == 1 and n_sel:
                hint_text = f"Ещё 1 строка ({n_sel} выбрано)"
            else:
                hint_text = f"Выберите строку!"
            hint_surf = self._font_hint.render(hint_text, True, (255, 215, 0))
            hint_bg = pygame.Surface((hint_surf.get_width() + 8, hint_surf.get_height() + 4),
                                      pygame.SRCALPHA)
            hint_bg.fill((0, 0, 0, 160))
            screen.blit(hint_bg, (bx + board_w//2 - hint_surf.get_width()//2 - 4, by + 2))
            screen.blit(hint_surf, (bx + board_w//2 - hint_surf.get_width()//2, by + 4))

        # Режим выбора цвета
        if self.color_select_mode:
            dark = pygame.Surface((board_w, board_h), pygame.SRCALPHA)
            dark.fill((0, 0, 0, 150))
            screen.blit(dark, (bx, by))

            hr, hc = self._hover_cell
            hover_color = None
            if 0 <= hr < self.rows and 0 <= hc < self.cols:
                hover_color = self.board[hr][hc]
            if hover_color:
                for r in range(self.rows):
                    for c in range(self.cols):
                        if self.board[r][c] == hover_color:
                            rect = (bx + c*SZ, by + r*SZ, SZ, SZ)
                            try:
                                pygame.draw.rect(screen, pygame.Color(hover_color), rect)
                            except Exception:
                                pygame.draw.rect(screen, (128, 128, 128), rect)
                            pygame.draw.rect(screen, (162, 155, 254), rect, 2)

            hint_s = self._font_hint.render("Кликните на цвет!", True, (255, 215, 0))
            screen.blit(hint_s, (bx + board_w//2 - hint_s.get_width()//2, by + 4))

        # Анимация молнии
        if self.animating and self.anim_rows:
            draw_lightning_frame(screen, self, bx, by)

        # Текущая фигура (не рисуем в режимах выбора)
        if not self.row_select_mode and not self.color_select_mode and not self.animating:
            for x, y in self.piece:
                px_s = bx + (self.px + x) * SZ
                py_s = by + (self.py + y) * SZ
                if py_s < by:
                    continue  # не рисовать выше поля
                if self.ability_active:
                    self.abilities.draw_piece(screen, px_s, py_s)
                else:
                    try:
                        piece_color = pygame.Color(self.color)
                    except Exception:
                        piece_color = pygame.Color(128, 128, 128)
                    pygame.draw.rect(screen, piece_color, (px_s, py_s, SZ, SZ))
                    pygame.draw.rect(screen, (255, 255, 255), (px_s, py_s, SZ, SZ), 1)

        # Рамка поля
        pygame.draw.rect(screen, (0, 212, 255), (bx, by, board_w, board_h), 1)

    def _draw_right_panel(self, screen):
        """Нарисовать правую панель: HP босса, инфо о способности, подсказки."""
        rx = RIGHT_X + 10
        ry = BODY_Y + 10
        rw = SCREEN_W - RIGHT_X - 20

        # Фон правой панели
        pygame.draw.rect(screen, (12, 12, 30), (RIGHT_X, BODY_Y, SCREEN_W - RIGHT_X, BODY_H))
        pygame.draw.line(screen, (0, 212, 255),
                         (RIGHT_X, BODY_Y), (RIGHT_X, BODY_Y + BODY_H), 1)

        # HP босса
        if self.boss_active and self.boss:
            self.boss_hp_bar.draw(screen, self.boss, rx, ry, rw, 60)
            ry += 70

        # Информация о способности
        ab = self.abilities
        if ab.ability:
            cap_s = self._font_right_bold.render("СПОСОБНОСТЬ:", True, (136, 136, 136))
            screen.blit(cap_s, (rx, ry))
            ry += 20

            try:
                ab_color = pygame.Color(ab.ability.color_ready if ab.ready else ab.ability.color)
            except Exception:
                ab_color = pygame.Color(255, 136, 68)

            name_s = self._font_right_bold.render(ab.ability.name, True, ab_color)
            screen.blit(name_s, (rx, ry))
            ry += 20

            desc_s = self._font_right.render(ab.get_description(), True, (200, 200, 200))
            screen.blit(desc_s, (rx, ry))
            ry += 20

            if ab.ready:
                ready_s = self._font_right_bold.render("ГОТОВО! [B]", True, (255, 215, 0))
                screen.blit(ready_s, (rx, ry))
            ry += 30

        # Уровень эспера на правой панели
        from config import ESPER_LEVELS
        lvl_info = ESPER_LEVELS.get(self.esper_level, {})
        esper_s = self._font_right_bold.render(
            lvl_info.get("label", f"Lv.{self.esper_level}"), True, (0, 212, 255))
        screen.blit(esper_s, (rx, ry))
        ry += 22

        if not self.boss_active:
            ns = lvl_info.get("next_score")
            if ns:
                left = max(0, ns - self.level_score)
                prog_s = self._font_right.render(f"До босса: {left:,}", True, (136, 136, 136))
                screen.blit(prog_s, (rx, ry))

    def _draw_status_bar(self, screen):
        """Нарисовать строку подсказок внизу экрана."""
        pygame.draw.rect(screen, (8, 8, 20), (0, STATUS_Y, SCREEN_W, SCREEN_H - STATUS_Y))
        pygame.draw.line(screen, (40, 40, 60), (0, STATUS_Y), (SCREEN_W, STATUS_Y), 1)

        hints = "WASD / стрелки — управление    Пробел — сброс    B — способность    Esc — пауза"
        hint_surf = self._font_status.render(hints, True, (85, 85, 85))
        screen.blit(hint_surf, (SCREEN_W // 2 - hint_surf.get_width() // 2,
                                 STATUS_Y + (SCREEN_H - STATUS_Y) // 2 - hint_surf.get_height() // 2))
