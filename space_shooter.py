import math
import random
import pygame
from pygame import mixer

# Initialize pygame
pygame.init()

# Constants
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (0, 255, 0)
RED = (255, 0, 0)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Space Shooter")
        self.clock = pygame.time.Clock()
        self.running = True
        
        # Load assets
        self.load_assets()
        
        # Initialize game state
        self.reset_game()
        
    def load_image(self, filename, size, color):
        """Load an optional image, or draw a plain shape if it is missing"""
        try:
            return pygame.image.load(filename).convert_alpha()
        except (pygame.error, FileNotFoundError):
            surface = pygame.Surface(size, pygame.SRCALPHA)
            radius = 0 if size == (SCREEN_WIDTH, SCREEN_HEIGHT) else 8
            pygame.draw.rect(surface, color, surface.get_rect(), border_radius=radius)
            return surface
    
    def play_sound(self, filename):
        """Play an optional sound, and stay silent if it is missing"""
        if filename not in self.sounds:
            try:
                self.sounds[filename] = mixer.Sound(filename)
            except (pygame.error, FileNotFoundError):
                self.sounds[filename] = None
        if self.sounds[filename]:
            self.sounds[filename].play()
    
    def load_assets(self):
        """Load the images for stage 1"""
        self.sounds = {}
        self.player_img = self.load_image('player.png', (64, 64), GREEN)
        self.enemy_img = self.load_image('enemy.png', (64, 64), RED)
        self.boss_img = self.load_image('boss.png', (128, 128), (255, 0, 255))
        self.bullet_img = self.load_image('bullet.png', (8, 16), WHITE)
        self.meteor_img = self.load_image('meteor.png', (32, 32), (139, 69, 19))
        self.background = self.load_image('background.png', (SCREEN_WIDTH, SCREEN_HEIGHT), BLACK)
    
    def reset_game(self):
        """Reset game to initial state"""
        # Player
        self.player = Player(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 100)
        
        # Game objects
        self.bullets = []
        self.enemies = []
        self.bosses = []
        self.meteors = []
        
        # Game state
        self.score = 0
        self.stage = 1
        self.game_over = False
        self.game_started = False
        
        # Animation states
        self.stage_transition = False
        self.stage_animation_timer = 0
        self.stage_animation_phase = "entrance"  # entrance, flying, stage2
        self.meteors_unlocked = False
        self.boss_unlocked = False
        self.boss_entrance_animation = False
        self.boss_entrance_timer = 0
        
        # Fonts
        self.font_large = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 32)
        
        # Initialize enemies for stage 1
        self.spawn_enemies(10)
        
        # Ultimate system
        self.ultimate_ready = True
        self.ultimate_cooldown = 0
        
    def spawn_enemies(self, count):
        """Spawn enemies for current stage"""
        self.enemies.clear()
        for _ in range(count):
            x = random.randint(0, SCREEN_WIDTH - 64)
            y = random.randint(50, 150)
            self.enemies.append(Enemy(x, y, self.stage))
    
    def spawn_boss(self):
        """Spawn boss enemy"""
        if not self.bosses:
            x = random.randint(0, SCREEN_WIDTH - 128)
            y = 50
            self.bosses.append(Boss(x, y))
    
    def spawn_meteors(self, count):
        """Spawn meteors for stage 2"""
        if len(self.meteors) < count:
            for _ in range(count - len(self.meteors)):
                x = random.randint(0, SCREEN_WIDTH - 32)
                y = -50
                self.meteors.append(Meteor(x, y))
    
    def handle_events(self):
        """Handle all pygame events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            elif event.type == pygame.KEYDOWN:
                if not self.game_started:
                    if event.key == pygame.K_RETURN:
                        self.game_started = True
                        
                elif self.game_over:
                    if event.key == pygame.K_RETURN:
                        self.load_assets()
                        self.reset_game()
                        self.game_started = True
                        
                elif not self.game_over:
                    if event.key == pygame.K_SPACE:
                        if self.player.shoot(self.bullets):
                            self.play_sound('laser.wav')
                    elif event.key in [pygame.K_LSHIFT, pygame.K_RSHIFT]:
                        if self.ultimate_ready:
                            self.use_ultimate()
    
    def use_ultimate(self):
        """Activate ultimate ability"""
        if self.ultimate_ready:
            # Flash effect (simplified)
            self.screen.fill(WHITE)
            pygame.display.flip()
            pygame.time.delay(100)
            
            # Destroy all enemies and add score
            self.score += len(self.enemies)
            self.enemies.clear()
            self.spawn_enemies(10 if self.stage == 1 else 8)
            
            self.ultimate_ready = False
            self.ultimate_cooldown = pygame.time.get_ticks()
    
    def update(self):
        """Update game logic"""
        if not self.game_started or self.game_over:
            return
        
        # Handle stage transition animation
        if self.stage_transition:
            self.update_stage_transition()
            return
        
        # Handle boss entrance animation
        if self.boss_entrance_animation:
            self.update_boss_entrance()
            return
        
        # Update player
        keys = pygame.key.get_pressed()
        self.player.update(keys)
        
        # Update bullets
        for bullet in self.bullets[:]:
            bullet.update()
            if bullet.y < 0:
                self.bullets.remove(bullet)
        
        # Update enemies
        for enemy in self.enemies[:]:
            enemy.update()
            if enemy.y > SCREEN_HEIGHT - 100:  # Game over if enemy reaches player level
                self.game_over = True
        
        # Update bosses
        for boss in self.bosses[:]:
            boss.update()
            if boss.y > SCREEN_HEIGHT - 100:
                self.game_over = True
        
        # Update meteors (stage 2, only if unlocked)
        if self.stage >= 2 and self.meteors_unlocked:
            self.spawn_meteors(3)
            for meteor in self.meteors[:]:
                meteor.update()
                if meteor.y > SCREEN_HEIGHT:
                    meteor.reset()
        
        # Check collisions
        self.check_collisions()
        
        # Check stage progression and feature unlocks
        self.check_stage_progression()
        self.check_feature_unlocks()
        
        # Update ultimate cooldown
        if not self.ultimate_ready:
            if pygame.time.get_ticks() - self.ultimate_cooldown > 10000:  # 10 seconds
                self.ultimate_ready = True
    
    def check_collisions(self):
        """Check all collision scenarios"""
        # Bullet vs Enemy collisions
        for bullet in self.bullets[:]:
            for enemy in self.enemies[:]:
                if self.is_collision(bullet.x, bullet.y, enemy.x, enemy.y, 40):
                    self.bullets.remove(bullet)
                    self.enemies.remove(enemy)
                    self.score += 1
                    self.play_sound('explosion.wav')
                    # Respawn enemy
                    x = random.randint(0, SCREEN_WIDTH - 64)
                    y = random.randint(50, 150)
                    self.enemies.append(Enemy(x, y, self.stage))
                    break
        
        # Bullet vs Boss collisions
        for bullet in self.bullets[:]:
            for boss in self.bosses[:]:
                if self.is_collision(bullet.x, bullet.y, boss.x, boss.y, 70):
                    self.bullets.remove(bullet)
                    boss.health -= 1
                    self.play_sound('explosion.wav')
                    if boss.health <= 0:
                        self.bosses.remove(boss)
                        self.score += 5
                    break
        
        # Meteor vs Player collisions (stage 2, only if meteors unlocked)
        if self.stage >= 2 and self.meteors_unlocked:
            for meteor in self.meteors:
                if self.is_collision(meteor.x, meteor.y, self.player.x, self.player.y, 40):
                    self.game_over = True
    
    def is_collision(self, x1, y1, x2, y2, threshold):
        """Check collision between two objects"""
        distance = math.sqrt((x1 - x2)**2 + (y1 - y2)**2)
        return distance < threshold
    
    def check_stage_progression(self):
        """Check if player should advance to next stage"""
        if self.stage == 1 and self.score >= 15:
            self.stage = 2
            self.start_stage_transition()
    
    def check_feature_unlocks(self):
        """Check if new features should be unlocked in stage 2"""
        if self.stage == 2:
            # Unlock meteors at 20 points
            if self.score >= 20 and not self.meteors_unlocked:
                self.meteors_unlocked = True
                self.show_feature_message("METEORS INCOMING!")
            
            # Unlock boss at 40 points
            if self.score >= 40 and not self.boss_unlocked:
                self.boss_unlocked = True
                self.start_boss_entrance()
    
    def start_stage_transition(self):
        """Start the stage 2 transition animation"""
        self.stage_transition = True
        self.stage_animation_timer = 0
        self.stage_animation_phase = "entrance"
        # Play stage complete sound if available
        self.play_sound('stage_complete.wav')
    
    def update_stage_transition(self):
        """Update stage transition animation"""
        self.stage_animation_timer += 1
        
        if self.stage_animation_phase == "entrance":
            # Show "STAGE 2" text and move player up
            if self.stage_animation_timer < 120:  # 2 seconds at 60 FPS
                # Move player up gradually
                self.player.y -= 2
            else:
                self.stage_animation_phase = "flying"
                self.stage_animation_timer = 0
                
        elif self.stage_animation_phase == "flying":
            # Player flies across screen
            if self.stage_animation_timer < 180:  # 3 seconds
                self.player.x += 4
                if self.player.x > SCREEN_WIDTH:
                    self.player.x = -64  # Wrap around
            else:
                self.stage_animation_phase = "stage2"
                self.stage_animation_timer = 0
                # Reset player position and prepare stage 2
                self.player.x = SCREEN_WIDTH // 2
                self.player.y = SCREEN_HEIGHT - 100
                self.prepare_stage2()
                
        elif self.stage_animation_phase == "stage2":
            # Final transition to stage 2
            if self.stage_animation_timer > 60:  # 1 second
                self.stage_transition = False
    
    def prepare_stage2(self):
        """Prepare assets and enemies for stage 2"""
        self.enemy_img = self.load_image('enemy2.png', (64, 64), (255, 140, 0))
        self.background = self.load_image('background2.png', (SCREEN_WIDTH, SCREEN_HEIGHT), (20, 20, 60))
        
        # Respawn enemies for stage 2
        self.spawn_enemies(8)
        
        # Clear existing bullets
        self.bullets.clear()
        
        # Reset score for stage 2 (or keep accumulating - your choice)
        # self.score = 0  # Uncomment to reset score
    
    def start_boss_entrance(self):
        """Start boss entrance animation"""
        self.boss_entrance_animation = True
        self.boss_entrance_timer = 0
        # Play boss arrival sound
        self.play_sound('boss_arrival.wav')
        
        # Create boss off-screen
        boss_x = SCREEN_WIDTH // 2 - 64
        boss_y = -128
        self.bosses.append(Boss(boss_x, boss_y))
    
    def update_boss_entrance(self):
        """Update boss entrance animation"""
        self.boss_entrance_timer += 1
        
        if self.bosses:
            boss = self.bosses[0]
            
            # Boss slides down from top
            if self.boss_entrance_timer < 120:  # 2 seconds
                boss.y += 2
                # Stop meteors during boss entrance
                self.meteors.clear()
            else:
                # Boss starts normal movement pattern
                boss.y = 50  # Set to normal position
                self.boss_entrance_animation = False
    
    def show_feature_message(self, message):
        """Show a temporary message for feature unlock"""
        # This could be expanded to show actual on-screen messages
        print(f"Feature Unlocked: {message}")  # For now, just print
    
    
    def draw(self):
        """Draw all game elements"""
        # Draw background
        self.screen.blit(self.background, (0, 0))
        
        if not self.game_started:
            self.draw_start_screen()
        elif self.game_over:
            self.draw_game_over()
        elif self.stage_transition:
            self.draw_stage_transition()
        elif self.boss_entrance_animation:
            self.draw_boss_entrance()
        else:
            self.draw_game()
        
        pygame.display.flip()
    
    def draw_start_screen(self):
        """Draw start screen"""
        title = self.font_large.render("SPACE SHOOTER", True, WHITE)
        start_text = self.font_medium.render("Press ENTER to Start", True, WHITE)
        
        title_rect = title.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50))
        start_rect = start_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 50))
        
        self.screen.blit(title, title_rect)
        self.screen.blit(start_text, start_rect)
    
    def draw_game_over(self):
        """Draw game over screen"""
        game_over_text = self.font_large.render("GAME OVER", True, WHITE)
        score_text = self.font_medium.render(f"Final Score: {self.score}", True, WHITE)
        
        go_rect = game_over_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50))
        score_rect = score_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 50))
        
        self.screen.blit(game_over_text, go_rect)
        self.screen.blit(score_text, score_rect)
        
        again_text = self.font_small.render("Press ENTER to play again", True, WHITE)
        self.screen.blit(again_text, again_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 110)))
    
    def draw_stage_transition(self):
        """Draw stage transition animation"""
        if self.stage_animation_phase == "entrance":
            # Draw "STAGE 2" text
            stage_text = self.font_large.render("STAGE 2", True, WHITE)
            subtitle = self.font_medium.render("Get Ready!", True, WHITE)
            
            stage_rect = stage_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50))
            subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 50))
            
            self.screen.blit(stage_text, stage_rect)
            self.screen.blit(subtitle, subtitle_rect)
            
            # Draw player moving up
            self.screen.blit(self.player_img, (self.player.x, self.player.y))
            
        elif self.stage_animation_phase == "flying":
            # Draw player flying across screen with motion effect
            self.screen.blit(self.player_img, (self.player.x, self.player.y))
            
            # Add motion trails (optional effect)
            for i in range(3):
                trail_alpha = 100 - (i * 30)
                trail_x = self.player.x - (i * 20)
                if trail_x > -64:
                    trail_surface = self.player_img.copy()
                    trail_surface.set_alpha(trail_alpha)
                    self.screen.blit(trail_surface, (trail_x, self.player.y))
            
            # Show "Flying to Stage 2..." text
            flying_text = self.font_medium.render("Entering Stage 2...", True, WHITE)
            flying_rect = flying_text.get_rect(center=(SCREEN_WIDTH//2, 100))
            self.screen.blit(flying_text, flying_rect)
            
        elif self.stage_animation_phase == "stage2":
            # Final transition - show player back in position
            self.screen.blit(self.player_img, (self.player.x, self.player.y))
            
            ready_text = self.font_medium.render("Stage 2 Ready!", True, WHITE)
            ready_rect = ready_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2))
            self.screen.blit(ready_text, ready_rect)
    
    def draw_boss_entrance(self):
        """Draw boss entrance animation"""
        # Draw regular game elements
        self.draw_game_elements()
        
        # Draw boss with dramatic effect
        if self.bosses:
            boss = self.bosses[0]
            self.screen.blit(self.boss_img, (boss.x, boss.y))
            
            # Draw "BOSS APPROACHING" text
            if self.boss_entrance_timer < 90:
                boss_text = self.font_large.render("BOSS APPROACHING", True, RED)
                boss_rect = boss_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2))
                self.screen.blit(boss_text, boss_rect)
        
        # Draw UI
        self.draw_ui()
    
    def draw_game(self):
        """Draw main game elements"""
        self.draw_game_elements()
        self.draw_ui()
    
    def draw_game_elements(self):
        """Draw game elements (separated for reuse in animations)"""
        # Draw player
        self.screen.blit(self.player_img, (self.player.x, self.player.y))
        
        # Draw bullets
        for bullet in self.bullets:
            self.screen.blit(self.bullet_img, (bullet.x, bullet.y))
        
        # Draw enemies
        for enemy in self.enemies:
            self.screen.blit(self.enemy_img, (enemy.x, enemy.y))
        
        # Draw bosses
        for boss in self.bosses:
            self.screen.blit(self.boss_img, (boss.x, boss.y))
            # Draw health bar
            bar_width = 128
            bar_height = 6
            health_ratio = boss.health / boss.max_health
            pygame.draw.rect(self.screen, RED, (boss.x, boss.y - 15, bar_width, bar_height))
            pygame.draw.rect(self.screen, GREEN, (boss.x, boss.y - 15, bar_width * health_ratio, bar_height))
        
        # Draw meteors (only if unlocked)
        if self.meteors_unlocked:
            for meteor in self.meteors:
                self.screen.blit(self.meteor_img, (meteor.x, meteor.y))
    
    def draw_ui(self):
        """Draw user interface elements"""
        # Score
        score_text = self.font_small.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_text, (10, 10))
        
        # Stage
        stage_text = self.font_small.render(f"Stage: {self.stage}", True, WHITE)
        self.screen.blit(stage_text, (10, 50))
        
        # Ultimate status
        status_color = GREEN if self.ultimate_ready else RED
        status_text = "Ultimate: READY" if self.ultimate_ready else "Ultimate: RELOADING"
        ultimate_status = self.font_small.render(status_text, True, status_color)
        self.screen.blit(ultimate_status, ultimate_status.get_rect(topright=(SCREEN_WIDTH - 10, 10)))
        
        # Stage 2 feature unlock indicators
        if self.stage == 2:
            # Meteors unlock indicator
            meteor_color = GREEN if self.meteors_unlocked else RED
            meteor_text = f"Meteors: {'ACTIVE' if self.meteors_unlocked else f'{20 - self.score} pts'}"
            if self.score < 20:
                meteor_surface = self.font_small.render(meteor_text, True, meteor_color)
                self.screen.blit(meteor_surface, (10, 90))
            
            # Boss unlock indicator
            boss_color = GREEN if self.boss_unlocked else RED
            boss_text = f"Boss: {'ACTIVE' if self.boss_unlocked else f'{40 - self.score} pts'}"
            if self.score < 40:
                boss_surface = self.font_small.render(boss_text, True, boss_color)
                self.screen.blit(boss_surface, (10, 130))
            elif self.boss_unlocked and not self.boss_entrance_animation:
                boss_active = self.font_small.render("Boss: ACTIVE", True, GREEN)
                self.screen.blit(boss_active, (10, 130))
    
    def run(self):
        """Main game loop"""
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()

class Player:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 5
        self.shoot_cooldown = 0
    
    def update(self, keys):
        """Update player based on input"""
        if keys[pygame.K_LEFT] and self.x > 0:
            self.x -= self.speed
        if keys[pygame.K_RIGHT] and self.x < SCREEN_WIDTH - 64:
            self.x += self.speed
        
        # Update shoot cooldown
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1
    
    def shoot(self, bullets):
        """Fire a bullet and return True, or return False while reloading"""
        if self.shoot_cooldown > 0:
            return False
        bullets.append(Bullet(self.x + 28, self.y))
        self.shoot_cooldown = 10
        return True

class Bullet:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 10
    
    def update(self):
        self.y -= self.speed

class Enemy:
    def __init__(self, x, y, stage):
        self.x = x
        self.y = y
        self.speed = 2 + stage  # Enemies get faster in later stages
        self.direction = 1
        self.drop_speed = 20
    
    def update(self):
        self.x += self.speed * self.direction
        
        # Bounce off edges and move down
        if self.x <= 0 or self.x >= SCREEN_WIDTH - 64:
            self.direction = 1 if self.x <= 0 else -1
            self.x = max(0, min(self.x, SCREEN_WIDTH - 64))
            self.y += self.drop_speed

class Boss:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 3
        self.direction = 1
        self.drop_speed = 20
        self.max_health = 10
        self.health = self.max_health
    
    def update(self):
        self.x += self.speed * self.direction
        
        # Bounce off edges and move down
        if self.x <= 0 or self.x >= SCREEN_WIDTH - 128:
            self.direction = 1 if self.x <= 0 else -1
            self.x = max(0, min(self.x, SCREEN_WIDTH - 128))
            self.y += self.drop_speed

class Meteor:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 4
    
    def update(self):
        self.y += self.speed
    
    def reset(self):
        self.x = random.randint(0, SCREEN_WIDTH - 32)
        self.y = -50

# Run the game
if __name__ == "__main__":
    game = Game()
    game.run()
