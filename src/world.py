import pygame
import random
import os
from .constants import *

class Camera:
    def __init__(self, width, height):
        self.offset = pygame.Vector2(0, 0)
        self.shake_amount = 0
        self.shake_timer = 0
        self.lerp_speed = 0.1

    def shake(self, amount, duration):
        self.shake_amount = amount
        self.shake_timer = duration

    def apply(self, entity_rect):
        return entity_rect.move(-self.offset.x, -self.offset.y)

    def update(self, target_rect, room_width, room_height):
        target_x = target_rect.centerx - WINDOW_WIDTH // 2
        target_y = target_rect.centery - WINDOW_HEIGHT // 2
        self.offset.x += (target_x - self.offset.x) * self.lerp_speed
        self.offset.y += (target_y - self.offset.y) * self.lerp_speed
        self.offset.x = max(0, min(self.offset.x, room_width - WINDOW_WIDTH))
        self.offset.y = max(0, min(self.offset.y, room_height - WINDOW_HEIGHT))
        if self.shake_timer > 0:
            self.offset.x += random.uniform(-self.shake_amount, self.shake_amount)
            self.offset.y += random.uniform(-self.shake_amount, self.shake_amount)
            self.shake_timer -= 1

class Room:
    def __init__(self, room_file, entities_module):
        self.tiles = []
        self.enemies = []
        self.benches = []
        self.transitions = []
        self.width = 0
        self.height = 0
        self.load_room(room_file, entities_module)

    def load_room(self, filename, entities_module):
        path = os.path.join("src", "data", "rooms", f"{filename}.txt")
        if not os.path.exists(path): return
        with open(path, 'r') as f:
            lines = f.readlines()
        grid = []
        target_data_list = []
        for line in lines:
            line = line.strip()
            if not line: continue
            if line.startswith('#'):
                if line.startswith('# T:'):
                    parts = line[4:].split(',')
                    target_data_list.append((parts[0], parts[1]))
                continue
            grid.append(line)
        self.height = len(grid) * TILE_SIZE
        self.width = len(grid[0]) * TILE_SIZE
        for row_idx, row in enumerate(grid):
            for col_idx, cell in enumerate(row):
                x, y = col_idx * TILE_SIZE, row_idx * TILE_SIZE
                if cell == '1': self.tiles.append(pygame.Rect(x, y, TILE_SIZE, TILE_SIZE))
                elif cell == 'E': self.enemies.append(entities_module.Crawler(x, y))
                elif cell == 'F': self.enemies.append(entities_module.Hunter(x, y))
                elif cell == 'S': self.enemies.append(entities_module.Shooter(x, y))
                elif cell == 'B': self.enemies.append(entities_module.Guardian(x, y))
                elif cell == 'X': self.benches.append(entities_module.Bench(x, y))
                elif cell == '0':
                    for target_room, side in target_data_list:
                        if side == 'right' and col_idx == len(row) - 1:
                            # Make transition rect tall
                            self.transitions.append((pygame.Rect(x, y - TILE_SIZE*2, TILE_SIZE, TILE_SIZE * 5), target_room, 'left'))
                        elif side == 'left' and col_idx == 0:
                            self.transitions.append((pygame.Rect(x, y - TILE_SIZE*2, TILE_SIZE, TILE_SIZE * 5), target_room, 'right'))

class ParallaxLayer:
    def __init__(self, color, scroll_speed, y_offset, height):
        self.color = color
        self.scroll_speed = scroll_speed
        self.y_offset = y_offset
        self.height = height
        self.peaks = []
        for i in range(10): self.peaks.append((i * 400, random.randint(150, 300)))

    def draw(self, surface, camera_offset):
        loop_width = 4000
        offset_x = -(camera_offset.x * self.scroll_speed) % loop_width
        for i in range(-1, 2):
            base_x = i * loop_width + offset_x
            pygame.draw.rect(surface, self.color, (base_x, self.y_offset, loop_width, self.height))
            for px, py in self.peaks:
                pygame.draw.polygon(surface, self.color, [(base_x+px, self.y_offset), (base_x+px+200, self.y_offset-py), (base_x+px+400, self.y_offset)])
