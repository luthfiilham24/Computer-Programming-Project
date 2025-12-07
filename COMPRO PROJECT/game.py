import pygame
from pygame.locals import *
import random
import math

# Konstanta
WIDTH, HEIGHT = 1000, 700
GRID_SIZE = 20
FPS = 12

# Warna
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
BLUE = (0, 100, 255)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)
PURPLE = (150, 0, 255)
ORANGE = (255, 165, 0)
CYAN = (0, 255, 255)
PINK = (255, 105, 180)
GOLD = (255, 215, 0)

# Inisialisasi
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("🐍 SNAKE BATTLE - Multiplayer Arena 🐍")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 32)
big_font = pygame.font.Font(None, 72)
medium_font = pygame.font.Font(None, 48)

# Player Snake Class
class PlayerSnake:
    def __init__(self, start_pos, color, name, controls):
        self.snake = [start_pos.copy(), 
                      [start_pos[0] - GRID_SIZE, start_pos[1]], 
                      [start_pos[0] - GRID_SIZE*2, start_pos[1]]]
        self.direction = [GRID_SIZE, 0]  # Start moving right
        self.color = color
        self.name = name
        self.controls = controls  # {'up': K_w, 'down': K_s, 'left': K_a, 'right': K_d}
        self.alive = True
        self.score = 0
        self.kills = 0
        self.power_up = None
        self.power_up_timer = 0
        self.invincible_timer = 0
        self.dash_cooldown = 0
        self.dash_charges = 3
        
    def change_direction(self, new_direction):
        # Prevent 180 degree turns
        if [new_direction[0] * -1, new_direction[1] * -1] != self.direction:
            self.direction = new_direction
    
    def move(self):
        if not self.alive:
            return
            
        head = self.snake[-1].copy()
        head[0] += self.direction[0]
        head[1] += self.direction[1]
        self.snake.append(head)
        self.snake.pop(0)
    
    def grow(self):
        tail = self.snake[0].copy()
        self.snake.insert(0, tail)
    
    def dash(self):
        if self.dash_charges > 0 and self.dash_cooldown == 0:
            self.invincible_timer = 10
            head = self.snake[-1].copy()
            # Dash 2 steps forward
            head[0] += self.direction[0] * 2
            head[1] += self.direction[1] * 2
            self.snake.append(head)
            self.snake.pop(0)
            self.dash_charges -= 1
            self.dash_cooldown = 30
            return True
        return False
    
    def check_collision_with_walls(self):
        head = self.snake[-1]
        return (head[0] < 0 or head[0] >= WIDTH or 
                head[1] < 0 or head[1] >= HEIGHT)
    
    def check_self_collision(self):
        head = self.snake[-1]
        return head in self.snake[:-1]
    
    def check_collision_with_snake(self, other_snake):
        if not other_snake.alive:
            return False
        head = self.snake[-1]
        # Check collision with other snake's body
        return head in other_snake.snake[:-1]
    
    def check_head_collision(self, other_snake):
        if not other_snake.alive:
            return False
        return self.snake[-1] == other_snake.snake[-1]
    
    def cut_other_snake(self, other_snake):
        """Cut another snake if crossing its body"""
        if not self.alive or not other_snake.alive:
            return False
        
        head = self.snake[-1]
        if head in other_snake.snake[:-1]:
            # Find where the cut happened
            cut_index = other_snake.snake.index(head)
            # Remove the part after the cut
            other_snake.snake = other_snake.snake[:cut_index+1]
            self.kills += 1
            self.score += 50
            if len(other_snake.snake) < 3:
                other_snake.alive = False
                return True
        return False

# Food Class
class Food:
    def __init__(self):
        self.position = [0, 0]
        self.type = 'normal'  # normal, golden, power_up
        self.respawn()
    
    def respawn(self):
        self.position = [random.randint(0, (WIDTH // GRID_SIZE) - 1) * GRID_SIZE,
                        random.randint(0, (HEIGHT // GRID_SIZE) - 1) * GRID_SIZE]
        # 20% chance for golden apple
        self.type = 'golden' if random.random() < 0.2 else 'normal'
    
    def draw(self, screen):
        if self.type == 'golden':
            pygame.draw.circle(screen, GOLD, 
                             (self.position[0] + GRID_SIZE//2, self.position[1] + GRID_SIZE//2), 
                             GRID_SIZE//2)
            pygame.draw.circle(screen, YELLOW, 
                             (self.position[0] + GRID_SIZE//2, self.position[1] + GRID_SIZE//2), 
                             GRID_SIZE//3)
        else:
            pygame.draw.circle(screen, RED, 
                             (self.position[0] + GRID_SIZE//2, self.position[1] + GRID_SIZE//2), 
                             GRID_SIZE//2)

# Power-up Class
class PowerUp:
    def __init__(self):
        self.position = [0, 0]
        self.type = random.choice(['speed', 'shield', 'triple_dash'])
        self.lifetime = 200
        self.respawn()
    
    def respawn(self):
        self.position = [random.randint(0, (WIDTH // GRID_SIZE) - 1) * GRID_SIZE,
                        random.randint(0, (HEIGHT // GRID_SIZE) - 1) * GRID_SIZE]
        self.type = random.choice(['speed', 'shield', 'triple_dash'])
        self.lifetime = 200
    
    def update(self):
        self.lifetime -= 1
        return self.lifetime > 0
    
    def draw(self, screen):
        colors = {'speed': CYAN, 'shield': GOLD, 'triple_dash': PURPLE}
        symbols = {'speed': '⚡', 'shield': '🛡', 'triple_dash': '💨'}
        
        color = colors[self.type]
        pygame.draw.rect(screen, color, 
                        (self.position[0], self.position[1], GRID_SIZE, GRID_SIZE), 3)
        
        text = font.render(symbols.get(self.type, '?'), True, color)
        screen.blit(text, (self.position[0] + 2, self.position[1] - 5))

# Particle Effect
class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-3, 3)
        self.color = color
        self.life = 30
        self.size = random.randint(3, 6)
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        self.size = max(1, self.size - 0.2)
    
    def draw(self, screen):
        if self.life > 0:
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), int(self.size))

# Game State
class GameState:
    def __init__(self):
        self.mode = 'menu'  # menu, playing, game_over
        self.num_players = 2
        self.round_time = 120  # 2 minutes
        self.time_left = self.round_time
        self.winner = None

# Initialize game
game_state = GameState()
particles = []
foods = [Food() for _ in range(5)]
power_ups = []

# Player configurations
player_configs = [
    {'pos': [100, 100], 'color': GREEN, 'name': 'Player 1', 
     'controls': {'up': K_w, 'down': K_s, 'left': K_a, 'right': K_d, 'dash': K_LSHIFT}},
    {'pos': [WIDTH-100, 100], 'color': BLUE, 'name': 'Player 2',
     'controls': {'up': K_UP, 'down': K_DOWN, 'left': K_LEFT, 'right': K_RIGHT, 'dash': K_RSHIFT}},
    {'pos': [100, HEIGHT-100], 'color': YELLOW, 'name': 'Player 3',
     'controls': {'up': K_t, 'down': K_g, 'left': K_f, 'right': K_h, 'dash': K_r}},
    {'pos': [WIDTH-100, HEIGHT-100], 'color': PINK, 'name': 'Player 4',
     'controls': {'up': K_i, 'down': K_k, 'left': K_j, 'right': K_l, 'dash': K_u}}
]

players = []

def create_particles(x, y, color, count=15):
    for _ in range(count):
        particles.append(Particle(x + GRID_SIZE//2, y + GRID_SIZE//2, color))

def draw_menu():
    screen.fill(BLACK)
    
    # Title
    title = big_font.render("SNAKE BATTLE", True, GREEN)
    screen.blit(title, title.get_rect(center=(WIDTH//2, 100)))
    
    subtitle = font.render("Multiplayer Arena", True, WHITE)
    screen.blit(subtitle, subtitle.get_rect(center=(WIDTH//2, 160)))
    
    # Player selection
    y_start = 250
    for i in range(2, 5):
        color = GREEN if game_state.num_players == i else WHITE
        text = medium_font.render(f"{i} Players", True, color)
        rect = text.get_rect(center=(WIDTH//2, y_start + (i-2)*70))
        screen.blit(text, rect)
        
        if game_state.num_players == i:
            pygame.draw.rect(screen, GREEN, rect.inflate(20, 10), 3)
    
    # Instructions
    instructions = [
        "Controls:",
        "Player 1: WASD + SHIFT (dash)",
        "Player 2: Arrows + Right SHIFT",
        "Player 3: TFGH + R",
        "Player 4: IJKL + U",
        "",
        "Press 2/3/4 to select players",
        "Press SPACE to start"
    ]
    
    y = HEIGHT - 250
    for instruction in instructions:
        text = font.render(instruction, True, CYAN if "Press" in instruction else WHITE)
        screen.blit(text, (50, y))
        y += 30
    
    pygame.display.update()

def draw_game():
    screen.fill(BLACK)
    
    # Draw grid
    for x in range(0, WIDTH, GRID_SIZE*2):
        pygame.draw.line(screen, (20, 20, 20), (x, 0), (x, HEIGHT))
    for y in range(0, HEIGHT, GRID_SIZE*2):
        pygame.draw.line(screen, (20, 20, 20), (0, y), (WIDTH, y))
    
    # Draw foods
    for food in foods:
        food.draw(screen)
    
    # Draw power-ups
    for power_up in power_ups:
        power_up.draw(screen)
    
    # Draw players
    for player in players:
        if player.alive:
            # Draw body
            for i, segment in enumerate(player.snake[:-1]):
                alpha = 255 - (len(player.snake) - i) * 2
                color = tuple(max(0, min(255, c)) for c in player.color)
                pygame.draw.rect(screen, color, (segment[0], segment[1], GRID_SIZE-2, GRID_SIZE-2))
            
            # Draw head (bigger and special)
            head = player.snake[-1]
            head_color = GOLD if player.invincible_timer > 0 else player.color
            pygame.draw.rect(screen, head_color, (head[0], head[1], GRID_SIZE, GRID_SIZE))
            pygame.draw.rect(screen, WHITE, (head[0]+3, head[1]+3, GRID_SIZE-6, GRID_SIZE-6))
            
            # Draw eyes based on direction
            eye_offset = 4
            if player.direction == [GRID_SIZE, 0]:  # Right
                eye1_pos = (head[0] + GRID_SIZE - 6, head[1] + eye_offset)
                eye2_pos = (head[0] + GRID_SIZE - 6, head[1] + GRID_SIZE - eye_offset - 3)
            elif player.direction == [-GRID_SIZE, 0]:  # Left
                eye1_pos = (head[0] + 3, head[1] + eye_offset)
                eye2_pos = (head[0] + 3, head[1] + GRID_SIZE - eye_offset - 3)
            elif player.direction == [0, -GRID_SIZE]:  # Up
                eye1_pos = (head[0] + eye_offset, head[1] + 3)
                eye2_pos = (head[0] + GRID_SIZE - eye_offset - 3, head[1] + 3)
            else:  # Down
                eye1_pos = (head[0] + eye_offset, head[1] + GRID_SIZE - 6)
                eye2_pos = (head[0] + GRID_SIZE - eye_offset - 3, head[1] + GRID_SIZE - 6)
            
            pygame.draw.circle(screen, BLACK, eye1_pos, 2)
            pygame.draw.circle(screen, BLACK, eye2_pos, 2)
    
    # Draw particles
    for particle in particles:
        particle.draw(screen)
    
    # Draw HUD
    alive_players = [p for p in players if p.alive]
    for i, player in enumerate(players):
        x = 10 if i < 2 else WIDTH - 250
        y = 10 if i % 2 == 0 else 90
        
        status = "ALIVE" if player.alive else "DEAD"
        status_color = player.color if player.alive else RED
        
        name_text = font.render(f"{player.name}: {status}", True, status_color)
        score_text = font.render(f"Score: {player.score} | Kills: {player.kills}", True, WHITE)
        length_text = font.render(f"Length: {len(player.snake)}", True, WHITE)
        dash_text = font.render(f"Dash: {'⚡' * player.dash_charges}", True, CYAN)
        
        screen.blit(name_text, (x, y))
        screen.blit(score_text, (x, y + 25))
        screen.blit(length_text, (x, y + 50))
        screen.blit(dash_text, (x + 150, y + 50))
        
        if player.invincible_timer > 0:
            shield_text = font.render(f"🛡 {player.invincible_timer//10}s", True, GOLD)
            screen.blit(shield_text, (x, y + 75))
    
    # Draw timer
    minutes = game_state.time_left // 60
    seconds = game_state.time_left % 60
    timer_text = medium_font.render(f"{minutes:02d}:{seconds:02d}", True, WHITE)
    screen.blit(timer_text, timer_text.get_rect(center=(WIDTH//2, 30)))
    
    # Draw game status
    if len(alive_players) == 1:
        winner_text = big_font.render(f"{alive_players[0].name} WINS!", True, GOLD)
        screen.blit(winner_text, winner_text.get_rect(center=(WIDTH//2, HEIGHT//2)))
    
    pygame.display.update()

def draw_game_over():
    screen.fill(BLACK)
    
    # Sort players by score
    sorted_players = sorted(players, key=lambda p: p.score, reverse=True)
    
    title = big_font.render("GAME OVER!", True, RED)
    screen.blit(title, title.get_rect(center=(WIDTH//2, 80)))
    
    # Leaderboard
    leaderboard_title = medium_font.render("LEADERBOARD", True, GOLD)
    screen.blit(leaderboard_title, leaderboard_title.get_rect(center=(WIDTH//2, 170)))
    
    y = 240
    for i, player in enumerate(sorted_players):
        rank_colors = [GOLD, (192, 192, 192), (205, 127, 50), WHITE]
        color = rank_colors[i] if i < 3 else WHITE
        
        rank_text = f"#{i+1} {player.name}"
        stats_text = f"Score: {player.score} | Kills: {player.kills} | Length: {len(player.snake)}"
        
        rank_surface = font.render(rank_text, True, color)
        stats_surface = font.render(stats_text, True, WHITE)
        
        screen.blit(rank_surface, (WIDTH//2 - 200, y))
        screen.blit(stats_surface, (WIDTH//2 - 200, y + 30))
        
        y += 80
    
    # Instructions
    restart_text = medium_font.render("SPACE - Play Again", True, GREEN)
    menu_text = font.render("M - Main Menu | ESC - Quit", True, WHITE)
    
    screen.blit(restart_text, restart_text.get_rect(center=(WIDTH//2, HEIGHT - 100)))
    screen.blit(menu_text, menu_text.get_rect(center=(WIDTH//2, HEIGHT - 50)))
    
    pygame.display.update()

def start_game():
    global players, foods, power_ups, particles
    players = [PlayerSnake(config['pos'], config['color'], config['name'], config['controls']) 
               for config in player_configs[:game_state.num_players]]
    foods = [Food() for _ in range(5)]
    power_ups = []
    particles = []
    game_state.time_left = game_state.round_time
    game_state.mode = 'playing'

# Main game loop
GAME_ON = True
frame_count = 0

while GAME_ON:
    clock.tick(FPS)
    frame_count += 1
    
    for event in pygame.event.get():
        if event.type == QUIT:
            GAME_ON = False
        
        if event.type == KEYDOWN:
            if game_state.mode == 'menu':
                if event.key == K_2:
                    game_state.num_players = 2
                elif event.key == K_3:
                    game_state.num_players = 3
                elif event.key == K_4:
                    game_state.num_players = 4
                elif event.key == K_SPACE:
                    start_game()
                elif event.key == K_ESCAPE:
                    GAME_ON = False
            
            elif game_state.mode == 'playing':
                for player in players:
                    if player.alive:
                        controls = player.controls
                        if event.key == controls['up']:
                            player.change_direction([0, -GRID_SIZE])
                        elif event.key == controls['down']:
                            player.change_direction([0, GRID_SIZE])
                        elif event.key == controls['left']:
                            player.change_direction([-GRID_SIZE, 0])
                        elif event.key == controls['right']:
                            player.change_direction([GRID_SIZE, 0])
                        elif event.key == controls['dash']:
                            if player.dash():
                                create_particles(player.snake[-1][0], player.snake[-1][1], CYAN, 10)
            
            elif game_state.mode == 'game_over':
                if event.key == K_SPACE:
                    start_game()
                elif event.key == K_m:
                    game_state.mode = 'menu'
                elif event.key == K_ESCAPE:
                    GAME_ON = False
    
    if game_state.mode == 'menu':
        draw_menu()
    
    elif game_state.mode == 'playing':
        # Update timer
        if frame_count % FPS == 0:
            game_state.time_left -= 1
        
        # Move players
        for player in players:
            if player.alive:
                player.move()
                player.dash_cooldown = max(0, player.dash_cooldown - 1)
                player.invincible_timer = max(0, player.invincible_timer - 1)
                
                # Restore dash charges
                if player.dash_cooldown == 0 and player.dash_charges < 3:
                    if frame_count % 60 == 0:
                        player.dash_charges = min(3, player.dash_charges + 1)
        
        # Check collisions
        for player in players:
            if not player.alive:
                continue
            
            # Wall collision
            if player.check_collision_with_walls() and player.invincible_timer == 0:
                player.alive = False
                create_particles(player.snake[-1][0], player.snake[-1][1], player.color, 25)
                continue
            
            # Self collision
            if player.check_self_collision() and player.invincible_timer == 0:
                player.alive = False
                create_particles(player.snake[-1][0], player.snake[-1][1], player.color, 25)
                continue
            
            # Check collision with other snakes
            for other_player in players:
                if player != other_player and other_player.alive:
                    # Head-to-head collision
                    if player.check_head_collision(other_player):
                        if player.invincible_timer == 0 and other_player.invincible_timer == 0:
                            # Both die
                            player.alive = False
                            other_player.alive = False
                            create_particles(player.snake[-1][0], player.snake[-1][1], WHITE, 30)
                    # Cut other snake
                    elif player.invincible_timer == 0:
                        if player.check_collision_with_snake(other_player):
                            player.alive = False
                            create_particles(player.snake[-1][0], player.snake[-1][1], player.color, 25)
                    else:
                        # If invincible, cut through
                        player.cut_other_snake(other_player)
        
        # Food collision
        for food in foods:
            for player in players:
                if player.alive and player.snake[-1] == food.position:
                    player.grow()
                    points = 20 if food.type == 'golden' else 10
                    player.score += points
                    create_particles(food.position[0], food.position[1], GOLD if food.type == 'golden' else RED, 15)
                    food.respawn()
        
        # Spawn power-ups
        if frame_count % 180 == 0 and len(power_ups) < 2:
            power_ups.append(PowerUp())
        
        # Update power-ups
        for power_up in power_ups[:]:
            if not power_up.update():
                power_ups.remove(power_up)
            else:
                for player in players:
                    if player.alive and player.snake[-1] == power_up.position:
                        if power_up.type == 'speed':
                            player.score += 15
                        elif power_up.type == 'shield':
                            player.invincible_timer = 50
                        elif power_up.type == 'triple_dash':
                            player.dash_charges = 3
                        create_particles(power_up.position[0], power_up.position[1], PURPLE, 20)
                        power_ups.remove(power_up)
                        break
        
        # Update particles
        for particle in particles[:]:
            particle.update()
            if particle.life <= 0:
                particles.remove(particle)
        
        # Check win conditions
        alive_players = [p for p in players if p.alive]
        if len(alive_players) <= 1 or game_state.time_left <= 0:
            game_state.mode = 'game_over'
        
        draw_game()
    
    elif game_state.mode == 'game_over':
        draw_game_over()

pygame.quit()