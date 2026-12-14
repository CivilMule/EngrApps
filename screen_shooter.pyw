import pygame
import pyautogui
import sys
import math
import random

# Physics settings
TILE_SIZE = 50       # Size of the screen fragments 
GRAVITY = 1500       # How fast the pieces fall down
BOUNCE = 0.4         # How bouncy the pieces are 
FRICTION = 0.8       # How quickly pieces slide to a stop

class Fragment:
    def __init__(self, image, x, y):
        self.image = image
        self.x = float(x)
        self.y = float(y)
        self.w = image.get_width()
        self.h = image.get_height()
        self.vx = 0.0
        self.vy = 0.0
        self.active = False 

def draw_time_bomb(surface, x, y, time_left, font):
    # Draw dynamite sticks (Red blocks)
    pygame.draw.rect(surface, (200, 30, 30), (x - 25, y - 30, 15, 60))
    pygame.draw.rect(surface, (200, 30, 30), (x - 5, y - 30, 15, 60))
    pygame.draw.rect(surface, (200, 30, 30), (x + 15, y - 30, 15, 60))
    
    # Draw black straps holding them together
    pygame.draw.rect(surface, (20, 20, 20), (x - 30, y - 15, 65, 8))
    pygame.draw.rect(surface, (20, 20, 20), (x - 30, y + 10, 65, 8))

    # Draw the digital clock display box
    pygame.draw.rect(surface, (40, 40, 40), (x - 20, y - 10, 45, 24))
    
    # Render the countdown text
    time_str = f"{max(0, time_left):.1f}"
    text = font.render(time_str, True, (255, 50, 50))
    text_rect = text.get_rect(center=(x + 2, y + 2))
    surface.blit(text, text_rect)

def main():
    pygame.init()
    pygame.font.init()
    font = pygame.font.SysFont("courier", 20, bold=True)

    # 1. Take a screenshot
    print("Taking screenshot... get ready!")
    screenshot = pyautogui.screenshot()
    screenshot_mode = screenshot.mode
    screenshot_size = screenshot.size
    screenshot_data = screenshot.tobytes()
    bg_image = pygame.image.fromstring(screenshot_data, screenshot_size, screenshot_mode)

    # 2. Setup the full screen display
    screen = pygame.display.set_mode(screenshot_size, pygame.FULLSCREEN)
    pygame.display.set_caption("Screen Timebomb")
    pygame.mouse.set_visible(False) # Hide the mouse cursor completely
    screen_w, screen_h = screenshot_size

    # 3. Chop the screen up into fragments
    print("Generating screen fragments...")
    fragments = []
    for y in range(0, screen_h, TILE_SIZE):
        for x in range(0, screen_w, TILE_SIZE):
            rect = pygame.Rect(x, y, TILE_SIZE, TILE_SIZE)
            rect.width = min(TILE_SIZE, screen_w - x)
            rect.height = min(TILE_SIZE, screen_h - y)
            
            image_slice = bg_image.subsurface(rect).copy()
            fragments.append(Fragment(image_slice, x, y))

    # Game State Variables
    state = "TICKING" 
    bomb_pos = (screen_w // 2, screen_h // 2) # Center of the screen
    bomb_timer = 3.0 # 3 second countdown
    
    clock = pygame.time.Clock()
    running = True

    while running:
        dt = clock.tick(60) / 1000.0 

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE: 
                    running = False

        # --- UPDATE LOGIC ---
        if state == "TICKING":
            bomb_timer -= dt
            if bomb_timer <= 0:
                # EXPLOSION!
                state = "SHATTERED"
                ex, ey = bomb_pos
                
                for f in fragments:
                    f.active = True
                    fx = f.x + (f.w / 2)
                    fy = f.y + (f.h / 2)
                    dx = fx - ex
                    dy = fy - ey
                    dist = math.hypot(dx, dy)
                    if dist < 1: dist = 1
                    
                    # Force calculation
                    force = (200000 / (dist + 50)) + 300
                    
                    f.vx += (dx / dist) * force + random.uniform(-100, 100)
                    f.vy += (dy / dist) * force - random.uniform(400, 900)

        elif state == "SHATTERED":
            for f in fragments:
                if not f.active: continue
                
                f.vy += GRAVITY * dt
                f.x += f.vx * dt
                f.y += f.vy * dt
                
                if f.y + f.h >= screen_h:
                    f.y = screen_h - f.h
                    f.vy = -f.vy * BOUNCE
                    f.vx *= FRICTION
                    
                    if abs(f.vy) < 20: f.vy = 0
                    if abs(f.vx) < 10: f.vx = 0

        # --- DRAWING ---
        if state == "TICKING":
            screen.blit(bg_image, (0, 0))
            draw_time_bomb(screen, bomb_pos[0], bomb_pos[1], bomb_timer, font)
                
        elif state == "SHATTERED":
            screen.fill((0, 0, 0))
            for f in fragments:
                screen.blit(f.image, (int(f.x), int(f.y)))

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()