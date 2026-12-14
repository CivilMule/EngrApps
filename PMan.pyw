import random
import sys
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QBrush
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget

TILE_SIZE = 24

# Map legend:
# '#' = Wall, '.' = Pellet, 'o' = Power Pellet, ' ' = Empty
# 'P' = Pac-Man spawn, 'G' = Ghost house, '-' = Ghost door
MAZE_LAYOUT = [
    "###################",
    "#........#........#",
    "#o##.###.#.###.##o#",
    "#.................#",
    "#.##.#.#####.#.##.#",
    "#....#...#...#....#",
    "####.### # ###.####",
    "   #.#       #.#   ",
    "####.# ##-## #.####",
    "    .  #GGG#  .    ",
    "####.# ##### #.####",
    "   #.#       #.#   ",
    "####.# ##### #.####",
    "#........#........#",
    "#.##.###.#.###.##.#",
    "#o.#.....P.....#.o#",
    "##.#.#.#####.#.#.##",
    "#....#...#...#....#",
    "#.######.#.######.#",
    "#.................#",
    "###################",
]

ROWS = len(MAZE_LAYOUT)
COLS = len(MAZE_LAYOUT[0])
HUD_HEIGHT = 44

DIRS = {
    "LEFT": (-1, 0),
    "RIGHT": (1, 0),
    "UP": (0, -1),
    "DOWN": (0, 1),
    "NONE": (0, 0),
}
OPPOSITE = {
    "LEFT": "RIGHT",
    "RIGHT": "LEFT",
    "UP": "DOWN",
    "DOWN": "UP",
    "NONE": "NONE",
}


class Entity:
    def __init__(self, col: int, row: int, speed: int):
        self.start_col = col
        self.start_row = row
        self.x = col * TILE_SIZE
        self.y = row * TILE_SIZE
        self.speed = speed
        self.direction = "NONE"

    def reset(self):
        self.x = self.start_col * TILE_SIZE
        self.y = self.start_row * TILE_SIZE
        self.direction = "NONE"

    def is_aligned(self) -> bool:
        return self.x % TILE_SIZE == 0 and self.y % TILE_SIZE == 0

    def grid_pos(self) -> tuple[int, int]:
        return self.x // TILE_SIZE, self.y // TILE_SIZE

    def move_step(self):
        dx, dy = DIRS[self.direction]
        self.x += dx * self.speed
        self.y += dy * self.speed

        # Horizontal tunnel wrap-around
        max_x = COLS * TILE_SIZE
        if self.x < -TILE_SIZE:
            self.x = max_x
        elif self.x > max_x:
            self.x = -TILE_SIZE


class PacMan(Entity):
    def __init__(self, col: int, row: int):
        super().__init__(col, row, speed=3)
        self.next_direction = "LEFT"
        self.direction = "LEFT"
        self.facing = "LEFT"
        self.mouth_angle = 20
        self.mouth_opening = True

    def reset(self):
        super().reset()
        self.direction = "LEFT"
        self.next_direction = "LEFT"
        self.facing = "LEFT"

    def animate_mouth(self):
        if self.direction == "NONE":
            self.mouth_angle = 20
            return
        if self.mouth_opening:
            self.mouth_angle += 5
            if self.mouth_angle >= 42:
                self.mouth_opening = False
        else:
            self.mouth_angle -= 5
            if self.mouth_angle <= 4:
                self.mouth_opening = True


class Ghost(Entity):
    def __init__(self, col: int, row: int, color: QColor, name: str):
        super().__init__(col, row, speed=2)
        self.color = color
        self.name = name
        self.direction = "UP"
        self.frightened = False

    def reset(self):
        super().reset()
        self.direction = "UP"
        self.speed = 2
        self.frightened = False


class PacManWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(COLS * TILE_SIZE, ROWS * TILE_SIZE + HUD_HEIGHT)
        self.setFocusPolicy(Qt.StrongFocus)

        self.high_score = 0
        self.init_game()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.game_tick)
        self.timer.start(25)  # 40 FPS

    def init_game(self):
        self.grid = [list(row) for row in MAZE_LAYOUT]
        self.score = 0
        self.lives = 3
        self.frightened_ticks = 0
        self.paused = False
        self.game_over = False
        self.won = False
        self.pellets_left = 0

        pac_pos = (9, 15)
        ghost_spawns = []

        for r in range(ROWS):
            for c in range(COLS):
                ch = self.grid[r][c]
                if ch in (".", "o"):
                    self.pellets_left += 1
                elif ch == "P":
                    pac_pos = (c, r)
                    self.grid[r][c] = " "
                elif ch == "G":
                    ghost_spawns.append((c, r))
                    self.grid[r][c] = " "

        self.pacman = PacMan(*pac_pos)

        ghost_configs = [
            (QColor("#FF0000"), "Blinky"),
            (QColor("#FFB8FF"), "Pinky"),
            (QColor("#00FFFF"), "Inky"),
            (QColor("#FFB852"), "Clyde"),
        ]
        self.ghosts: list[Ghost] = []
        for i, (color, name) in enumerate(ghost_configs):
            col, row = ghost_spawns[i % len(ghost_spawns)]
            self.ghosts.append(Ghost(col, row, color, name))

    def is_wall(self, col: int, row: int, is_ghost: bool = False) -> bool:
        if row < 0 or row >= ROWS:
            return True
        if col < 0 or col >= COLS:
            return False  # Allow tunnel wrap-around
        cell = self.grid[row][col]
        if cell == "#":
            return True
        if cell == "-" and not is_ghost:
            return True
        return False

    def can_move(self, entity: Entity, direction: str, is_ghost: bool = False) -> bool:
        if direction == "NONE":
            return False
        col, row = entity.grid_pos()
        dx, dy = DIRS[direction]
        return not self.is_wall(col + dx, row + dy, is_ghost=is_ghost)

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key_Left, Qt.Key_A):
            self.pacman.next_direction = "LEFT"
        elif key in (Qt.Key_Right, Qt.Key_D):
            self.pacman.next_direction = "RIGHT"
        elif key in (Qt.Key_Up, Qt.Key_W):
            self.pacman.next_direction = "UP"
        elif key in (Qt.Key_Down, Qt.Key_S):
            self.pacman.next_direction = "DOWN"
        elif key == Qt.Key_P and not self.game_over and not self.won:
            self.paused = not self.paused
            self.update()
        elif key in (Qt.Key_R, Qt.Key_Space) and (self.game_over or self.won):
            self.init_game()
            self.update()

    def game_tick(self):
        if self.paused or self.game_over or self.won:
            return

        if self.frightened_ticks > 0:
            self.frightened_ticks -= 1
            if self.frightened_ticks == 0:
                for g in self.ghosts:
                    g.frightened = False

        self.update_pacman()
        self.update_ghosts()
        self.check_collisions()
        self.update()

    def update_pacman(self):
        p = self.pacman

        # Allow immediate 180-degree reversal mid-tile
        if p.next_direction == OPPOSITE[p.direction] and p.direction != "NONE":
            p.direction = p.next_direction
            p.facing = p.direction

        if p.is_aligned():
            if self.can_move(p, p.next_direction):
                p.direction = p.next_direction
                p.facing = p.direction
            elif not self.can_move(p, p.direction):
                p.direction = "NONE"

            col, row = p.grid_pos()
            if 0 <= col < COLS and 0 <= row < ROWS:
                cell = self.grid[row][col]
                if cell == ".":
                    self.grid[row][col] = " "
                    self.score += 10
                    self.pellets_left -= 1
                elif cell == "o":
                    self.grid[row][col] = " "
                    self.score += 50
                    self.pellets_left -= 1
                    self.frightened_ticks = 280  # ~7 seconds
                    for g in self.ghosts:
                        g.frightened = True

                self.high_score = max(self.high_score, self.score)
                if self.pellets_left == 0:
                    self.won = True

        p.move_step()
        p.animate_mouth()

    def update_ghosts(self):
        px, py = self.pacman.grid_pos()

        for g in self.ghosts:
            if g.is_aligned():
                # Update speed only on tile boundaries to stay grid-aligned
                g.speed = 1 if g.frightened else 2

                valid_dirs = [
                    d for d in ("UP", "DOWN", "LEFT", "RIGHT")
                    if self.can_move(g, d, is_ghost=True)
                ]
                # Avoid reversing unless trapped
                non_reverse = [d for d in valid_dirs if d != OPPOSITE[g.direction]]
                choices = non_reverse if non_reverse else valid_dirs

                if choices:
                    gx, gy = g.grid_pos()
                    if g.frightened:
                        # Run away or move randomly
                        g.direction = random.choice(choices)
                    elif random.random() < 0.7:
                        # Chase Pac-Man using Manhattan distance
                        g.direction = min(
                            choices,
                            key=lambda d: abs((gx + DIRS[d][0]) - px) + abs((gy + DIRS[d][1]) - py),
                        )
                    else:
                        g.direction = random.choice(choices)

            g.move_step()

    def check_collisions(self):
        px, py = self.pacman.x, self.pacman.y
        for g in self.ghosts:
            if abs(px - g.x) < TILE_SIZE * 0.7 and abs(py - g.y) < TILE_SIZE * 0.7:
                if g.frightened:
                    self.score += 200
                    self.high_score = max(self.high_score, self.score)
                    g.reset()
                else:
                    self.lives -= 1
                    if self.lives <= 0:
                        self.game_over = True
                    else:
                        self.pacman.reset()
                        for ghost in self.ghosts:
                            ghost.reset()
                    break

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor("#000000"))

        self.draw_hud(painter)

        painter.save()
        painter.translate(0, HUD_HEIGHT)
        self.draw_maze(painter)
        self.draw_pacman(painter)
        for ghost in self.ghosts:
            self.draw_ghost(painter, ghost)
        painter.restore()

        if self.paused:
            self.draw_overlay(painter, "PAUSED", "Press P to resume")
        elif self.game_over:
            self.draw_overlay(painter, "GAME OVER", "Press R or Space to restart")
        elif self.won:
            self.draw_overlay(painter, "YOU WIN!", "Press R or Space to play again")

    def draw_hud(self, painter: QPainter):
        painter.setPen(QColor("#FFFFFF"))
        painter.setFont(QFont("Consolas", 12, QFont.Bold))
        painter.drawText(12, 28, f"SCORE: {self.score}")
        painter.drawText(160, 28, f"HIGH: {self.high_score}")

        # Draw remaining lives as mini Pac-Men
        painter.setBrush(QBrush(QColor("#FFFF00")))
        painter.setPen(Qt.NoPen)
        for i in range(self.lives):
            x = self.width() - 28 - i * 24
            painter.drawPie(QRectF(x, 12, 18, 18), 35 * 16, 290 * 16)

    def draw_maze(self, painter: QPainter):
        wall_brush = QBrush(QColor("#1919A6"))
        wall_pen = QPen(QColor("#3B3BFF"), 1.5)
        pellet_brush = QBrush(QColor("#FFB8AE"))

        for r in range(ROWS):
            for c in range(COLS):
                cell = self.grid[r][c]
                x, y = c * TILE_SIZE, r * TILE_SIZE
                if cell == "#":
                    painter.setBrush(wall_brush)
                    painter.setPen(wall_pen)
                    painter.drawRoundedRect(QRectF(x + 2, y + 2, TILE_SIZE - 4, TILE_SIZE - 4), 4, 4)
                elif cell == "-":
                    painter.setPen(QPen(QColor("#FFB8FF"), 3))
                    painter.drawLine(x, y + TILE_SIZE // 2, x + TILE_SIZE, y + TILE_SIZE // 2)
                elif cell == ".":
                    painter.setBrush(pellet_brush)
                    painter.setPen(Qt.NoPen)
                    painter.drawEllipse(QPointF(x + TILE_SIZE / 2, y + TILE_SIZE / 2), 2.5, 2.5)
                elif cell == "o":
                    painter.setBrush(pellet_brush)
                    painter.setPen(Qt.NoPen)
                    painter.drawEllipse(QPointF(x + TILE_SIZE / 2, y + TILE_SIZE / 2), 6, 6)

    def draw_pacman(self, painter: QPainter):
        p = self.pacman
        angle_map = {"RIGHT": 0, "UP": 90, "LEFT": 180, "DOWN": 270}
        base_angle = angle_map.get(p.facing, 0)
        start_angle = int((base_angle + p.mouth_angle) * 16)
        span_angle = int((360 - 2 * p.mouth_angle) * 16)

        painter.setBrush(QBrush(QColor("#FFFF00")))
        painter.setPen(Qt.NoPen)
        rect = QRectF(p.x + 2, p.y + 2, TILE_SIZE - 4, TILE_SIZE - 4)
        painter.drawPie(rect, start_angle, span_angle)

    def draw_ghost(self, painter: QPainter, g: Ghost):
        x, y = g.x + 2, g.y + 2
        w, h = TILE_SIZE - 4, TILE_SIZE - 4

        if g.frightened:
            # Flash white near the end of frightened mode
            if self.frightened_ticks < 80 and (self.frightened_ticks // 8) % 2 == 0:
                body_color = QColor("#FFFFFF")
            else:
                body_color = QColor("#2121DE")
        else:
            body_color = g.color

        path = QPainterPath()
        path.moveTo(x, y + h)
        path.lineTo(x, y + h / 2)
        path.arcTo(QRectF(x, y, w, h), 180, -180)
        path.lineTo(x + w, y + h)
        # Wavy bottom
        path.lineTo(x + w * 0.75, y + h - 3)
        path.lineTo(x + w * 0.5, y + h)
        path.lineTo(x + w * 0.25, y + h - 3)
        path.closeSubpath()

        painter.setBrush(QBrush(body_color))
        painter.setPen(Qt.NoPen)
        painter.drawPath(path)

        # Eyes
        painter.setBrush(QBrush(QColor("#FFFFFF")))
        painter.drawEllipse(QRectF(x + 3.5, y + 5, 5, 6))
        painter.drawEllipse(QRectF(x + 11.5, y + 5, 5, 6))

        dx, dy = DIRS[g.direction]
        pupil_color = QColor("#FF0000") if g.frightened else QColor("#00008B")
        painter.setBrush(QBrush(pupil_color))
        painter.drawEllipse(QRectF(x + 5 + dx, y + 6.5 + dy, 2.5, 3))
        painter.drawEllipse(QRectF(x + 13 + dx, y + 6.5 + dy, 2.5, 3))

    def draw_overlay(self, painter: QPainter, title: str, subtitle: str):
        painter.fillRect(self.rect(), QColor(0, 0, 0, 165))
        painter.setPen(QColor("#FFFF00"))
        painter.setFont(QFont("Consolas", 26, QFont.Bold))
        painter.drawText(self.rect().adjusted(0, -30, 0, -30), Qt.AlignCenter, title)
        painter.setPen(QColor("#FFFFFF"))
        painter.setFont(QFont("Consolas", 13))
        painter.drawText(self.rect().adjusted(0, 25, 0, 25), Qt.AlignCenter, subtitle)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pac-Man (PySide6)")
        self.game = PacManWidget()
        self.setCentralWidget(self.game)
        self.setFixedSize(self.game.size())


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())