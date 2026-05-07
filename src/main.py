import pygame
import sys
import json
import os
import random
import time
from .constants import *
from .world import Camera, Room, ParallaxLayer
from .entities import Projectile, Shade, Bench, Crawler, Hunter, Guardian, Geo, Chest, Shooter
from .player import Player

# --- PERSISTENCE HELPERS ---
def save_game(player, current_room_name, dead_bosses, broken_chests):
    data = {
        "room": current_room_name,
        "masks": player.masks,
        "soul": player.soul,
        "geo": player.geo_count,
        "abilities": {
            "can_dash": player.can_dash,
            "can_wall_jump": player.can_wall_jump
        },
        "charms": player.equipped_charms,
        "dead_bosses": list(dead_bosses),
        "broken_chests": list(broken_chests)
    }
    with open("save_data.json", "w") as f:
        json.dump(data, f)

def load_game(player):
    if os.path.exists("save_data.json"):
        with open("save_data.json", "r") as f:
            try:
                data = json.load(f)
                player.masks = data["masks"]
                player.soul = data["soul"]
                player.geo_count = data.get("geo", 0)
                player.can_dash = data["abilities"]["can_dash"]
                player.can_wall_jump = data["abilities"]["can_wall_jump"]
                player.equipped_charms = data["charms"]
                return data["room"], set(data.get("dead_bosses", [])), set(data.get("broken_chests", []))
            except: pass
    return "room1", set(), set()

# --- VFX HELPERS ---
class Particle:
    def __init__(self, x, y, color, vel_x, vel_y, life):
        self.x, self.y, self.color, self.vel_x, self.vel_y, self.life = x, y, color, vel_x, vel_y, life
    def update(self): self.x += self.vel_x; self.y += self.vel_y; self.life -= 1
    def draw(self, surface, camera):
        pygame.draw.rect(surface, self.color, camera.apply(pygame.Rect(self.x, self.y, 4, 4)))

def spawn_dust(particles, x, y):
    for _ in range(5): particles.append(Particle(x, y, (150, 150, 150), random.uniform(-2, 2), random.uniform(-1, 0), 20))

def spawn_soul(particles, x, y):
    for _ in range(3): particles.append(Particle(x, y, UI_SOUL_COLOR, random.uniform(-3, 3), random.uniform(-3, 3), 30))

def draw_ui(surface, player):
    # Masks
    for i in range(MAX_MASKS):
        color = UI_MASK_COLOR if i < player.masks else (40, 40, 50)
        pygame.draw.rect(surface, color, (20 + i * 35, 20, 25, 30))
    # Soul
    if player.soul_broken: pygame.draw.rect(surface, (100, 0, 0), (20, 60, 20, 100))
    else: pygame.draw.rect(surface, (30, 30, 40), (20, 60, 20, 100))
    pygame.draw.rect(surface, UI_SOUL_COLOR, (20, 60 + (100 - (player.soul/99)*100), 20, (player.soul/99)*100))
    # Geo
    font = pygame.font.SysFont("Arial", 28, bold=True)
    surface.blit(font.render(f"Geo: {player.geo_count}", True, (255, 215, 0)), (220, 20))

def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Hollow Knight Clone - Phase 6 Fixed")
    clock = pygame.time.Clock()
    
    import src.entities as entities_module # Ensure world.py can use this

    player = Player(400, 400)
    current_room_name, dead_bosses, broken_chests = load_game(player)
    
    # Initialize Room
    room = Room(current_room_name, entities_module)
    room.name = current_room_name # Ensure Room has its name for ID matching
    
    # FILTER INITIAL ROOM ENEMIES
    room.enemies = [e for e in room.enemies if f"{room.name}_{e.spawn_id}" not in dead_bosses and f"{room.name}_{e.spawn_id}" not in player.dead_enemies]
    
    # Chests (Manual for demo, will be in Room Data later)
    room_chests = [Chest(1200, 500), Chest(100, 500)]
    room_chests = [c for c in room_chests if f"{room.name}_{c.spawn_id}" not in broken_chests]

    camera = Camera(room.width, room.height)
    projectiles, particles, geos = [], [], []
    show_menu = False
    respawn_point, respawn_room = (400, 400), current_room_name
    parallax = [ParallaxLayer((15,15,25),0.1,400,400), ParallaxLayer((25,25,40),0.3,500,300), ParallaxLayer((35,35,55),0.6,600,200)]
    fade_surf = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT)); fade_surf.fill((0, 0, 0))

    while True:
        # 1. EVENT HANDLING
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_TAB: show_menu = not show_menu
                if event.key == pygame.K_F1: player.can_dash = not player.can_dash
                if event.key == pygame.K_F2: player.can_wall_jump = not player.can_wall_jump

        if show_menu:
            screen.fill((20, 20, 30)); font = pygame.font.SysFont("Arial", 24)
            screen.blit(font.render("EQUIPMENT MENU", True, (255,255,255)), (400, 100))
            screen.blit(font.render(f"Geo: {player.geo_count}", True, (255,215,0)), (400, 150))
            pygame.display.flip(); continue

        # 2. PHYSICS & STATE
        keys = pygame.key.get_pressed(); dt = 1/FPS
        
        # Death
        if player.masks <= 0:
            # Drop Shade (simplified for now)
            player.soul_broken = True; player.masks = MAX_MASKS; player.soul = 0
            for alpha in range(0, 255, 10): fade_surf.set_alpha(alpha); screen.blit(fade_surf, (0, 0)); pygame.display.flip(); clock.tick(FPS)
            current_room_name = respawn_room; room = Room(current_room_name, entities_module); room.name = current_room_name
            player.rect.topleft = respawn_point; player.vel_x = player.vel_y = 0

        # Bench Interaction (Reset)
        for bench in room.benches:
            bench.update(room.tiles)
            if player.rect.colliderect(bench.rect) and (keys[pygame.K_UP] or keys[pygame.K_w]):
                if not player.is_sitting:
                    player.is_sitting = True; player.masks = MAX_MASKS
                    respawn_point, respawn_room = (bench.rect.x, bench.rect.y - 40), room.name
                    # THE ONLY PLACE ENEMIES RESPAWN
                    player.dead_enemies = set()
                    room = Room(room.name, entities_module); room.name = current_room_name
                    room.enemies = [e for e in room.enemies if f"{room.name}_{e.spawn_id}" not in dead_bosses]
                    room_chests = [Chest(1200, 500), Chest(100, 500)]
                    room_chests = [c for c in room_chests if f"{room.name}_{c.spawn_id}" not in broken_chests]
                    save_game(player, room.name, dead_bosses, broken_chests)
                    for alpha in range(0, 150, 10): fade_surf.set_alpha(alpha); screen.blit(fade_surf, (0, 0)); pygame.display.flip(); clock.tick(FPS)
                    for alpha in range(150, 0, -10): fade_surf.set_alpha(alpha); screen.blit(fade_surf, (0, 0)); pygame.display.flip(); clock.tick(FPS)

        # 3. PLAYER UPDATE (Core)
        res = player.update(keys, room, camera, projectiles, dt)
        
        # Room Transition
        if res["transition"]:
            next_room_name, side = res["transition"]
            for alpha in range(0, 255, 20): fade_surf.set_alpha(alpha); screen.blit(fade_surf, (0, 0)); pygame.display.flip(); clock.tick(FPS)
            current_room_name = next_room_name; room = Room(current_room_name, entities_module); room.name = current_room_name
            projectiles = []
            # Apply Persistence Filters to NEW room
            room.enemies = [e for e in room.enemies if f"{room.name}_{e.spawn_id}" not in dead_bosses and f"{room.name}_{e.spawn_id}" not in player.dead_enemies]
            room_chests = [Chest(1200, 500), Chest(100, 500)]
            room_chests = [c for c in room_chests if f"{room.name}_{c.spawn_id}" not in broken_chests]
            
            player.vel_x = player.vel_y = 0
            if side == 'left': player.rect.left = TILE_SIZE * 2
            elif side == 'right': player.rect.right = room.width - TILE_SIZE * 2
            camera.offset.x = player.rect.centerx - WINDOW_WIDTH // 2; camera.offset.y = player.rect.centery - WINDOW_HEIGHT // 2
            for alpha in range(255, 0, -20):
                screen.fill(BG_COLOR); [l.draw(screen, camera.offset) for l in parallax]
                [pygame.draw.rect(screen, TILE_COLOR, camera.apply(t)) for t in room.tiles]; player.draw(screen, camera)
                fade_surf.set_alpha(alpha); screen.blit(fade_surf, (0, 0)); pygame.display.flip(); clock.tick(FPS)

        # 4. GAMEPLAY FEEDBACK (Hit/Reward)
        if res["event"] == "HIT":
            time.sleep(HITSTOP_DURATION); spawn_soul(particles, player.attack_rect.centerx, player.attack_rect.centery)
        elif res["event"] == "HURT":
            spawn_dust(particles, player.rect.centerx, player.rect.bottom)
            
        if "geo_reward" in res:
            amount, pos = res["geo_reward"]
            for _ in range(amount): geos.append(Geo(pos[0], pos[1]))
            
        if "killed_boss" in res:
            dead_bosses.add(res["killed_boss"])

        # Chest Hits (Player.update doesn't know about chests)
        if player.is_attacking:
            for c in room_chests[:]:
                if player.attack_rect.colliderect(c.rect) and c.alive:
                    time.sleep(HITSTOP_DURATION)
                    if c.take_damage():
                        broken_chests.add(f"{room.name}_{c.spawn_id}")
                        for _ in range(15): geos.append(Geo(c.rect.centerx, c.rect.centery))

        # 5. ENTITY UPDATES
        for e in room.enemies[:]:
            e.update(room.tiles, player.rect, projectiles)
            if e.flash_timer > 0: spawn_soul(particles, e.rect.centerx, e.rect.centery)
        
        for c in room_chests: c.update(room.tiles)
        for g in geos[:]:
            if g.update(player.rect, room.tiles): player.geo_count += g.value
            if not g.alive: geos.remove(g)
        for p in projectiles[:]:
            p.update(room.tiles)
            if not p.alive: projectiles.remove(p)
        for p in particles[:]:
            p.update()
            if p.life <= 0: particles.remove(p)
            
        camera.update(player.rect, room.width, room.height)

        # 6. RENDER
        screen.fill(BG_COLOR); [l.draw(screen, camera.offset) for l in parallax]
        [pygame.draw.rect(screen, TILE_COLOR, camera.apply(t)) for t in room.tiles]
        for b in room.benches: b.draw(screen, camera)
        for c in room_chests: c.draw(screen, camera)
        for p in projectiles: p.draw(screen, camera)
        for e in room.enemies: e.draw(screen, camera)
        for g in geos: g.draw(screen, camera)
        for p in particles: p.draw(screen, camera)
        player.draw(screen, camera); draw_ui(screen, player)
        pygame.display.flip(); clock.tick(FPS)

if __name__ == "__main__": main()
