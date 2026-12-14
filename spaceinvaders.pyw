import tkinter as tk
import random

class SpaceInvaders:
    def __init__(self, root):
        self.root = root
        self.root.title("Space Invaders")
        self.root.resizable(False, False)

        # Game constants
        self.WIDTH = 600
        self.HEIGHT = 700
        self.PLAYER_SPEED = 15
        self.BULLET_SPEED = -10
        self.ALIEN_BULLET_SPEED = 5
        self.ALIEN_SPEED_X = 2

        # Canvas setup
        self.canvas = tk.Canvas(root, width=self.WIDTH, height=self.HEIGHT, bg="black")
        self.canvas.pack()

        # Game state variables
        self.score = 0
        self.lives = 3
        self.game_over = False
        self.player_bullet = None
        self.alien_bullets = []
        self.aliens = []
        self.keys = {}

        # UI Overlay
        self.score_text = self.canvas.create_text(
            10, 10, anchor="nw", fill="white", font=("Arial", 14), text=f"Score: {self.score}"
        )
        self.lives_text = self.canvas.create_text(
            self.WIDTH - 10, 10, anchor="ne", fill="white", font=("Arial", 14), text=f"Lives: {self.lives}"
        )

        # Bind controls
        self.root.bind("<KeyPress>", self.key_down)
        self.root.bind("<KeyRelease>", self.key_up)

        # Build game
        self.setup_game()
        self.game_loop()

    def setup_game(self):
        # Create Player (Green Triangle)
        p_x, p_y = self.WIDTH // 2, self.HEIGHT - 40
        self.player = self.canvas.create_polygon(
            p_x, p_y - 15, p_x - 20, p_y + 15, p_x + 20, p_y + 15, fill="green", tags="player"
        )

        # Create Aliens (5 rows x 8 columns)
        rows, cols = 5, 8
        colors = ["#FF4136", "#FF851B", "#FFDC00", "#2ECC40", "#7FDBFF"]
        for row in range(rows):
            for col in range(cols):
                x = 60 + col * 60
                y = 60 + row * 40
                color = colors[row]
                alien = self.canvas.create_rectangle(
                    x - 18, y - 12, x + 18, y + 12, fill=color, outline="white", tags="alien"
                )
                self.aliens.append(alien)

    def key_down(self, event):
        self.keys[event.keysym] = True
        if event.keysym == "space":
            self.shoot_bullet()

    def key_up(self, event):
        self.keys[event.keysym] = False

    def shoot_bullet(self):
        if self.player_bullet is None and not self.game_over:
            px1, py1, px2, py2, px3, py3 = self.canvas.coords(self.player)
            bx = (px1 + px2 + px3) / 3
            by = py1
            self.player_bullet = self.canvas.create_rectangle(
                bx - 2, by - 10, bx + 2, by, fill="yellow"
            )

    def move_player(self):
        coords = self.canvas.coords(self.player)
        if not coords:
            return
            
        px1 = coords[0]
        if (self.keys.get("Left") or self.keys.get("a")) and px1 > 25:
            self.canvas.move(self.player, -self.PLAYER_SPEED, 0)
        if (self.keys.get("Right") or self.keys.get("d")) and px1 < self.WIDTH - 25:
            self.canvas.move(self.player, self.PLAYER_SPEED, 0)

    def update_bullets(self):
        # Move Player Bullet
        if self.player_bullet:
            self.canvas.move(self.player_bullet, 0, self.BULLET_SPEED)
            bx1, by1, bx2, by2 = self.canvas.coords(self.player_bullet)

            if by2 < 0:
                self.canvas.delete(self.player_bullet)
                self.player_bullet = None
            else:
                # Check collision with aliens
                hit_alien = None
                for alien in self.aliens:
                    ax1, ay1, ax2, ay2 = self.canvas.coords(alien)
                    if bx1 < ax2 and bx2 > ax1 and by1 < ay2 and by2 > ay1:
                        hit_alien = alien
                        break

                if hit_alien:
                    self.canvas.delete(self.player_bullet)
                    self.canvas.delete(hit_alien)
                    self.player_bullet = None
                    self.aliens.remove(hit_alien)
                    self.score += 100
                    self.canvas.itemconfig(self.score_text, text=f"Score: {self.score}")

        # Move Alien Bullets
        for bullet in self.alien_bullets[:]:
            self.canvas.move(bullet, 0, self.ALIEN_BULLET_SPEED)
            bx1, by1, bx2, by2 = self.canvas.coords(bullet)

            if by1 > self.HEIGHT:
                self.canvas.delete(bullet)
                self.alien_bullets.remove(bullet)
            else:
                # Collision with player
                px1, py1, px2, py2, px3, py3 = self.canvas.coords(self.player)
                if bx1 < max(px2, px3) and bx2 > min(px2, px3) and by2 > py1 and by1 < py2:
                    self.canvas.delete(bullet)
                    self.alien_bullets.remove(bullet)
                    self.player_hit()

    def update_aliens(self):
        if not self.aliens:
            self.win_game()
            return

        # Check edge collisions
        shift_down = False
        for alien in self.aliens:
            ax1, ay1, ax2, ay2 = self.canvas.coords(alien)
            if (ax2 >= self.WIDTH - 10 and self.ALIEN_SPEED_X > 0) or (ax1 <= 10 and self.ALIEN_SPEED_X < 0):
                self.ALIEN_SPEED_X *= -1
                shift_down = True
                break

        # Move aliens
        for alien in self.aliens:
            if shift_down:
                self.canvas.move(alien, 0, 15)
            else:
                self.canvas.move(alien, self.ALIEN_SPEED_X, 0)

            # Check if aliens reached the bottom
            ax1, ay1, ax2, ay2 = self.canvas.coords(alien)
            if ay2 >= self.HEIGHT - 50:
                self.end_game("Aliens reached Earth!")

        # Alien attacks
        if random.random() < 0.03 and len(self.alien_bullets) < 4:
            shooter = random.choice(self.aliens)
            ax1, ay1, ax2, ay2 = self.canvas.coords(shooter)
            bullet = self.canvas.create_rectangle(
                (ax1 + ax2)/2 - 2, ay2, (ax1 + ax2)/2 + 2, ay2 + 10, fill="red"
            )
            self.alien_bullets.append(bullet)

    def player_hit(self):
        self.lives -= 1
        self.canvas.itemconfig(self.lives_text, text=f"Lives: {self.lives}")
        if self.lives <= 0:
            self.end_game("GAME OVER")

    def end_game(self, message):
        self.game_over = True
        self.canvas.create_text(
            self.WIDTH // 2, self.HEIGHT // 2, text=message, fill="red", font=("Arial", 30, "bold")
        )

    def win_game(self):
        self.game_over = True
        self.canvas.create_text(
            self.WIDTH // 2, self.HEIGHT // 2, text="YOU WIN!", fill="green", font=("Arial", 30, "bold")
        )

    def game_loop(self):
        if not self.game_over:
            self.move_player()
            self.update_bullets()
            self.update_aliens()
            self.root.after(20, self.game_loop)

if __name__ == "__main__":
    root = tk.Tk()
    game = SpaceInvaders(root)
    root.mainloop()