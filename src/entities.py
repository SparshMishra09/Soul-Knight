import pygame
import random
import math
from .constants import *
from .visuals import (AnimationPlayer, create_crawler_sprite, create_hunter_sprite, 
                      create_guardian_sprite, create_chest_sprite, create_bench_sprite)

class Projectile:
    def __init__(self, x, y, vel_x, vel_y):
        self.rect = pygame.Rect(x, y, 12, 12)
        self.vel_x = vel_x
        self.vel_y = vel_y
        self.alive = True
    def update(self, tiles):
        self.rect.x += self.vel_x; self.rect.y += self.vel_y
        for tile in tiles:
            if self.rect.colliderect(tile): self.alive = False
        if not (-2000 <= self.rect.x <= 10000 and -2000 <= self.rect.y <= 5000): self.alive = False
    def draw(self, surface, camera):
        pygame.draw.circle(surface, PROJECTILE_COLOR, camera.apply(self.rect).center, 6)

class Geo:
    def __init__(self, x, y, value=1):
        self.rect = pygame.Rect(x, y, 8, 8)
        self.vel_x = random.uniform(-6, 6) # Wider burst
        self.vel_y = random.uniform(-14, -8) # High burst
        self.value = value
        self.is_collectible = False
        self.spawn_timer = 20 # Can collect faster
        self.magnetic = False
        self.alive = True
    def update(self, player_rect, tiles):
        if self.spawn_timer > 0: self.spawn_timer -= 1
        else: self.is_collectible = True
        
        if not self.magnetic:
            self.vel_y += 0.5; self.rect.x += int(self.vel_x); self.handle_collisions(tiles, 'x')
            self.rect.y += int(self.vel_y); self.handle_collisions(tiles, 'y')
        
        dist = pygame.Vector2(self.rect.center).distance_to(pygame.Vector2(player_rect.center))
        if self.is_collectible and dist < 250:
            self.magnetic = True
            target = pygame.Vector2(player_rect.center)
            pos = pygame.Vector2(self.rect.center)
            if dist > 5:
                # Stronger magnetism logic
                dir_vec = (target - pos).normalize() * 18
                self.rect.x += int(dir_vec.x); self.rect.y += int(dir_vec.y)
        
        if dist < 40 and self.is_collectible:
            self.alive = False; return True
        return False
    def handle_collisions(self, tiles, axis):
        for tile in tiles:
            if self.rect.colliderect(tile):
                if axis == 'x':
                    if self.vel_x > 0: self.rect.right = tile.left
                    else: self.rect.left = tile.right
                    self.vel_x *= -0.5
                else:
                    if self.vel_y > 0: self.rect.bottom = tile.top
                    else: self.rect.top = tile.bottom
                    self.vel_y *= -0.5; self.vel_x *= 0.8
    def draw(self, surface, camera):
        points = [(self.rect.centerx, self.rect.top), (self.rect.right, self.rect.centery), (self.rect.centerx, self.rect.bottom), (self.rect.left, self.rect.centery)]
        cam_points = [camera.apply(pygame.Rect(p[0], p[1], 0, 0)).topleft for p in points]
        pygame.draw.polygon(surface, (255, 215, 0), cam_points)

class Chest:
    def __init__(self, x, y):
        self.spawn_id = f"chest_{x}_{y}"
        self.rect = pygame.Rect(x, y, 40, 30)
        self.origin_pos = (x, y); self.health = 3; self.alive = True; self.vel_y = 0; self.on_ground = False
        self.sprite_closed = create_chest_sprite("closed"); self.sprite_open = create_chest_sprite("open")
    def update(self, tiles):
        if not self.on_ground:
            self.vel_y += GRAVITY; self.rect.y += int(self.vel_y)
            for tile in tiles:
                if self.rect.colliderect(tile): self.rect.bottom = tile.top; self.vel_y = 0; self.on_ground = True
    def take_damage(self):
        self.health -= 1
        if self.health <= 0: self.alive = False; return True
        return False
    def draw(self, surface, camera):
        sprite = self.sprite_closed if self.alive else self.sprite_open
        surface.blit(sprite, camera.apply(self.rect).topleft)

class Bench:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 80, 40)
        self.vel_y = 0; self.on_ground = False; self.save_cooldown = 0; self.sprite = create_bench_sprite()
    def update(self, tiles):
        if self.save_cooldown > 0: self.save_cooldown -= 1
        if not self.on_ground:
            self.vel_y += GRAVITY; self.rect.y += int(self.vel_y)
            for tile in tiles:
                if self.rect.colliderect(tile): self.rect.bottom = tile.top; self.vel_y = 0; self.on_ground = True
    def draw(self, surface, camera): surface.blit(self.sprite, camera.apply(self.rect).topleft)

class Enemy:
    def __init__(self, x, y, width=40, height=40, hp=3, is_boss=False):
        self.spawn_id = f"enemy_{x}_{y}" # CONSTANT ID based on spawn position
        self.origin_x, self.origin_y = x, y
        self.rect = pygame.Rect(x, y, width, height)
        self.health = hp; self.max_health = hp; self.flash_timer = 0; self.vel_x = self.vel_y = 0
        self.state = "IDLE"; self.facing_right = True; self.is_boss = is_boss; self.wait_timer = 0; self.alive = True; self.frame = 0
        self.geo_reward = 5
    def take_damage(self, amount, knockback_dir):
        self.health -= amount; self.flash_timer = 5; self.vel_x = knockback_dir * KNOCKBACK_FORCE
        if self.health <= 0: self.alive = False; return True
        return False
    def apply_basic_physics(self, tiles):
        self.vel_x *= 0.85; self.rect.x += int(self.vel_x); self.vel_y += GRAVITY; self.rect.y += int(self.vel_y)
        for tile in tiles:
            if self.rect.colliderect(tile):
                if self.vel_y > 0: self.rect.bottom = tile.top; self.vel_y = 0
                elif self.vel_y < 0: self.rect.top = tile.bottom; self.vel_y = 0
        if self.flash_timer > 0: self.flash_timer -= 1
        self.frame += 1
    def reset(self):
        self.rect.x, self.rect.y = self.origin_x, self.origin_y; self.health = self.max_health; self.alive = True; self.state = "IDLE"; self.vel_x = self.vel_y = 0
    def update(self, tiles, player_rect, projectiles): pass
    def draw(self, surface, camera): pass

class Crawler(Enemy):
    def __init__(self, x, y): 
        super().__init__(x, y, width=40, height=20, hp=3)
        self.geo_reward = 5
    def update(self, tiles, player_rect, projectiles):
        self.apply_basic_physics(tiles)
        if self.wait_timer > 0: self.wait_timer -= 1; return
        mv = 3 if self.facing_right else -3; self.rect.x += mv
        hit = False
        for t in tiles:
            if self.rect.colliderect(t): hit = True; break
        if hit: self.facing_right = not self.facing_right; self.rect.x -= mv * 2; self.wait_timer = 60
    def draw(self, surface, camera):
        sprite = create_crawler_sprite(self.frame)
        if not self.facing_right: sprite = pygame.transform.flip(sprite, True, False)
        if self.flash_timer > 0:
            mask = pygame.mask.from_surface(sprite); sprite = mask.to_surface(setcolor=(255, 255, 255), unsetcolor=(0, 0, 0, 0))
        surface.blit(sprite, camera.apply(self.rect).topleft)

class Hunter(Enemy):
    def __init__(self, x, y): 
        super().__init__(x, y, hp=5)
        self.geo_reward = 8
    def update(self, tiles, player_rect, projectiles):
        self.apply_basic_physics(tiles)
        dist = pygame.Vector2(self.rect.center).distance_to(pygame.Vector2(player_rect.center))
        self.state = "CHASE" if dist < 300 else "IDLE"
        if self.state == "CHASE":
            dx = 4 if player_rect.centerx > self.rect.centerx else -4; self.rect.x += dx; self.facing_right = dx > 0
    def draw(self, surface, camera):
        sprite = create_hunter_sprite(self.frame, self.facing_right)
        if self.flash_timer > 0:
            mask = pygame.mask.from_surface(sprite); sprite = mask.to_surface(setcolor=(255, 255, 255), unsetcolor=(0, 0, 0, 0))
        surface.blit(sprite, camera.apply(self.rect).topleft)

class Shooter(Enemy):
    def __init__(self, x, y): 
        super().__init__(x, y, hp=4); self.shoot_cooldown = 0; self.geo_reward = 8
    def update(self, tiles, player_rect, projectiles):
        self.apply_basic_physics(tiles); dist = pygame.Vector2(self.rect.center).distance_to(pygame.Vector2(player_rect.center))
        if dist < 400:
            self.facing_right = player_rect.centerx > self.rect.centerx
            if self.shoot_cooldown <= 0:
                target, pos = pygame.Vector2(player_rect.center), pygame.Vector2(self.rect.center)
                dv = (target - pos).normalize() * 6; projectiles.append(Projectile(self.rect.centerx, self.rect.centery, dv.x, dv.y))
                self.shoot_cooldown = 120
        if self.shoot_cooldown > 0: self.shoot_cooldown -= 1
    def draw(self, surface, camera):
        sprite = create_hunter_sprite(self.frame, self.facing_right)
        if self.flash_timer > 0:
            mask = pygame.mask.from_surface(sprite); sprite = mask.to_surface(setcolor=(255, 255, 255), unsetcolor=(0, 0, 0, 0))
        surface.blit(sprite, camera.apply(self.rect).topleft)

class Guardian(Enemy):
    def __init__(self, x, y): 
        super().__init__(x, y, 80, 100, hp=12, is_boss=True); self.attack_timer = 60; self.stagger_hits = 0; self.stagger_timer = 0; self.telegraph_timer = 0; self.geo_reward = 20
    def update(self, tiles, player_rect, projectiles):
        if self.state == "STAGGERED":
            self.stagger_timer -= 1
            if self.stagger_timer <= 0: self.state = "IDLE"; self.attack_timer = 30
            return
        self.apply_basic_physics(tiles)
        if self.telegraph_timer > 0:
            self.telegraph_timer -= 1
            if self.telegraph_timer == 0: self.vel_x = (20 if player_rect.centerx > self.rect.centerx else -20); self.attack_timer = 100
            return
        self.attack_timer -= 1
        if self.attack_timer <= 0: self.state = "TELEGRAPH"; self.telegraph_timer = 20; self.flash_timer = 20
    def draw(self, surface, camera):
        sprite = create_guardian_sprite(self.frame, self.state)
        if self.flash_timer > 0:
            mask = pygame.mask.from_surface(sprite); sprite = mask.to_surface(setcolor=(255, 255, 255), unsetcolor=(0, 0, 0, 0))
        surface.blit(sprite, camera.apply(self.rect).topleft)

class Shade(Enemy):
    def __init__(self, x, y): super().__init__(x, y, 32, 48, hp=4); self.speed = 5
    def update(self, tiles, player_rect, projectiles):
        self.apply_basic_physics(tiles); target, pos = pygame.Vector2(player_rect.center), pygame.Vector2(self.rect.center)
        dist = target.distance_to(pos)
        if dist < 400: self.rect.x += int((1 if target.x > pos.x else -1) * self.speed)
        if dist < 100 and random.random() < 0.02: self.vel_y = -12
        if self.flash_timer > 0: self.flash_timer -= 1
    def draw(self, surface, camera):
        pygame.draw.rect(surface, SHADE_COLOR, camera.apply(self.rect))
        pygame.draw.rect(surface, (255, 255, 255), (camera.apply(self.rect).x + 4, camera.apply(self.rect).y + 10, 8, 8))
        pygame.draw.rect(surface, (255, 255, 255), (camera.apply(self.rect).right - 12, camera.apply(self.rect).y + 10, 8, 8))
