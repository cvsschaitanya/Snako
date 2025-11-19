import sys
import math
import random
import os
import pygame

WIDTH, HEIGHT = 1000, 700
FPS = 60

class Player:
    def __init__(self, pos):
        self.pos = pygame.math.Vector2(pos)
        self.speed = 300
        self.radius = 16
        self.color = (50, 200, 50)
        self.health = 5

    def update(self, dt, keys):
        vel = pygame.math.Vector2(0, 0)
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            vel.x -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            vel.x += 1
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            vel.y -= 1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            vel.y += 1
        if vel.length_squared() > 0:
            vel = vel.normalize() * self.speed
        self.pos += vel * dt
        self.pos.x = max(self.radius, min(WIDTH - self.radius, self.pos.x))
        self.pos.y = max(self.radius, min(HEIGHT - self.radius, self.pos.y))

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, (int(self.pos.x), int(self.pos.y)), self.radius)

class Enemy:
    def __init__(self, pos, speed=100):
        self.pos = pygame.math.Vector2(pos)
        self.speed = speed
        self.radius = 14
        self.color = (200, 60, 60)

    def update(self, dt, player_pos):
        dirv = player_pos - self.pos
        if dirv.length_squared() > 0:
            self.pos += dirv.normalize() * self.speed * dt

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, (int(self.pos.x), int(self.pos.y)), self.radius)

class Bullet:
    def __init__(self, pos, velocity):
        self.pos = pygame.math.Vector2(pos)
        self.vel = pygame.math.Vector2(velocity)
        self.radius = 4
        self.color = (240, 240, 60)
        self.lifespan = 3.0

    def update(self, dt):
        self.pos += self.vel * dt
        self.lifespan -= dt

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, (int(self.pos.x), int(self.pos.y)), self.radius)

def spawn_enemy():
    edge = random.choice(['top', 'bottom', 'left', 'right'])
    margin = 10
    if edge == 'top':
        x = random.uniform(0, WIDTH)
        y = -margin
    elif edge == 'bottom':
        x = random.uniform(0, WIDTH)
        y = HEIGHT + margin
    elif edge == 'left':
        x = -margin
        y = random.uniform(0, HEIGHT)
    else:
        x = WIDTH + margin
        y = random.uniform(0, HEIGHT)
    speed = random.uniform(60, 150)
    return Enemy((x, y), speed)

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption('Simple Aim Shooter')
    clock = pygame.time.Clock()

    player = Player((WIDTH // 2, HEIGHT // 2))
    enemies = []
    bullets = []
    spawn_timer = 0.0
    spawn_interval = 1.2
    score = 0

    shoot_cooldown = 0.15
    time_since_last_shot = shoot_cooldown

    # try to use the internal freetype binding directly to avoid circular imports
    use_freetype = False
    try:
        _ft = pygame._freetype
        _ft.init()
        pkgdir = os.path.dirname(pygame.__file__)
        font_path = os.path.join(pkgdir, 'freesansbold.ttf')
        font = _ft.Font(font_path, 28)
        use_freetype = True
    except Exception:
        # fallback to pygame.font (last resort)
        try:
            pygame.font.init()
            font = pygame.font.SysFont(None, 28)
        except Exception:
            font = None

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        time_since_last_shot += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        keys = pygame.key.get_pressed()
        player.update(dt, keys)

        # firing while mouse button held (left button)
        mouse_pressed = pygame.mouse.get_pressed()
        if mouse_pressed[0] and time_since_last_shot >= shoot_cooldown:
            mouse_pos = pygame.math.Vector2(pygame.mouse.get_pos())
            direction = mouse_pos - player.pos
            if direction.length_squared() == 0:
                direction = pygame.math.Vector2(1, 0)
            velocity = direction.normalize() * 700
            bullets.append(Bullet(player.pos, velocity))
            time_since_last_shot = 0.0

        spawn_timer += dt
        if spawn_timer >= spawn_interval:
            spawn_timer = 0.0
            enemies.append(spawn_enemy())
            if spawn_interval > 0.3:
                spawn_interval *= 0.995

        for enemy in enemies:
            enemy.update(dt, player.pos)

        for bullet in bullets:
            bullet.update(dt)

        bullets = [b for b in bullets if b.lifespan > 0 and 0 <= b.pos.x <= WIDTH and 0 <= b.pos.y <= HEIGHT]

        removed_enemies = []
        removed_bullets = []
        for ei, enemy in enumerate(enemies):
            if (enemy.pos - player.pos).length_squared() <= (enemy.radius + player.radius) ** 2:
                player.health -= 1
                removed_enemies.append(ei)
            for bi, bullet in enumerate(bullets):
                if (bullet.pos - enemy.pos).length_squared() <= (bullet.radius + enemy.radius) ** 2:
                    removed_enemies.append(ei)
                    removed_bullets.append(bi)
                    score += 1
        enemies = [e for i, e in enumerate(enemies) if i not in removed_enemies]
        bullets = [b for i, b in enumerate(bullets) if i not in removed_bullets]

        screen.fill((20, 24, 30))

        mx, my = pygame.mouse.get_pos()
        mouse_v = pygame.math.Vector2(mx, my)
        aim_dir = mouse_v - player.pos
        if aim_dir.length_squared() > 0:
            aim_dir = aim_dir.normalize()
            # compute ray intersection with screen rect so the scope line reaches the edge
            dx, dy = aim_dir.x, aim_dir.y
            tx = float('inf')
            ty = float('inf')
            if dx > 0:
                tx = (WIDTH - player.pos.x) / dx
            elif dx < 0:
                tx = (0 - player.pos.x) / dx
            if dy > 0:
                ty = (HEIGHT - player.pos.y) / dy
            elif dy < 0:
                ty = (0 - player.pos.y) / dy
            # choose smallest positive t to hit boundary
            t = min(t for t in (tx, ty) if t > 0)
            scope_end = player.pos + aim_dir * (t - 1.0)
            pygame.draw.line(screen, (200, 200, 200), (int(player.pos.x), int(player.pos.y)), (int(scope_end.x), int(scope_end.y)), 2)

        for bullet in bullets:
            bullet.draw(screen)
        for enemy in enemies:
            enemy.draw(screen)
        player.draw(screen)

        # render HUD using freetype (returns surface, rect) or pygame.font fallback
        if use_freetype:
            surf_h, _ = font.render(f'Health: {player.health}', (220, 220, 220))
            surf_s, _ = font.render(f'Score: {score}', (220, 220, 220))
            screen.blit(surf_h, (10, 10))
            screen.blit(surf_s, (10, 36))
        else:
            hud_health = font.render(f'Health: {player.health}', True, (220, 220, 220))
            hud_score = font.render(f'Score: {score}', True, (220, 220, 220))
            screen.blit(hud_health, (10, 10))
            screen.blit(hud_score, (10, 36))

        if player.health <= 0:
            if use_freetype:
                over_surf, _ = font.render('Game Over - press ESC to quit', (255, 120, 120))
                screen.blit(over_surf, (WIDTH // 2 - over_surf.get_width() // 2, HEIGHT // 2 - over_surf.get_height() // 2))
            else:
                over = font.render('Game Over - press ESC to quit', True, (255, 120, 120))
                screen.blit(over, (WIDTH // 2 - over.get_width() // 2, HEIGHT // 2 - over.get_height() // 2))

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == '__main__':
    main()
