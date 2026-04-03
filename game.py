"""
game.py — Основная игровая логика.
"""
import tkinter as tk
import random
from config import (SZ, SHAPES, COLORS, ESPER_LEVELS, LINE_SCORES, LEVEL_SCORE_MULT,
                    font_sc, sc, HARD_SHAPES, HARD_SHAPE_CHANCE, INDESTRUCTIBLE,
                    INDESTRUCTIBLE_COLOR, INDESTRUCTIBLE_OUTLINE, BOSS_TIMER)
from hud import HUD
from animations import lightning_anim
from records import GameOverDialog
from abilities import AbilityManager
from characters import CharacterPanel, get_char_file
from bossfight import BossFight, BossHPBar


class Tetris:
    def __init__(self, parent, cols, rows, esper_level, records_mgr, char_index=0):
        self.parent = parent
        self.records_mgr = records_mgr
        self.cols = cols
        self.rows = rows
        self.esper_level = esper_level
        self.start_esper = esper_level
        self.char_index = char_index
        self.char_file = get_char_file(esper_level, char_index)

        self.abilities = AbilityManager(esper_level, self.char_file)
        self.ability_active = False
        self.row_select_mode = False
        self.swing_playing = False
        self.color_select_mode = False
        self._row_select_ability = None

        self.win = tk.Toplevel(parent)
        self.win.title(f"Тетрис  {cols}×{rows}  эспер {esper_level}")
        self.win.configure(bg="#0a0a1a")
        self.win.resizable(False, False)

        self.hud = HUD(self.win, esper_level, self._on_ability_btn)

        # ── полоска HP босса (скрыта по умолчанию) ──
        self.boss_hp_bar = BossHPBar(self.win)
        self.boss = None          # текущий BossFight или None
        self.boss_active = False   # идёт ли босс-раунд

        body = tk.Frame(self.win, bg="#0a0a1a")
        body.pack(fill="both", expand=True)

        self.char_panel = CharacterPanel(body, self.win, esper_level, records_mgr, char_index)

        cw, ch = cols * SZ, rows * SZ
        self.canvas = tk.Canvas(body, width=cw, height=ch,
                                bg="black", highlightthickness=0)
        self.canvas.pack(side="left", padx=(sc(10), sc(10)), pady=(sc(10), sc(5)))

        self.hud.create_ability_bar(self.win)

        tk.Label(self.win, text="Esc — меню  │  B — способность",
                 font=("Arial", font_sc(9)), fg="#555", bg="#0a0a1a").pack(pady=(sc(2), sc(8)))

        self.board = [[None] * cols for _ in range(rows)]
        self.score = 0
        self.combo_lines = 0
        self.max_combo = 0
        self.running = True
        self.last_cleared = False
        self.animating = False
        self.level_score = 0  # очки набранные на текущем уровне (для триггера босса)
        self.boss_timer_left = 0     # секунд осталось в таймере босса
        self.boss_timer_tick_id = None  # id таймера обратного отсчёта
        self.boss_hp_at_timer_start = 0  # HP босса на момент старта таймера

        self.spawn()

        for key, dx, dy, rot in [
            ("<Left>",-1,0,0),("<Right>",1,0,0),("<Down>",0,1,0),("<Up>",0,0,1),
            ("<a>",-1,0,0),("<d>",1,0,0),("<s>",0,1,0),("<w>",0,0,1),
            ("<A>",-1,0,0),("<D>",1,0,0),("<S>",0,1,0),("<W>",0,0,1),
        ]:
            self.win.bind(key, lambda e, dx=dx, dy=dy, rot=rot: self.action(dx, dy, rot))
        self.win.bind("<space>", lambda e: self.drop())
        self.win.bind("<Escape>", lambda e: self.win.destroy())
        self.win.bind("<b>", lambda e: self._on_ability_btn())
        self.win.bind("<B>", lambda e: self._on_ability_btn())
        self.win.focus_force()
        self.update_hud()
        self.tick()

    def _on_ability_btn(self):
        if self.row_select_mode or self.swing_playing or self.color_select_mode:
            return
        if self.abilities.try_activate(self):
            # способность сама решает что делать в activate():
            # - снаряд → game.ability_active = True
            # - взмах → game.swing_playing = True (через play_swing_animation)
            # - выбор цвета → game.color_select_mode = True
            # - мгновенная → сразу выполняется
            if not (self.ability_active or self.swing_playing
                    or self.row_select_mode or self.color_select_mode):
                # обычная способность без спец. режимов — обновить HUD
                self.update_hud()
                self.draw()

    # ══════════════════════════════════════
    #  Режим выбора строки (для мгновенных способностей)
    # ══════════════════════════════════════
    def start_row_select(self, ability):
        """Вызывается после анимации взмаха."""
        self.swing_playing = False
        self.row_select_mode = True
        self._row_select_ability = ability
        self.canvas.bind("<Button-1>", self._on_row_click)
        self.canvas.bind("<Motion>", self._on_row_hover)
        self._hover_row = -1
        self.update_hud()
        self.draw()

    def _on_row_hover(self, event):
        """Подсветка строки при наведении."""
        row = event.y // SZ
        if row != self._hover_row:
            self._hover_row = row
            self.draw()

    def _on_row_click(self, event):
        """Игрок выбрал строку."""
        row = event.y // SZ
        if not (0 <= row < self.rows):
            return
        ability = self._row_select_ability
        # передать клик в способность (она решает — достаточно или нужно ещё)
        ability.on_row_selected(self, row)
        # если способность ещё ждёт выбора — оставить режим
        if hasattr(ability, 'get_rows_remaining') and ability.get_rows_remaining() > 0:
            return
        # всё выбрано — выйти из режима
        self.canvas.unbind("<Button-1>")
        self.canvas.unbind("<Motion>")
        self.row_select_mode = False
        self._hover_row = -1
        self._row_select_ability = None
        self.abilities.finish_instant()

    # ══════════════════════════════════════
    #  Режим выбора цвета (Imagine Breaker)
    # ══════════════════════════════════════
    def start_color_select(self, ability):
        """Переводит игру в режим выбора цвета кликом по блоку."""
        self.color_select_mode = True
        self._color_select_ability = ability
        self._hover_cell = (-1, -1)
        self.canvas.bind("<Button-1>", self._on_color_click)
        self.canvas.bind("<Motion>", self._on_color_hover)
        self.update_hud()
        self.draw()

    def _on_color_hover(self, event):
        col = event.x // SZ
        row = event.y // SZ
        if (row, col) != self._hover_cell:
            self._hover_cell = (row, col)
            self.draw()

    def _on_color_click(self, event):
        col = event.x // SZ
        row = event.y // SZ
        if not (0 <= row < self.rows and 0 <= col < self.cols):
            return
        color = self.board[row][col]
        if not color:
            return
        self.canvas.unbind("<Button-1>")
        self.canvas.unbind("<Motion>")
        self.color_select_mode = False
        self._hover_cell = (-1, -1)
        ability = self._color_select_ability
        self._color_select_ability = None
        self.abilities.finish_instant()
        ability.on_color_selected(self, color)

    def _collapse_empty(self):
        new = [r for r in self.board if any(r)]
        self.board = [[None]*self.cols for _ in range(self.rows - len(new))] + new

    def spawn(self):
        # определить шанс сложной фигуры для текущего уровня и фазы
        chances = HARD_SHAPE_CHANCE.get(self.esper_level, {"normal": 0, "boss": 0})
        hard_chance = chances["boss"] if self.boss_active else chances["normal"]

        # первая фигура босс-раунда всегда сложная
        force_hard = getattr(self, 'boss_first_piece', False)
        if force_hard:
            self.boss_first_piece = False

        if HARD_SHAPES and (force_hard or random.random() < hard_chance):
            # сложная фигура
            shape = random.choice(HARD_SHAPES)
            self.piece = list(shape)
            self.color = random.choice(COLORS)
        else:
            # обычная фигура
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
        if not self.running or self.animating or self.row_select_mode or self.swing_playing or self.color_select_mode: return
        if self.ability_active and rot and not self.abilities.can_rotate(): return
        p = self.rotate(self.piece) if rot else self.piece
        if self.valid(p, self.px+dx, self.py+dy):
            self.piece, self.px, self.py = p, self.px+dx, self.py+dy
            self.draw()

    def drop(self):
        if not self.running or self.animating or self.row_select_mode or self.swing_playing or self.color_select_mode: return
        while self.valid(self.piece, self.px, self.py+1): self.py += 1
        self.lock()

    def lock(self):
        if self.ability_active:
            cx = self.px + self.piece[0][0]
            cy = self.py + self.piece[0][1]
            self.abilities.on_land(self, cx, cy)
            self._collapse_empty()
            # после взрыва + коллапса могли появиться полные строки
            full = [r for r in range(self.rows) if all(self.board[r])]
            if full:
                self.ability_active = False
                self.animating = True
                self.pending_full = full
                self.pending_lines = len(full)
                lightning_anim(self, full, 0)
                return
            self.ability_active = False
            self.last_cleared = False
            self.combo_lines = 0
            self.spawn()
            self.update_hud()
            self.draw()
            return

        for x, y in self.piece:
            r = self.py + y
            if 0 <= r < self.rows:
                self.board[r][self.px + x] = self.color

        full = [r for r in range(self.rows)
                if all(self.board[r])
                and not any(cell == INDESTRUCTIBLE for cell in self.board[r])]
        if full:
            self.animating = True
            self.pending_full = full
            self.pending_lines = len(full)
            lightning_anim(self, full, 0)
            return
        self.last_cleared = False
        self.combo_lines = 0
        self._finish_lock()

    def apply_line_clear(self):
        full, lines = self.pending_full, self.pending_lines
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

        # ── урон боссу (если босс-раунд активен) ──
        if self.boss_active and self.boss:
            self.boss.hit(gained)                   # урон = набранные очки
            self.boss_hp_bar.update(self.boss)
            if self.boss.is_defeated():
                self._on_boss_defeated()
                return

        # ── проверка триггера босса (если НЕ в босс-раунде) ──
        if not self.boss_active:
            self._check_boss_trigger()

        # повторная проверка полных строк (без неразрушаемых)
        new_full = [r for r in range(self.rows)
                    if all(self.board[r])
                    and not any(cell == INDESTRUCTIBLE for cell in self.board[r])]
        if new_full:
            self.pending_full = new_full
            self.pending_lines = len(new_full)
            lightning_anim(self, new_full, 0)
            return

        self.animating = False
        self._finish_lock()

    def _check_boss_trigger(self):
        """Проверить, нужно ли запустить босс-раунд."""
        if self.boss_active or self.esper_level >= 5:
            return
        lvl_info = ESPER_LEVELS.get(self.esper_level, {})
        ns = lvl_info.get("next_score")
        if ns is not None and self.level_score >= ns:
            self._start_boss_fight()

    def _start_boss_fight(self):
        """Запустить босс-раунд."""
        self.boss = BossFight(self.esper_level, self.char_file, self.win)
        self.boss_active = True
        self.boss_first_piece = True
        self.boss_hp_bar.show()
        self.boss_hp_bar.update(self.boss)
        # запустить таймер босса
        self._start_boss_timer()
        self.update_hud()
        self.draw()

    def _start_boss_timer(self):
        """Запустить (или перезапустить) обратный отсчёт босс-раунда."""
        timer_cfg = BOSS_TIMER.get(self.esper_level, {"timer_sec": 30, "min_damage": 200})
        self.boss_timer_left = timer_cfg["timer_sec"]
        self.boss_min_damage = timer_cfg.get("min_damage", 0)
        self.boss_hp_at_timer_start = self.boss.hp if self.boss else 0
        self.boss_damage_this_cycle = 0  # урон нанесённый за этот цикл
        # отменить предыдущий таймер если был
        if self.boss_timer_tick_id:
            try: self.win.after_cancel(self.boss_timer_tick_id)
            except Exception: pass
        self._boss_timer_tick()

    def _boss_timer_tick(self):
        """Одна секунда таймера босса."""
        if not self.win.winfo_exists() or not self.boss_active:
            return
        self.boss_timer_left -= 1

        # обновить счётчик урона за цикл
        hp_now = self.boss.hp if self.boss else 0
        self.boss_damage_this_cycle = self.boss_hp_at_timer_start - hp_now

        self.draw()  # обновить отрисовку таймера

        if self.boss_timer_left <= 0:
            # время вышло — проверить урон против порога
            if self.boss_damage_this_cycle >= self.boss_min_damage:
                # успех: бонус к зарядке способности = нанесённый урон
                self.abilities.add_charge(self.boss_damage_this_cycle)
                self.update_hud()
            else:
                # провал: штраф — 3 неразрушаемые фигуры
                self._spawn_penalty_blocks()
            # перезапустить таймер
            if self.boss_active:
                self._start_boss_timer()
            return

        self.boss_timer_tick_id = self.win.after(1000, self._boss_timer_tick)

    def _spawn_penalty_blocks(self):
        """Разместить 3 неразрушаемые фигуры: слева, по центру, справа."""
        positions = [1, self.cols // 2 - 1, self.cols - 3]  # x-координаты
        shape = [(0,0),(1,0),(0,1),(1,1)]  # блок 2×2

        for px in positions:
            # найти y — мгновенно уронить до препятствия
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

            # поставить неразрушаемые блоки
            for sx, sy in shape:
                r, c = py + sy, px + sx
                if 0 <= r < self.rows and 0 <= c < self.cols:
                    if self.board[r][c] is None:
                        self.board[r][c] = INDESTRUCTIBLE
                    elif r <= 1:
                        # нет места наверху — Game Over
                        self.running = False
                        return
        self.draw()

    def _on_boss_defeated(self):
        """Босс побеждён — повысить уровень, убрать неразрушаемые."""
        self.boss_active = False
        self.boss = None
        self.boss_hp_bar.hide()
        self.level_score = 0

        # остановить таймер
        if self.boss_timer_tick_id:
            try: self.win.after_cancel(self.boss_timer_tick_id)
            except Exception: pass
            self.boss_timer_tick_id = None

        # убрать все неразрушаемые блоки
        for r in range(self.rows):
            for c in range(self.cols):
                if self.board[r][c] == INDESTRUCTIBLE:
                    self.board[r][c] = None
        self._collapse_empty()

        # проверить — может после удаления неразрушаемых появились полные строки
        full = [r for r in range(self.rows)
                if all(self.board[r])
                and not any(cell == INDESTRUCTIBLE for cell in self.board[r])]
        if full:
            self.animating = True
            self.pending_full = full
            self.pending_lines = len(full)
            lightning_anim(self, full, 0)
            # левелап после анимации в apply_line_clear
            if self.esper_level < 5:
                self.esper_level += 1
                self.abilities.set_level(self.esper_level)
                self.char_panel.update_level(self.esper_level, self.score,
                                             self.level_score, self.boss_active)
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
        self.update_hud()
        self.draw()

    def update_hud(self):
        ab = self.abilities
        self.hud.update(
            score=self.score, combo_lines=self.combo_lines,
            esper_level=self.esper_level, ability=ab.ability,
            charge=ab.charge, ready=ab.ready,
            ability_desc=ab.get_description(),
        )
        # передаём level_score и boss_active для текста на панели персонажа
        self.char_panel.update_score(self.esper_level, self.score,
                                     self.level_score, self.boss_active)

    def get_delay(self):
        lvl = ESPER_LEVELS.get(self.esper_level, {})
        return lvl.get("delay", 400)

    def tick(self):
        if not self.win.winfo_exists(): return
        if self.animating:
            self.win.after(50, self.tick)
            return
        if self.swing_playing:
            self.win.after(100, self.tick)
            return
        if self.row_select_mode:
            self.win.after(100, self.tick)
            return
        if self.color_select_mode:
            self.win.after(100, self.tick)
            return
        if self.running:
            if self.valid(self.piece, self.px, self.py+1): self.py += 1
            else: self.lock()
            self.draw()
            self.win.after(self.get_delay(), self.tick)
        else:
            self._show_game_over()

    def _show_game_over(self):
        GameOverDialog(self.parent, self.records_mgr, self.score, self.max_combo,
                       on_close=lambda: self.win.destroy() if self.win.winfo_exists() else None)
        cv = self.canvas
        w, h = self.cols * SZ, self.rows * SZ
        cv.create_rectangle(0, 0, w, h, fill="black", stipple="gray50")
        cv.create_text(w//2, h//2, text="GAME OVER", fill="white",
                       font=("Arial", font_sc(24), "bold"))

    def draw(self):
        cv = self.canvas
        cv.delete("all")
        for r in range(self.rows):
            for c in range(self.cols):
                cell = self.board[r][c]
                if cell == INDESTRUCTIBLE:
                    # неразрушаемый блок — серый с красной обводкой
                    cv.create_rectangle(c*SZ, r*SZ, c*SZ+SZ, r*SZ+SZ,
                                        fill=INDESTRUCTIBLE_COLOR,
                                        outline=INDESTRUCTIBLE_OUTLINE, width=2)
                    cv.create_text(c*SZ + SZ//2, r*SZ + SZ//2,
                                   text="✕", font=("Arial", max(8, SZ//3), "bold"),
                                   fill=INDESTRUCTIBLE_OUTLINE)
                elif cell:
                    cv.create_rectangle(c*SZ, r*SZ, c*SZ+SZ, r*SZ+SZ,
                                        fill=cell, outline="gray")

        # таймер босса (сверху поля)
        if self.boss_active and self.boss_timer_left > 0:
            w = self.cols * SZ
            # фон таймера
            cv.create_rectangle(0, 0, w, SZ,
                                fill="#0a0a1a", stipple="gray75")
            # цвет таймера: красный если мало времени
            timer_color = "#ff4444" if self.boss_timer_left <= 10 else "#ffa500"
            # цвет урона: зелёный если порог достигнут, иначе жёлтый
            dmg = getattr(self, 'boss_damage_this_cycle', 0)
            req = getattr(self, 'boss_min_damage', 0)
            dmg_color = "#00ff88" if dmg >= req else "#ffcc00"
            # текст: таймер слева, урон справа
            cv.create_text(sc(5), SZ // 2,
                           text=f"⏱ {self.boss_timer_left} сек",
                           font=("Consolas", font_sc(10), "bold"),
                           fill=timer_color, anchor="w")
            cv.create_text(w - sc(5), SZ // 2,
                           text=f"Урон: {dmg:,}/{req:,}",
                           font=("Consolas", font_sc(10), "bold"),
                           fill=dmg_color, anchor="e")
        # подсветка строки в режиме выбора
        if self.row_select_mode and self._row_select_ability:
            ab = self._row_select_ability
            w = self.cols * SZ
            # затемнить всё поле
            cv.create_rectangle(0, 0, w, self.rows * SZ,
                                fill="black", stipple="gray25")
            # показать уже выбранные строки (зелёным)
            selected = ab.get_selected_rows() if hasattr(ab, 'get_selected_rows') else []
            for sr in selected:
                if 0 <= sr < self.rows:
                    y = sr * SZ
                    cv.create_rectangle(0, y, w, y + SZ,
                                        fill="#27ae60", stipple="gray50",
                                        outline="#2ecc71", width=2)
                    cv.create_text(w // 2, y + SZ // 2,
                                   text="✓", font=("Arial", font_sc(14), "bold"),
                                   fill="white")
            # подсветить строку под курсором
            hr = getattr(self, '_hover_row', -1)
            if 0 <= hr < self.rows and hr not in selected:
                y = hr * SZ
                cv.create_rectangle(0, y, w, y + SZ,
                                    fill="#fd79a8", stipple="gray50",
                                    outline="#e84393", width=2)
                cv.create_text(w // 2, y + SZ // 2,
                               text=f"{ab.icon} Нажмите чтобы выбрать",
                               font=("Arial", font_sc(9), "bold"), fill="white")
            # подсказка сверху
            remaining = ab.get_rows_remaining() if hasattr(ab, 'get_rows_remaining') else 1
            if remaining > 1:
                hint = f"Выберите {remaining} строки ({len(selected)} уже выбрано)"
            elif remaining == 1 and selected:
                hint = f"Выберите ещё 1 строку ({len(selected)} уже выбрано)"
            else:
                hint = f"Выберите строку — {ab.name}!"
            cv.create_text(w // 2, SZ // 2,
                           text=hint,
                           font=("Arial", font_sc(11), "bold"), fill="#ffd700")

        # подсветка цвета в режиме выбора (Imagine Breaker)
        if self.color_select_mode:
            w = self.cols * SZ
            cv.create_rectangle(0, 0, w, self.rows * SZ,
                                fill="black", stipple="gray25")
            # подсветить все блоки того же цвета что под курсором
            hr, hc = getattr(self, '_hover_cell', (-1, -1))
            hover_color = None
            if 0 <= hr < self.rows and 0 <= hc < self.cols:
                hover_color = self.board[hr][hc]
            if hover_color:
                for r in range(self.rows):
                    for c in range(self.cols):
                        if self.board[r][c] == hover_color:
                            cv.create_rectangle(c*SZ, r*SZ, c*SZ+SZ, r*SZ+SZ,
                                                fill=hover_color, outline="#a29bfe", width=2)
            cv.create_text(w // 2, SZ // 2,
                           text="✋ Кликните на цвет для уничтожения!",
                           font=("Arial", font_sc(11), "bold"), fill="#ffd700")

        # текущая фигура (не рисуем в режиме выбора)
        if not self.row_select_mode and not self.color_select_mode:
            for x, y in self.piece:
                px_s, py_s = (self.px+x)*SZ, (self.py+y)*SZ
                if self.ability_active:
                    self.abilities.draw_piece(cv, px_s, py_s)
                else:
                    cv.create_rectangle(px_s, py_s, px_s+SZ, py_s+SZ,
                                        fill=self.color, outline="white")
