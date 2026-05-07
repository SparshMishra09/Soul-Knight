import pygame
import time
from .constants import *
from .visuals import AnimationPlayer, create_knight_sprite, create_slash_sprite

class SlashEffect:
    def __init__(self, x, y, direction):
        self.rect = pygame.Rect(x, y, 100, 100)
        self.direction = direction
        self.timer = 0.15
        self.sprite = create_slash_sprite(direction)
    def update(self, dt):
        self.timer -= dt
        return self.timer > 0
    def draw(self, surface, camera):
        surface.blit(self.sprite, camera.apply(self.rect).topleft)

class Player:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 32, 48)
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.on_ground = False
        self.is_jumping = False
        self.facing_right = True
        self.coyote_timer = 0
        self.jump_buffer_timer = 0
        self.masks = MAX_MASKS
        self.soul = 0
        self.invulnerable_timer = 0
        self.is_attacking = False
        self.attack_timer = 0
        self.attack_cooldown = 0
        self.attack_rect = pygame.Rect(0, 0, 0, 0)
        self.attack_dir = "right"
        self.is_focusing = False
        self.focus_timer = 0
        
        self.can_dash = False
        self.can_wall_jump = False
        self.dash_cooldown_timer = 0
        self.dash_timer = 0
        self.has_double_jumped = False
        self.on_wall = 0
        
        self.equipped_charms = []
        self.soul_broken = False
        
        # GLOBAL PERSISTENCE STATE
        self.geo_count = 0
        self.dead_enemies = set() # Unique IDs of dead enemies (room_id)
        
        self.anim_player = AnimationPlayer()
        self.setup_animations()
        self.state = "IDLE"
        self.slashes = []
        self.is_sitting = False

    def setup_animations(self):
        idle_frames = [create_knight_sprite("IDLE", i, True) for i in range(10)]
        run_frames = [create_knight_sprite("RUN", i, True) for i in range(10)]
        jump_frames = [create_knight_sprite("JUMP", 0, True)]
        sit_frames = [create_knight_sprite("SIT", 0, True)]
        self.anim_player.add_animation("IDLE", idle_frames)
        self.anim_player.add_animation("RUN", run_frames)
        self.anim_player.add_animation("JUMP", jump_frames)
        self.anim_player.add_animation("SIT", sit_frames)

    def get_input(self, keys):
        if self.is_sitting:
            if any(keys[k] for k in [pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d, pygame.K_SPACE]):
                self.is_sitting = False
            return
        if self.dash_timer > 0: return
        
        focus_time = FOCUS_TIME_REQUIRED
        if "Quick Focus" in self.equipped_charms: focus_time *= 0.6
        if keys[pygame.K_u] and self.on_ground and self.soul >= SOUL_FOR_HEAL and self.masks < MAX_MASKS:
            self.is_focusing = True; self.focus_timer += 1; self.vel_x = 0
            if self.focus_timer >= focus_time:
                self.masks += 1; self.soul -= SOUL_FOR_HEAL; self.focus_timer = 0
            return
        else:
            self.is_focusing = False; self.focus_timer = 0

        target_vel_x = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]: target_vel_x = -MOVE_SPEED; self.facing_right = False
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: target_vel_x = MOVE_SPEED; self.facing_right = True
        self.vel_x += (target_vel_x - self.vel_x) * ACCELERATION
        if abs(self.vel_x) < 0.1: self.vel_x = 0

        jump_input = keys[pygame.K_SPACE] or keys[pygame.K_k]
        if jump_input:
            if not self.is_jumping:
                if self.coyote_timer > 0: self.execute_jump()
                elif self.on_wall != 0 and self.can_wall_jump: self.execute_wall_jump()
                else: self.jump_buffer_timer = JUMP_BUFFER
                self.is_jumping = True
        else:
            self.is_jumping = False
            if self.vel_y < 0: self.vel_y = 0 

        if keys[pygame.K_LSHIFT] and self.can_dash and self.dash_cooldown_timer == 0: self.execute_dash()
        if (keys[pygame.K_j] or keys[pygame.K_z]) and self.attack_cooldown == 0: self.start_attack(keys)

    def execute_jump(self): self.vel_y = JUMP_FORCE; self.coyote_timer = 0
    def execute_wall_jump(self): self.vel_y = JUMP_FORCE; self.vel_x = -self.on_wall * MOVE_SPEED * 1.5; self.on_wall = 0
    def execute_dash(self): self.dash_timer = DASH_DURATION; self.dash_cooldown_timer = DASH_COOLDOWN; self.vel_y = 0; self.vel_x = (DASH_SPEED if self.facing_right else -DASH_SPEED)

    def start_attack(self, keys):
        self.is_attacking = True; self.attack_timer = ATTACK_DURATION; self.attack_cooldown = ATTACK_COOLDOWN
        reach = 65 if "Longnail" in self.equipped_charms else 45
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.attack_dir = "up"; self.attack_rect = pygame.Rect(self.rect.centerx - reach//2, self.rect.top - reach, reach, reach)
        elif (keys[pygame.K_DOWN] or keys[pygame.K_s]) and not self.on_ground:
            self.attack_dir = "down"; self.attack_rect = pygame.Rect(self.rect.centerx - reach//2, self.rect.bottom, reach, reach)
        elif not self.facing_right:
            self.attack_dir = "left"; self.attack_rect = pygame.Rect(self.rect.left - reach, self.rect.centery - reach//2, reach, reach)
        else:
            self.attack_dir = "right"; self.attack_rect = pygame.Rect(self.rect.right, self.rect.centery - reach//2, reach, reach)
        self.slashes.append(SlashEffect(self.attack_rect.centerx - 50, self.attack_rect.centery - 50, self.attack_dir))

    def take_damage(self, camera, current_room):
        if self.invulnerable_timer == 0:
            self.masks -= 1; self.invulnerable_timer = I_FRAME_DURATION; self.is_focusing = False; self.focus_timer = 0; camera.shake(10, 15)
            if "Thorns of Agony" in self.equipped_charms:
                thorns_rect = self.rect.inflate(100, 100)
                for e in current_room.enemies:
                    if thorns_rect.colliderect(e.rect): e.take_damage(1, 0)
            return True
        return False

    def handle_collisions(self, tiles, axis):
        for tile in tiles:
            if self.rect.colliderect(tile):
                if axis == 'x':
                    if self.vel_x > 0: self.rect.right = tile.left; self.on_wall = 1 if not self.on_ground else 0
                    elif self.vel_x < 0: self.rect.left = tile.right; self.on_wall = -1 if not self.on_ground else 0
                    self.vel_x = 0
                else:
                    if self.vel_y > 0: self.rect.bottom = tile.top; self.on_ground = True; self.vel_y = 0
                    elif self.vel_y < 0: self.rect.top = tile.bottom; self.vel_y = 0

    def update(self, keys, current_room, camera, projectiles, dt):
        res = {"event": None, "transition": None}
        
        if self.invulnerable_timer > 0: self.invulnerable_timer -= 1
        if self.attack_cooldown > 0: self.attack_cooldown -= 1
        if self.dash_cooldown_timer > 0: self.dash_cooldown_timer -= 1
        if self.is_attacking:
            self.attack_timer -= 1
            if self.attack_timer <= 0: self.is_attacking = False
        
        self.get_input(keys)
        
        if self.dash_timer > 0:
            self.dash_timer -= 1; self.rect.x += int(self.vel_x); self.handle_collisions(current_room.tiles, 'x')
        else:
            if self.on_ground: self.coyote_timer = COYOTE_TIME; self.has_double_jumped = False
            else: self.coyote_timer = max(0, self.coyote_timer - 1)
            self.jump_buffer_timer = max(0, self.jump_buffer_timer - 1)
            if self.jump_buffer_timer > 0 and self.coyote_timer > 0: self.execute_jump(); self.jump_buffer_timer = 0
            
            grav = GRAVITY
            if self.on_wall != 0 and self.vel_y > 0: grav = 0.1
            self.vel_y += grav
            if self.vel_y > 0: self.vel_y += grav * 0.5
            if self.vel_y > MAX_FALL_SPEED: self.vel_y = MAX_FALL_SPEED
            
            self.rect.x += int(self.vel_x); self.handle_collisions(current_room.tiles, 'x')
            self.rect.y += int(self.vel_y); self.on_ground = False; self.on_wall = 0; self.handle_collisions(current_room.tiles, 'y')

        # Transitions Check
        for trans_rect, target_room, entrance_side in current_room.transitions:
            if self.rect.colliderect(trans_rect):
                res["transition"] = (target_room, entrance_side)
                break

        for s in self.slashes[:]:
            if not s.update(dt): self.slashes.remove(s)
            
        self.state = "SIT" if self.is_sitting else ("JUMP" if not self.on_ground else ("RUN" if abs(self.vel_x) > 1 else "IDLE"))
        self.anim_player.play(self.state); self.anim_player.update()

        # HIT DETECTION
        if self.is_attacking:
            for e in current_room.enemies:
                if self.attack_rect.colliderect(e.rect):
                    res["event"] = "HIT"
                    k_dir = 1 if self.attack_dir == "right" else -1
                    if e.take_damage(1, k_dir):
                        # ENEMY DIED
                        enemy_key = f"{current_room.name}_{e.spawn_id}"
                        if e.is_boss: res["killed_boss"] = enemy_key
                        else: self.dead_enemies.add(enemy_key)
                        res["geo_reward"] = (e.geo_reward, e.rect.center)
                        current_room.enemies.remove(e)
                    
                    self.soul = min(99 if not self.soul_broken else 50, self.soul + SOUL_PER_HIT)
                    if self.attack_dir == "down": self.vel_y = POGO_FORCE; self.coyote_timer = COYOTE_TIME; camera.shake(5, 5)
                    elif self.attack_dir == "left": self.vel_x = RECOIL_FORCE
                    elif self.attack_dir == "right": self.vel_x = -RECOIL_FORCE
                    break 

        for e in current_room.enemies:
            if self.rect.colliderect(e.rect):
                if self.take_damage(camera, current_room): res["event"] = "HURT"
        
        for p in projectiles:
            if self.rect.colliderect(p.rect):
                if self.take_damage(camera, current_room): p.alive = False; res["event"] = "HURT"

        return res

    def draw(self, surface, camera):
        for s in self.slashes: s.draw(surface, camera)
        if self.invulnerable_timer % 4 < 2:
            f = self.anim_player.get_current_frame()
            if not self.facing_right: f = pygame.transform.flip(f, True, False)
            surface.blit(f, camera.apply(self.rect).topleft)
        if self.is_focusing:
            pygame.draw.rect(surface, UI_SOUL_COLOR, (camera.apply(self.rect).x, camera.apply(self.rect).y - 10, (self.focus_timer/FOCUS_TIME_REQUIRED)*self.rect.width, 5))
