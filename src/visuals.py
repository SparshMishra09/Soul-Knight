import pygame
import math
from .constants import *

class AnimationPlayer:
    def __init__(self):
        self.animations = {} # dict of list of surfaces
        self.current_anim = None
        self.frame_index = 0
        self.frame_timer = 0
        self.speed = 0.1

    def add_animation(self, name, frames):
        self.animations[name] = frames

    def play(self, name, speed=0.1):
        if self.current_anim != name:
            self.current_anim = name
            self.frame_index = 0
            self.frame_timer = 0
        self.speed = speed

    def update(self):
        if not self.current_anim: return
        self.frame_timer += self.speed
        if self.frame_timer >= 1:
            self.frame_timer = 0
            self.frame_index = (self.frame_index + 1) % len(self.animations[self.current_anim])

    def get_current_frame(self):
        if not self.current_anim: return None
        return self.animations[self.current_anim][self.frame_index]

def create_knight_sprite(state="IDLE", frame=0, facing_right=True):
    surf = pygame.Surface((32, 48), pygame.SRCALPHA)
    head_y = 4
    if state == "IDLE": head_y += math.sin(frame * 0.2) * 2
    elif state == "RUN": head_y += abs(math.sin(frame * 0.4)) * 3
    
    cloak_color = (60, 60, 70)
    cloak_points = [(4, 48), (28, 48), (24, 20), (8, 20)]
    pygame.draw.polygon(surf, cloak_color, cloak_points)
    
    head_color = (245, 245, 255)
    pygame.draw.ellipse(surf, head_color, (2, head_y, 28, 24))
    
    eye_color = (0, 0, 0)
    eye_w, eye_h = 7, 11
    if facing_right:
        pygame.draw.ellipse(surf, eye_color, (15, head_y + 9, eye_w, eye_h))
        pygame.draw.ellipse(surf, eye_color, (23, head_y + 9, eye_w, eye_h))
    else:
        pygame.draw.ellipse(surf, eye_color, (2, head_y + 9, eye_w, eye_h))
        pygame.draw.ellipse(surf, eye_color, (10, head_y + 9, eye_w, eye_h))
    return surf

def create_slash_sprite(direction="right"):
    surf = pygame.Surface((100, 100), pygame.SRCALPHA)
    color = (255, 255, 255, 200)
    if direction in ["right", "left"]:
        rect = pygame.Rect(10, 20, 80, 60)
        start_angle = -math.pi/2 if direction == "right" else math.pi/2
        end_angle = math.pi/2 if direction == "right" else 3*math.pi/2
        pygame.draw.arc(surf, color, rect, start_angle, end_angle, 15)
    elif direction == "up":
        rect = pygame.Rect(20, 10, 60, 80)
        pygame.draw.arc(surf, color, rect, 0, math.pi, 15)
    elif direction == "down":
        rect = pygame.Rect(20, 10, 60, 80)
        pygame.draw.arc(surf, color, rect, math.pi, 2*math.pi, 15)
    return surf

def create_crawler_sprite(frame=0):
    surf = pygame.Surface((40, 20), pygame.SRCALPHA)
    body_color = (150, 100, 50); shell_color = (100, 70, 30)
    pygame.draw.ellipse(surf, body_color, (0, 5, 40, 15))
    pygame.draw.ellipse(surf, shell_color, (5, 0, 30, 15))
    leg_offset = math.sin(frame * 0.5) * 4
    pygame.draw.line(surf, (0,0,0), (10, 15), (10 + leg_offset, 20), 2)
    pygame.draw.line(surf, (0,0,0), (30, 15), (30 + leg_offset, 20), 2)
    return surf

def create_hunter_sprite(frame=0, facing_right=True):
    surf = pygame.Surface((40, 40), pygame.SRCALPHA)
    body_color = (200, 50, 50); mask_color = (240, 240, 240)
    pygame.draw.ellipse(surf, body_color, (10, 10, 20, 30))
    pygame.draw.ellipse(surf, mask_color, (12, 5, 16, 16))
    eye_x = 22 if facing_right else 14
    pygame.draw.circle(surf, (255, 100, 0), (eye_x, 12), 2)
    return surf

def create_guardian_sprite(frame=0, state="IDLE"):
    surf = pygame.Surface((80, 100), pygame.SRCALPHA)
    armor_color = (80, 80, 100)
    pygame.draw.rect(surf, armor_color, (10, 30, 60, 70), border_radius=10)
    pygame.draw.ellipse(surf, armor_color, (5, 10, 70, 50))
    eye_color = (255, 50, 50) if state != "STAGGERED" else (100, 100, 100)
    pygame.draw.circle(surf, eye_color, (30, 40), 4)
    pygame.draw.circle(surf, eye_color, (50, 40), 4)
    return surf

def create_chest_sprite(state="closed"):
    surf = pygame.Surface((40, 30), pygame.SRCALPHA)
    if state == "closed":
        pygame.draw.rect(surf, (139, 69, 19), (0, 5, 40, 25))
        pygame.draw.rect(surf, (218, 165, 32), (0, 5, 40, 5))
    else:
        pygame.draw.rect(surf, (100, 50, 20), (0, 15, 40, 15))
        pygame.draw.line(surf, (139, 69, 19), (0, 15), (10, 0), 3)
        pygame.draw.line(surf, (139, 69, 19), (40, 15), (30, 0), 3)
    return surf

def create_bench_sprite():
    surf = pygame.Surface((80, 40), pygame.SRCALPHA)
    pygame.draw.rect(surf, (40, 40, 45), (0, 30, 80, 10))
    pygame.draw.rect(surf, (50, 50, 55), (5, 20, 70, 10))
    pygame.draw.rect(surf, (40, 40, 45), (5, 5, 5, 25))
    pygame.draw.rect(surf, (40, 40, 45), (70, 5, 5, 25))
    pygame.draw.rect(surf, (40, 40, 45), (5, 5, 70, 5))
    return surf
