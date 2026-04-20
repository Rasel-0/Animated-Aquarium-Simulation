

from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import random
import math
import sys

WIDTH = 800
HEIGHT = 600

fish_list = []
small_fish_list = []
bubbles = []
foods = []
speed = 1.0
small_fish_speed_multiplier = 0.8  # Small fish speed multiplier (80% of big fish speed)
food_spawn_timer = 0

# Global variables for mouse drag
selected_fish = None
selected_small_fish = None
mouse_dragging = False
last_mouse_x = 0
last_mouse_y = 0

# ---------------- SCORE SYSTEM (NO COMBO) ----------------
class ScoreSystem:
    def __init__(self):
        self.food_score = 0      # Score from eating food
        self.fish_score = 0      # Score from eating small fish
        self.total_score = 0     # Total score (food_score + fish_score)
        
    def add_food_score(self, points):
        self.food_score += points
        self.total_score = self.food_score + self.fish_score
        print(f"🍕 +{points} points from FOOD! Food Score: {self.food_score} | Total: {self.total_score}")
        
    def add_small_fish_score(self, points):
        self.fish_score += points
        self.total_score = self.food_score + self.fish_score
        print(f"🐟 +{points} points from SMALL FISH! Fish Score: {self.fish_score} | Total: {self.total_score}")
        
    def get_total(self):
        return self.total_score
    
    def get_food_score(self):
        return self.food_score
    
    def get_fish_score(self):
        return self.fish_score

# ---------------- SMALL FISH CLASS ----------------
class SmallFish:
    def __init__(self, x=None, y=None):
        if x is None:
            self.x = random.randint(50, WIDTH-50)
        else:
            self.x = x
            
        if y is None:
            self.y = random.randint(50, HEIGHT-50)
        else:
            self.y = y
            
        self.dir = random.choice([1, -1])  # 1 = right, -1 = left
        self.dx = random.uniform(0.8, 1.8)  # Base speed
        self.size = 0.5
        self.color = (random.uniform(0.5, 0.9), random.uniform(0.5, 0.9), random.uniform(0.5, 0.9))
        self.is_selected = False
        self.selection_glow = 0
        
    def move(self):
        # Only move if not being dragged
        if not self.is_selected:
            # Small fish speed = base_speed * global_speed * small_fish_multiplier
            self.x += self.dx * self.dir * speed * small_fish_speed_multiplier
            
            # Wrap around screen
            if self.x > WIDTH:
                self.x = 0
            elif self.x < 0:
                self.x = WIDTH
            
    def set_selected(self, selected):
        self.is_selected = selected
        if selected:
            self.selection_glow = 20
            
    def update_selection_glow(self):
        if self.selection_glow > 0:
            self.selection_glow -= 1
            
    def draw(self):
        glPushMatrix()
        glTranslatef(self.x, self.y, 0)
        glScalef(self.size, self.size, 1)
        
        # Draw selection glow
        if self.selection_glow > 0:
            glow_alpha = self.selection_glow / 20.0
            glColor4f(1.0, 1.0, 0.0, glow_alpha * 0.5)
            glBegin(GL_POLYGON)
            for i in range(36):
                angle = 2*math.pi*i/36
                glVertex2f(30 + 40*math.cos(angle), 40*math.sin(angle))
            glEnd()
        
        # Flip if moving left
        if self.dir == -1:
            glScalef(-1, 1, 1)
        
        glColor3f(*self.color)
        
        # Small fish body
        glBegin(GL_POLYGON)
        glVertex2f(0, 0)
        glVertex2f(30, 12)
        glVertex2f(55, 0)
        glVertex2f(30, -12)
        glEnd()
        
        # Tail
        glColor3f(self.color[0]*0.8, self.color[1]*0.8, self.color[2]*0.8)
        glBegin(GL_TRIANGLES)
        glVertex2f(0, 0)
        glVertex2f(-20, 15)
        glVertex2f(-20, -15)
        glEnd()
        
        # Eye
        glColor3f(0, 0, 0)
        glPointSize(3)
        glBegin(GL_POINTS)
        glVertex2f(45, 5)
        glEnd()
        
        glPopMatrix()
        
    def is_point_inside(self, px, py):
        dx = px - self.x
        dy = py - self.y
        return (dx**2 / (30**2) + dy**2 / (15**2)) <= 1

# ---------------- BIG FISH CLASS ----------------
class Fish:
    def __init__(self, x=None, y=None):
        if x is None:
            self.x = random.randint(100, WIDTH-100)
        else:
            self.x = x
            
        if y is None:
            self.y = random.randint(100, HEIGHT-100)
        else:
            self.y = y
            
        self.dir = random.choice([1, -1])
        self.dx = random.uniform(0.5, 1.5)
        self.eating_animation = 0
        self.target_food = None
        self.target_small_fish = None
        self.is_selected = False
        self.selection_glow = 0
        
        self.color_schemes = [
            ((1.0, 0.3, 0.3), (1.0, 0.5, 0.5), (0.1, 0.1, 0.1), (1.0, 0.8, 0.8)),
            ((1.0, 0.6, 0.2), (1.0, 0.7, 0.3), (0.1, 0.1, 0.1), (1.0, 0.9, 0.5)),
            ((1.0, 0.8, 0.2), (1.0, 0.9, 0.4), (0.1, 0.1, 0.1), (1.0, 0.95, 0.6)),
            ((0.3, 0.8, 0.3), (0.5, 1.0, 0.5), (0.1, 0.1, 0.1), (0.6, 1.0, 0.6)),
            ((0.2, 0.5, 1.0), (0.4, 0.7, 1.0), (0.1, 0.1, 0.1), (0.5, 0.8, 1.0)),
            ((0.8, 0.3, 0.8), (0.9, 0.5, 0.9), (0.1, 0.1, 0.1), (0.95, 0.6, 0.95)),
            ((1.0, 0.4, 0.6), (1.0, 0.6, 0.8), (0.1, 0.1, 0.1), (1.0, 0.7, 0.9)),
            ((0.3, 0.9, 0.9), (0.5, 1.0, 1.0), (0.1, 0.1, 0.1), (0.6, 1.0, 1.0))
        ]
        
        self.colors = random.choice(self.color_schemes)
        self.has_stripes = random.choice([True, False])
        self.stripe_color = (random.random(), random.random(), random.random())
        self.fish_id = random.randint(1, 1000)
        
    def find_nearest_food(self, foods):
        if not foods:
            return None
        nearest = min(foods, key=lambda f: math.sqrt((f.x - self.x)**2 + (f.y - self.y)**2))
        distance = math.sqrt((nearest.x - self.x)**2 + (nearest.y - self.y)**2)
        if distance < 100:
            return nearest
        return None
        
    def find_nearest_small_fish(self, small_fish_list):
        if not small_fish_list:
            return None
        nearest = min(small_fish_list, key=lambda f: math.sqrt((f.x - self.x)**2 + (f.y - self.y)**2))
        distance = math.sqrt((nearest.x - self.x)**2 + (nearest.y - self.y)**2)
        if distance < 80:
            return nearest
        return None
        
    def move_towards_target(self, target_x, target_y):
        dx = target_x - self.x
        dy = target_y - self.y
        distance = math.sqrt(dx*dx + dy*dy)
        if distance > 5:
            self.x += (dx / distance) * 2 * speed
            self.y += (dy / distance) * 2 * speed
            if dx > 0:
                self.dir = 1
            elif dx < 0:
                self.dir = -1
        return distance < 15
        
    def eat(self):
        self.eating_animation = 10
        return True
        
    def move(self, foods=None, small_fish_list=None):
        # Don't move if being dragged
        if self.is_selected:
            return None
            
        # First priority: chase small fish
        if small_fish_list:
            target_small_fish = self.find_nearest_small_fish(small_fish_list)
            if target_small_fish:
                reached = self.move_towards_target(target_small_fish.x, target_small_fish.y)
                if reached:
                    return target_small_fish
        
        # Second priority: chase food
        if foods:
            target = self.find_nearest_food(foods)
            if target:
                reached = self.move_towards_target(target.x, target.y)
                if reached:
                    return target
                    
        # Normal movement
        self.x += self.dx * self.dir * speed
        if self.x > WIDTH:
            self.x = 0
        elif self.x < 0:
            self.x = WIDTH
            
        if self.eating_animation > 0:
            self.eating_animation -= 1
            
        return None
        
    def is_point_inside(self, px, py):
        dx = px - self.x
        dy = py - self.y
        return (dx**2 / (50**2) + dy**2 / (25**2)) <= 1
        
    def set_selected(self, selected):
        self.is_selected = selected
        if selected:
            self.selection_glow = 20
            
    def update_selection_glow(self):
        if self.selection_glow > 0:
            self.selection_glow -= 1

    def draw(self, is_night=False):
        glPushMatrix()
        
        draw_x = self.x
        draw_y = self.y
        
        if self.dir == -1:
            glTranslatef(draw_x, draw_y, 0)
            glScalef(-1, 1, 1)
            glTranslatef(-draw_x, -draw_y, 0)
        
        brightness = 0.6 if is_night else 1.0
        
        if self.selection_glow > 0:
            glow_alpha = self.selection_glow / 20.0
            glColor4f(1.0, 1.0, 0.0, glow_alpha * 0.5)
            glBegin(GL_POLYGON)
            for i in range(36):
                angle = 2*math.pi*i/36
                glVertex2f(draw_x + 60*math.cos(angle), draw_y + 30*math.sin(angle))
            glEnd()
        
        glColor3f(self.colors[0][0] * brightness, 
                  self.colors[0][1] * brightness, 
                  self.colors[0][2] * brightness)
        glBegin(GL_POLYGON)
        glVertex2f(draw_x, draw_y)
        glVertex2f(draw_x+50, draw_y+22)
        glVertex2f(draw_x+95, draw_y)
        glVertex2f(draw_x+50, draw_y-22)
        glEnd()
        
        glColor3f((self.colors[0][0] + 0.15) * brightness,
                  (self.colors[0][1] + 0.15) * brightness,
                  (self.colors[0][2] + 0.15) * brightness)
        glBegin(GL_POLYGON)
        glVertex2f(draw_x+10, draw_y+5)
        glVertex2f(draw_x+45, draw_y+18)
        glVertex2f(draw_x+80, draw_y+5)
        glVertex2f(draw_x+45, draw_y+10)
        glEnd()
        
        if self.has_stripes:
            glColor3f(*self.stripe_color)
            for i in range(3):
                stripe_x = draw_x + 20 + i*20
                glBegin(GL_QUADS)
                glVertex2f(stripe_x, draw_y-18)
                glVertex2f(stripe_x+8, draw_y-18)
                glVertex2f(stripe_x+8, draw_y+18)
                glVertex2f(stripe_x, draw_y+18)
                glEnd()
        
        glColor3f(self.colors[1][0] * brightness,
                  self.colors[1][1] * brightness,
                  self.colors[1][2] * brightness)
        glBegin(GL_TRIANGLES)
        glVertex2f(draw_x, draw_y)
        glVertex2f(draw_x-35, draw_y+28)
        glVertex2f(draw_x-35, draw_y-28)
        glEnd()
        
        glColor3f(1.0, 1.0, 1.0)
        glBegin(GL_POLYGON)
        for i in range(20):
            angle = 2*math.pi*i/20
            glVertex2f(draw_x+78 + 5*math.cos(angle), draw_y+8 + 4*math.sin(angle))
        glEnd()
        
        glColor3f(*self.colors[2])
        glBegin(GL_POLYGON)
        for i in range(20):
            angle = 2*math.pi*i/20
            glVertex2f(draw_x+78 + 2.5*math.cos(angle), draw_y+8 + 2.5*math.sin(angle))
        glEnd()
        
        glColor3f(1.0, 1.0, 1.0)
        glPointSize(2)
        glBegin(GL_POINTS)
        glVertex2f(draw_x+77, draw_y+9)
        glEnd()
        
        if self.eating_animation > 0:
            glColor3f(0.8, 0.3, 0.3)
            glBegin(GL_TRIANGLES)
            glVertex2f(draw_x+93, draw_y)
            glVertex2f(draw_x+98, draw_y+5)
            glVertex2f(draw_x+98, draw_y-5)
            glEnd()
        
        glPopMatrix()

# ---------------- FOOD CLASS ----------------
class Food:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.size = 5
        self.sinking = True
        self.sink_speed = random.uniform(0.5, 1.5)
        self.life = 300
        self.color = (random.uniform(0.7, 0.9), random.uniform(0.4, 0.6), random.uniform(0.2, 0.4))
        self.particles = []
        for i in range(8):
            self.particles.append({
                'x': random.uniform(-8, 8),
                'y': random.uniform(-8, 8),
                'size': random.uniform(1, 3)
            })
        
    def update(self):
        if self.sinking:
            self.y -= self.sink_speed
        self.life -= 1
        return self.life > 0 and self.y > 0
        
    def draw(self):
        glColor4f(1.0, 0.8, 0.4, 0.3)
        glBegin(GL_POLYGON)
        for i in range(20):
            angle = 2*math.pi*i/20
            glVertex2f(self.x + 8*math.cos(angle), self.y + 8*math.sin(angle))
        glEnd()
        
        glColor3f(*self.color)
        glBegin(GL_POLYGON)
        for i in range(12):
            angle = 2*math.pi*i/12
            glVertex2f(self.x + self.size*math.cos(angle), 
                      self.y + self.size*0.7*math.sin(angle))
        glEnd()
        
        glColor3f(self.color[0] + 0.2, self.color[1] + 0.2, self.color[2] + 0.1)
        for particle in self.particles:
            glPointSize(particle['size'])
            glBegin(GL_POINTS)
            glVertex2f(self.x + particle['x'], self.y + particle['y'])
            glEnd()
            
        glColor3f(self.color[0] - 0.2, self.color[1] - 0.2, self.color[2] - 0.1)
        glBegin(GL_POINTS)
        glVertex2f(self.x, self.y)
        glEnd()

# ---------------- TIME OF DAY SYSTEM ----------------
class TimeOfDay:
    def __init__(self):
        self.time = 0
        self.cycle_speed = 0.002
        self.transition = 0
        self.last_time = 0
        
    def update(self):
        self.time += self.cycle_speed
        if self.time >= 4:
            self.time = 0
            
        current_period = int(self.time)
        if current_period != self.last_time:
            self.on_time_change(current_period)
            self.last_time = current_period
            
    def on_time_change(self, period):
        periods = ["Dawn", "Day", "Dusk", "Night"]
        print(f"\n🌅 Time changed to: {periods[period]} 🌙")
        if period == 3:
            print("✨ Bioluminescent creatures are glowing! ✨")
        elif period == 0:
            print("🌞 The sun is rising over the aquarium...")
            
    def get_background_color(self):
        t = self.time
        if t < 1:
            mix = t
            r = 0.2 + mix * 0.1
            g = 0.4 + mix * 0.15
            b = 0.6 + mix * 0.2
        elif t < 2:
            mix = t - 1
            r = 0.3 + mix * 0.1
            g = 0.55 - mix * 0.15
            b = 0.8 - mix * 0.2
        elif t < 3:
            mix = t - 2
            r = 0.4 - mix * 0.25
            g = 0.4 - mix * 0.25
            b = 0.6 - mix * 0.4
        else:
            r, g, b = 0.05, 0.05, 0.15
        return (r, g, b)
    
    def get_light_intensity(self):
        if self.time < 1:
            return 0.5 + self.time * 0.5
        elif self.time < 2:
            return 1.0
        elif self.time < 3:
            return 1.0 - (self.time - 2) * 0.5
        else:
            return 0.2
            
    def is_night(self):
        return int(self.time) == 3
        
    def is_day(self):
        return int(self.time) == 1

# ---------------- GLOWING CREATURES ----------------
class GlowingCreature:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.glow_intensity = random.uniform(0.3, 0.8)
        self.glow_direction = 1
        self.size = random.uniform(3, 6)
        
    def update(self):
        self.glow_intensity += 0.01 * self.glow_direction
        if self.glow_intensity > 0.8:
            self.glow_intensity = 0.8
            self.glow_direction = -1
        elif self.glow_intensity < 0.3:
            self.glow_intensity = 0.3
            self.glow_direction = 1
            
    def draw(self, is_night):
        if is_night:
            colors = [(0.2, 0.8, 0.3), (0.1, 0.6, 0.2), (0.3, 0.9, 0.4)]
            for layer, color in enumerate(colors):
                alpha = self.glow_intensity * (1 - layer * 0.3)
                glColor4f(color[0], color[1], color[2], alpha)
                radius = self.size + layer * 2
                glBegin(GL_POLYGON)
                for i in range(16):
                    angle = 2*math.pi*i/16
                    glVertex2f(self.x + radius*math.cos(angle),
                              self.y + radius*math.sin(angle))
                glEnd()
        else:
            glColor3f(0.3, 0.7, 0.3)
            glPointSize(2)
            glBegin(GL_POINTS)
            glVertex2f(self.x, self.y)
            glEnd()

# ---------------- SUN RAYS ----------------
class SunRay:
    def __init__(self):
        self.x = random.randint(0, WIDTH)
        self.angle = random.uniform(-0.2, 0.2)
        self.alpha = random.uniform(0.05, 0.15)
        
    def draw(self, intensity):
        alpha = self.alpha * intensity
        glColor4f(1.0, 0.95, 0.8, alpha)
        glBegin(GL_POLYGON)
        glVertex2f(self.x, HEIGHT)
        glVertex2f(self.x + 80, HEIGHT)
        glVertex2f(self.x + 80 + self.angle*200, 0)
        glVertex2f(self.x + self.angle*200, 0)
        glEnd()

# ---------------- STARS ----------------
class Star:
    def __init__(self):
        self.x = random.randint(0, WIDTH)
        self.y = random.randint(HEIGHT-150, HEIGHT)
        self.twinkle = random.uniform(0.3, 0.8)
        self.twinkle_speed = random.uniform(0.02, 0.05)
        self.direction = 1
        
    def update(self):
        self.twinkle += 0.02 * self.direction
        if self.twinkle > 0.8:
            self.twinkle = 0.8
            self.direction = -1
        elif self.twinkle < 0.2:
            self.twinkle = 0.2
            self.direction = 1
            
    def draw(self):
        glColor4f(1.0, 1.0, 0.9, self.twinkle)
        glPointSize(2)
        glBegin(GL_POINTS)
        glVertex2f(self.x, self.y)
        glEnd()

# ---------------- MOON ----------------
class Moon:
    def __init__(self):
        self.x = WIDTH - 100
        self.y = HEIGHT - 80
        
    def draw(self):
        glColor3f(0.9, 0.9, 0.8)
        glBegin(GL_POLYGON)
        for i in range(36):
            angle = 2*math.pi*i/36
            glVertex2f(self.x + 25*math.cos(angle),
                      self.y + 25*math.sin(angle))
        glEnd()
        glColor3f(0.7, 0.7, 0.6)
        glBegin(GL_POLYGON)
        for i in range(20):
            angle = 2*math.pi*i/20
            glVertex2f(self.x - 5 + 8*math.cos(angle),
                      self.y + 3 + 8*math.sin(angle))
        glEnd()

# ---------------- STONE CLASS ----------------
class BigStone:
    def __init__(self, x, y, size, stone_type):
        self.x = x
        self.y = y
        self.size = size
        self.stone_type = stone_type
        
        self.colors = {
            0: {'main': (0.8, 0.3, 0.3), 'light': (0.95, 0.4, 0.4), 'dark': (0.6, 0.2, 0.2)},
            1: {'main': (0.3, 0.6, 0.8), 'light': (0.4, 0.75, 0.95), 'dark': (0.2, 0.45, 0.6)},
            2: {'main': (0.7, 0.7, 0.2), 'light': (0.85, 0.85, 0.3), 'dark': (0.5, 0.5, 0.1)},
            3: {'main': (0.6, 0.3, 0.7), 'light': (0.75, 0.4, 0.85), 'dark': (0.45, 0.2, 0.55)},
            4: {'main': (0.2, 0.7, 0.4), 'light': (0.3, 0.85, 0.5), 'dark': (0.15, 0.55, 0.3)},
            5: {'main': (0.8, 0.5, 0.2), 'light': (0.95, 0.65, 0.3), 'dark': (0.6, 0.35, 0.1)},
            6: {'main': (0.5, 0.5, 0.5), 'light': (0.7, 0.7, 0.7), 'dark': (0.3, 0.3, 0.3)},
            7: {'main': (0.7, 0.2, 0.5), 'light': (0.85, 0.3, 0.65), 'dark': (0.55, 0.15, 0.35)}
        }
        
        self.color = self.colors[stone_type % len(self.colors)]
        
    def draw(self):
        glColor3f(*self.color['main'])
        glBegin(GL_POLYGON)
        for i in range(48):
            angle = 2*math.pi*i/48
            radius_var = 1 + math.sin(angle * 4) * 0.15 + math.cos(angle * 7) * 0.08
            x = self.x + (self.size * radius_var * math.cos(angle))
            y = self.y + (self.size * 0.65 * radius_var * math.sin(angle))
            glVertex2f(x, y)
        glEnd()
        
        glColor3f(*self.color['dark'])
        glBegin(GL_POLYGON)
        for i in range(30):
            angle = 2*math.pi*i/30
            x = self.x + (self.size * 0.55 * math.cos(angle + 0.8))
            y = self.y + (self.size * 0.4 * math.sin(angle + 0.8)) + 8
            glVertex2f(x, y)
        glEnd()
        
        glColor3f(*self.color['light'])
        glBegin(GL_POLYGON)
        for i in range(20):
            angle = 2*math.pi*i/20
            x = self.x + (self.size * 0.35 * math.cos(angle)) - 8
            y = self.y + (self.size * 0.25 * math.sin(angle)) + 12
            glVertex2f(x, y)
        glEnd()

class ColorfulPebble:
    def __init__(self, x, y, size):
        self.x = x
        self.y = y
        self.size = size
        self.color = (random.uniform(0.4, 0.9), random.uniform(0.3, 0.8), random.uniform(0.2, 0.7))
        
    def draw(self):
        glColor3f(*self.color)
        glBegin(GL_POLYGON)
        for i in range(20):
            angle = 2*math.pi*i/20
            x = self.x + (self.size * math.cos(angle))
            y = self.y + (self.size * 0.7 * math.sin(angle))
            glVertex2f(x, y)
        glEnd()

class GrassBlade:
    def __init__(self, x, base_y, height, curve):
        self.x = x
        self.base_y = base_y
        self.height = height
        self.curve = curve
        
    def draw(self):
        glBegin(GL_TRIANGLE_STRIP)
        for t in range(0, 21):
            t_norm = t / 20.0
            y = self.base_y + (self.height * t_norm)
            x_offset = self.curve * math.sin(t_norm * math.pi) * (1 - t_norm)
            x1 = self.x - 3 * (1 - t_norm) + x_offset
            x2 = self.x + 3 * (1 - t_norm) + x_offset
            r = 0.2 + t_norm * 0.15
            g = 0.6 + t_norm * 0.2
            b = 0.1 + t_norm * 0.05
            glColor3f(r, g, b)
            glVertex2f(x1, y)
            glVertex2f(x2, y)
        glEnd()

class GrassGroup:
    def __init__(self):
        self.grass_blades = []
        for patch in range(20):
            x = patch * 45 + random.randint(-15, 15)
            for i in range(4):
                blade_x = x + random.randint(-12, 12)
                height = random.randint(35, 70)
                curve = random.uniform(-10, 10)
                self.grass_blades.append(GrassBlade(blade_x, 5, height, curve))
        
        for i in range(30):
            x = random.randint(0, WIDTH)
            height = random.randint(50, 85)
            curve = random.uniform(-12, 12)
            self.grass_blades.append(GrassBlade(x, 5, height, curve))
    
    def draw(self):
        for blade in self.grass_blades:
            blade.draw()

class Seaweed:
    def __init__(self, x, base_y):
        self.x = x
        self.base_y = base_y
        self.height = random.randint(100, 180)
        self.waviness = random.uniform(0.4, 0.8)
        
    def draw(self):
        glColor3f(0.1, 0.55, 0.2)
        glLineWidth(5)
        glBegin(GL_LINE_STRIP)
        for i in range(25):
            t = i / 24.0
            y = self.base_y + self.height * t
            x_offset = math.sin(t * math.pi * 2.5) * self.waviness * (1 - t) * 18
            glVertex2f(self.x + x_offset, y)
        glEnd()
        
        glColor3f(0.15, 0.65, 0.25)
        for i in range(4, 22, 3):
            t = i / 21.0
            y = self.base_y + self.height * t
            x_offset = math.sin(t * math.pi * 2.5) * self.waviness * (1 - t) * 18
            glBegin(GL_TRIANGLES)
            glVertex2f(self.x + x_offset, y)
            glVertex2f(self.x + x_offset + 12, y + 15)
            glVertex2f(self.x + x_offset - 10, y + 10)
            glEnd()

def draw_sand():
    glColor3f(0.85, 0.78, 0.58)
    glBegin(GL_QUADS)
    glVertex2f(0, 0)
    glVertex2f(WIDTH, 0)
    glVertex2f(WIDTH, 70)
    glVertex2f(0, 70)
    glEnd()
    
    glColor3f(0.65, 0.58, 0.4)
    glPointSize(1.5)
    glBegin(GL_POINTS)
    for i in range(800):
        x = random.randint(0, WIDTH)
        y = random.randint(0, 70)
        glVertex2f(x, y)
    glEnd()

class Bubble:
    def __init__(self):
        self.x = random.randint(50, WIDTH-50)
        self.y = random.randint(0, 200)
        self.r = random.randint(3, 9)
        self.speed = random.uniform(0.8, 2.2)

    def move(self):
        self.y += self.speed
        if self.y > HEIGHT:
            self.y = 0
            self.x = random.randint(50, WIDTH-50)

    def draw(self):
        glColor4f(0.85, 0.92, 1.0, 0.6)
        glBegin(GL_POLYGON)
        for i in range(30):
            angle = 2*math.pi*i/30
            glVertex2f(self.x + self.r*math.cos(angle),
                       self.y + self.r*math.sin(angle))
        glEnd()
        
        glColor4f(1.0, 1.0, 1.0, 0.8)
        glBegin(GL_POLYGON)
        for i in range(15):
            angle = 2*math.pi*i/15
            glVertex2f(self.x + self.r*0.35*math.cos(angle) + self.r*0.35,
                       self.y + self.r*0.35*math.sin(angle) + self.r*0.35)
        glEnd()

# ---------------- CHECK OVERLAP ----------------
def check_overlap(new_fish, fish_list, min_distance=80):
    for fish in fish_list:
        distance = math.sqrt((new_fish.x - fish.x)**2 + (new_fish.y - fish.y)**2)
        if distance < min_distance:
            return True
    return False

def create_fish_without_overlap():
    max_attempts = 100
    fish_size = 120
    
    grid_cols = 4
    grid_rows = 3
    cell_width = WIDTH // grid_cols
    cell_height = HEIGHT // grid_rows
    
    for attempt in range(max_attempts):
        col = random.randint(0, grid_cols - 1)
        row = random.randint(0, grid_rows - 1)
        
        x = col * cell_width + random.randint(50, cell_width - 50)
        y = row * cell_height + random.randint(50, cell_height - 50)
        
        x = max(50, min(WIDTH - 50, x))
        y = max(100, min(HEIGHT - 100, y))
        
        new_fish = Fish(x, y)
        
        if not check_overlap(new_fish, fish_list, fish_size):
            return new_fish
    
    for y_pos in range(100, HEIGHT - 100, 100):
        for x_pos in range(50, WIDTH - 100, 150):
            new_fish = Fish(x_pos, y_pos)
            if not check_overlap(new_fish, fish_list, fish_size):
                return new_fish
    
    return Fish()

def create_small_fish_without_overlap():
    max_attempts = 100
    for attempt in range(max_attempts):
        x = random.randint(30, WIDTH-30)
        y = random.randint(30, HEIGHT-30)
        new_small_fish = SmallFish(x, y)
        
        overlap = False
        for fish in fish_list:
            distance = math.sqrt((new_small_fish.x - fish.x)**2 + (new_small_fish.y - fish.y)**2)
            if distance < 60:
                overlap = True
                break
        
        for sf in small_fish_list:
            distance = math.sqrt((new_small_fish.x - sf.x)**2 + (new_small_fish.y - sf.y)**2)
            if distance < 30:
                overlap = True
                break
                
        if not overlap:
            return new_small_fish
    
    return SmallFish()

# ---------------- ADD NEW FISH ----------------
def add_new_fish():
    global fish_list
    new_fish = create_fish_without_overlap()
    fish_list.append(new_fish)
    color_names = ["Red", "Orange", "Golden", "Green", "Blue", "Purple", "Pink", "Cyan"]
    fish_color_index = len(fish_list) - 1
    print(f"🐟 New big fish added! Total big fish: {len(fish_list)} | Color: {color_names[fish_color_index % len(color_names)]}")
    glutPostRedisplay()

def add_new_small_fish():
    global small_fish_list
    new_small_fish = create_small_fish_without_overlap()
    small_fish_list.append(new_small_fish)
    print(f"🐠 New small fish added! Total small fish: {len(small_fish_list)}")
    glutPostRedisplay()

# ---------------- REMOVE LAST FISH ----------------
def remove_last_fish():
    global fish_list
    if len(fish_list) > 1:
        removed = fish_list.pop()
        print(f"❌ Big fish removed! Total big fish: {len(fish_list)}")
    else:
        print("⚠️ Cannot remove the last big fish! At least 1 big fish must remain.")
    glutPostRedisplay()

def remove_last_small_fish():
    global small_fish_list
    if small_fish_list:
        removed = small_fish_list.pop()
        print(f"❌ Small fish removed! Total small fish: {len(small_fish_list)}")
    else:
        print("⚠️ No small fish to remove!")
    glutPostRedisplay()

# ---------------- MOUSE FUNCTIONS FOR DRAGGING BOTH FISH ----------------
def get_fish_at_position(x, y):
    # Check big fish first
    for fish in reversed(fish_list):
        if fish.is_point_inside(x, y):
            return ('big', fish)
    # Check small fish
    for small_fish in reversed(small_fish_list):
        if small_fish.is_point_inside(x, y):
            return ('small', small_fish)
    return None

def mouse(button, state, x, y):
    global selected_fish, selected_small_fish, mouse_dragging, last_mouse_x, last_mouse_y
    
    world_y = HEIGHT - y
    
    if button == GLUT_LEFT_BUTTON:
        if state == GLUT_DOWN:
            result = get_fish_at_position(x, world_y)
            if result:
                fish_type, fish_obj = result
                if fish_type == 'big':
                    selected_fish = fish_obj
                    selected_small_fish = None
                    mouse_dragging = True
                    last_mouse_x = x
                    last_mouse_y = world_y
                    fish_obj.set_selected(True)
                    print(f"🐟 Big fish selected at position ({int(fish_obj.x)}, {int(fish_obj.y)})")
                else:  # small fish
                    selected_small_fish = fish_obj
                    selected_fish = None
                    mouse_dragging = True
                    last_mouse_x = x
                    last_mouse_y = world_y
                    fish_obj.set_selected(True)
                    print(f"🐠 Small fish selected at position ({int(fish_obj.x)}, {int(fish_obj.y)})")
            else:
                foods.append(Food(x, world_y))
                print(f"🍕 You fed the fish at ({x}, {world_y})!")
                score_system.add_food_score(10)
                
        elif state == GLUT_UP:
            if selected_fish:
                selected_fish.set_selected(False)
                selected_fish = None
            if selected_small_fish:
                selected_small_fish.set_selected(False)
                selected_small_fish = None
            mouse_dragging = False

def motion(x, y):
    global selected_fish, selected_small_fish, last_mouse_x, last_mouse_y
    
    if mouse_dragging:
        world_y = HEIGHT - y
        
        dx = x - last_mouse_x
        dy = world_y - last_mouse_y
        
        if selected_fish:
            new_x = selected_fish.x + dx
            new_y = selected_fish.y + dy
            
            new_x = max(50, min(WIDTH - 50, new_x))
            new_y = max(50, min(HEIGHT - 50, new_y))
            
            selected_fish.x = new_x
            selected_fish.y = new_y
            
            if dx != 0:
                selected_fish.dir = 1 if dx > 0 else -1
                
        elif selected_small_fish:
            new_x = selected_small_fish.x + dx
            new_y = selected_small_fish.y + dy
            
            new_x = max(30, min(WIDTH - 30, new_x))
            new_y = max(30, min(HEIGHT - 30, new_y))
            
            selected_small_fish.x = new_x
            selected_small_fish.y = new_y
            
            if dx != 0:
                selected_small_fish.dir = 1 if dx > 0 else -1
        
        last_mouse_x = x
        last_mouse_y = world_y
        
        glutPostRedisplay()

# ---------------- INITIALIZE ----------------
big_stones = []
colorful_pebbles = []
seaweeds = []
grass_group = None
glowing_creatures = []
sun_rays = []
stars = []
moon = None
time_of_day = None
score_system = None

def init_environment():
    global grass_group, moon, time_of_day, score_system
    
    score_system = ScoreSystem()
    time_of_day = TimeOfDay()
    
    stone_positions = [
        (60, 35, 55, 0), (180, 25, 65, 1), (320, 40, 58, 2),
        (480, 30, 70, 3), (620, 45, 52, 4), (740, 28, 60, 5),
        (130, 15, 45, 6), (400, 20, 48, 7), (560, 35, 55, 0),
        (700, 20, 50, 2), (250, 15, 42, 4), (50, 10, 40, 5)
    ]
    
    for x, y, size, stone_type in stone_positions:
        big_stones.append(BigStone(x, y, size, stone_type))
    
    for i in range(80):
        x = random.randint(0, WIDTH)
        y = random.randint(0, 55)
        size = random.uniform(5, 12)
        colorful_pebbles.append(ColorfulPebble(x, y, size))
    
    seaweed_positions = [20, 85, 145, 210, 280, 345, 410, 475, 540, 610, 680, 745, 780]
    for x in seaweed_positions:
        seaweeds.append(Seaweed(x, 5))
    
    grass_group = GrassGroup()
    
    for i in range(30):
        x = random.randint(0, WIDTH)
        y = random.randint(20, HEIGHT-100)
        glowing_creatures.append(GlowingCreature(x, y))
    
    for i in range(8):
        sun_rays.append(SunRay())
    
    for i in range(50):
        stars.append(Star())
    
    moon = Moon()

# ---------------- SPAWN FOOD ----------------
def spawn_food():
    x = random.randint(50, WIDTH-50)
    y = random.randint(100, HEIGHT-50)
    foods.append(Food(x, y))
    print(f"🍕 Food spawned at ({x}, {y})! {len(foods)} food available")

# ---------------- SPEED CONTROL FUNCTIONS ----------------
def increase_speed():
    global speed
    speed += 0.3
    print(f"🐟 Speed increased to: {speed:.1f}")

def decrease_speed():
    global speed
    speed = max(0.3, speed-0.3)
    print(f"🐟 Speed decreased to: {speed:.1f}")

# ---------------- DISPLAY ----------------
def display():
    global time_of_day, score_system, food_spawn_timer
    
    glClear(GL_COLOR_BUFFER_BIT)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    
    time_of_day.update()
    bg_color = time_of_day.get_background_color()
    glClearColor(bg_color[0], bg_color[1], bg_color[2], 1)
    
    # Update selection glows
    for fish in fish_list:
        fish.update_selection_glow()
    for small_fish in small_fish_list:
        small_fish.update_selection_glow()
    
    food_spawn_timer += 1
    if food_spawn_timer > 150 and len(foods) < 10:
        spawn_food()
        food_spawn_timer = 0
    
    # Randomly spawn small fish
    if random.randint(1, 300) == 1 and len(small_fish_list) < 15:
        add_new_small_fish()
    
    draw_sand()
    
    if time_of_day.is_night():
        moon.draw()
        for star in stars:
            star.update()
            star.draw()
    
    intensity = time_of_day.get_light_intensity()
    if intensity > 0.3:
        for ray in sun_rays:
            ray.draw(intensity)
    
    for stone in big_stones:
        stone.draw()
    
    for pebble in colorful_pebbles:
        pebble.draw()
    
    for seaweed in seaweeds:
        seaweed.draw()
    
    if grass_group:
        grass_group.draw()
    
    for creature in glowing_creatures:
        creature.update()
        creature.draw(time_of_day.is_night())
    
    for i, food in enumerate(foods[:]):
        if not food.update():
            foods.pop(i)
        else:
            food.draw()
    
    # Draw small fish
    for small_fish in small_fish_list[:]:
        small_fish.move()
        small_fish.draw()
    
    # Update big fish and handle eating
    for fish in fish_list:
        eaten_item = fish.move(foods, small_fish_list)
        if eaten_item:
            if eaten_item in foods:
                fish.eat()
                foods.remove(eaten_item)
                score_system.add_food_score(10)
            elif eaten_item in small_fish_list:
                fish.eat()
                small_fish_list.remove(eaten_item)
                score_system.add_small_fish_score(30)
    
    for b in bubbles:
        b.move()
        b.draw()
    
    for fish in fish_list:
        fish.draw(time_of_day.is_night())
    
    # Display scores and fish count on screen only
    glColor3f(1.0, 1.0, 1.0)
    glRasterPos2f(10, HEIGHT - 20)
    score_text = f"Food Score: {score_system.get_food_score()}  Fish Score: {score_system.get_fish_score()}  TOTAL: {score_system.get_total()}  |  Big Fish: {len(fish_list)}  Small Fish: {len(small_fish_list)}"
    for ch in score_text:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))
    
    glFlush()
    glutSwapBuffers()

# ---------------- KEYBOARD ----------------
def keyboard(key, x, y):
    global time_of_day

    if key == b'i':
        increase_speed()
    if key == b'd':
        decrease_speed()
    if key == b't':
        time_of_day.time += 1
        if time_of_day.time >= 4:
            time_of_day.time = 0
        periods = ["Dawn", "Day", "Dusk", "Night"]
        print(f"⏰ Time skipped to: {periods[int(time_of_day.time)]}")
    if key == b'r':
        time_of_day.time = 1
        print("🌞 Time reset to Day")
    if key == b'f':
        spawn_food()
    if key == b'a':
        add_new_fish()
    if key == b's':
        add_new_small_fish()
    if key == b'x':
        remove_last_fish()
    if key == b'c':
        remove_last_small_fish()
    if key == b'x1':
        sys.exit(0)
    
    glutPostRedisplay()

# ---------------- TIMER ----------------
def timer(v):
    glutPostRedisplay()
    glutTimerFunc(30, timer, 0)

# ---------------- INIT ----------------
def init():
    glDisable(GL_DEPTH_TEST)
    glMatrixMode(GL_PROJECTION)
    gluOrtho2D(0, WIDTH, 0, HEIGHT)

# ---------------- MAIN ----------------
glutInit()
glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_ALPHA)

glutInitWindowSize(WIDTH, HEIGHT)
glutCreateWindow(b"                                                                                               Animated Aquarium")

init()
init_environment()

print("🐠 ANIMATED AQUARIUM 🐠")
print("="*55)

for i in range(6):
    fish = create_fish_without_overlap()
    fish_list.append(fish)
    color_names = ["Red", "Orange", "Golden", "Green", "Blue", "Purple", "Pink", "Cyan"]
    print(f"  Big Fish {i+1}: Position ({int(fish.x)}, {int(fish.y)}) | Color: {color_names[i % len(color_names)]}")

for i in range(5):
    small_fish = create_small_fish_without_overlap()
    small_fish_list.append(small_fish)
    print(f"  Small Fish {i+1}: Position ({int(small_fish.x)}, {int(small_fish.y)})")

for i in range(40):
    bubbles.append(Bubble())

print("\n🎮 CONTROLS:")
print("  🖱️ LEFT CLICK & DRAG - Move ANY fish (big or small)!")
print("  🖱️ LEFT CLICK (on water) - Feed fish (+10 points)")
print("  'f' - Spawn food manually")
print("  'a' - Add new BIG fish ➕")
print("  's' - Add new SMALL fish 🐠")
print("  'x' - Remove last BIG fish ❌")
print("  'c' - Remove last SMALL fish ❌")
print("\n⚡ SPEED CONTROLS:")
print("  'i' - Increase speed 🚀")
print("  'd' - Decrease speed 🐢")
print("\n🌞 OTHER CONTROLS:")
print("  't' - Skip time (Day/Night cycle) ⏰")
print("  'r' - Reset to Day time 🌞")
print(f"\n⚡ Current speed: {speed:.1f}")
print(f"🐟 Initial big fish count: {len(fish_list)}")
print(f"🐠 Initial small fish count: {len(small_fish_list)}")
 
glutDisplayFunc(display)
glutKeyboardFunc(keyboard)
glutMouseFunc(mouse)
glutMotionFunc(motion)
glutTimerFunc(30, timer, 0)
glutMainLoop()
