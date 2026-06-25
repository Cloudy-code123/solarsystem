"""
3D Solar System Simulation
==========================
Controls:
  Mouse drag left  = rotate camera
  Mouse drag right = pan camera
  Scroll wheel     = zoom in/out
  WASD             = move camera
  R                = reset camera
  ESC              = exit
  SPACE            = pause/resume
  O                = toggle orbit paths
  L                = toggle planet labels
  + / -            = speed up / slow down time
  Double-click     = focus on planet
"""

import sys, math, random, time
import pygame
from OpenGL.GL import *
from OpenGL.GLU import *


# ─── Constants ───────────────────────────────────────────────────────────────
SCREEN_W, SCREEN_H = 1280, 720
FOV = 60
NEAR = 0.1
FAR = 500

# Planet colors
COLORS = {
    'sun':     (1.00, 0.80, 0.20),
    'mercury': (0.70, 0.70, 0.70),
    'venus':   (0.90, 0.85, 0.60),
    'earth':   (0.20, 0.50, 0.90),
    'mars':    (0.85, 0.35, 0.20),
    'jupiter': (0.85, 0.65, 0.40),
    'saturn':  (0.80, 0.70, 0.50),
    'uranus':  (0.50, 0.85, 0.85),
    'neptune': (0.20, 0.30, 0.80),
}


# ─── Utility: sphere mesh generation ────────────────────────────────────────

def make_sphere(radius, slices=24, stacks=16):
    """Return (vertices, normals, texcoords) lists for a sphere."""
    verts, norms, texs = [], [], []
    for j in range(stacks + 1):
        lat = math.pi * (-0.5 + float(j) / stacks)
        for i in range(slices + 1):
            lon = 2 * math.pi * float(i) / slices
            x = math.cos(lat) * math.cos(lon)
            y = math.sin(lat)
            z = math.cos(lat) * math.sin(lon)
            verts.append((x * radius, y * radius, z * radius))
            norms.append((x, y, z))
            texs.append((float(i) / slices, float(j) / stacks))
    indices = []
    for j in range(stacks):
        for i in range(slices):
            a = j * (slices + 1) + i
            b = a + slices + 1
            indices.extend([a, b, a + 1, b, b + 1, a + 1])
    return verts, norms, texs, indices


def make_circle_points(radius, segments=64):
    points = []
    for i in range(segments + 1):
        ang = 2 * math.pi * i / segments
        points.append((radius * math.cos(ang), 0, radius * math.sin(ang)))
    return points


def compile_sphere_display_list(radius, color, slices=20, stacks=12):
    """Compile an OpenGL display list for a colored sphere."""
    verts, norms, texs, idx = make_sphere(radius, slices, stacks)
    dl = glGenLists(1)
    glNewList(dl, GL_COMPILE)
    glColor3f(*color)
    glBegin(GL_TRIANGLES)
    for i in range(0, len(idx), 3):
        for offset in range(3):
            vi = idx[i + offset]
            glNormal3f(*norms[vi])
            glVertex3f(*verts[vi])
    glEnd()
    glEndList()
    return dl


# ─── Planet class ────────────────────────────────────────────────────────────

class Planet:
    """Represents a planet with orbital and rotational motion."""

    def __init__(self, name, distance, radius, color, orbital_speed,
                 rot_speed=0.5, inclination=0.0, has_rings=False):
        self.name = name
        self.distance = distance
        self.radius = radius
        self.color = color
        self.orbital_speed = orbital_speed  # radians per second
        self.rot_speed = rot_speed          # radians per second
        self.inclination = inclination      # tilt in radians
        self.has_rings = has_rings

        self.angle = random.uniform(0, 2 * math.pi)  # random start position
        self.rot_angle = 0.0
        self.x = self.z = 0.0

        self.display_list = None
        self.orbit_line = None

        # For double-click focus tracking
        self.screen_pos = (0, 0)

    def compile_gl(self):
        """Compile OpenGL display lists (call after GL context is active)."""
        self.display_list = compile_sphere_display_list(self.radius, self.color)
        pts = make_circle_points(self.distance, 64)
        self.orbit_line = glGenLists(1)
        glNewList(self.orbit_line, GL_COMPILE)
        glColor4f(0.3, 0.3, 0.4, 0.4)
        glBegin(GL_LINE_LOOP)
        for p in pts:
            glVertex3f(*p)
        glEnd()
        glEndList()

    def update(self, dt, speed=1.0):
        self.angle += self.orbital_speed * dt * speed
        self.rot_angle += self.rot_speed * dt * speed
        self.x = self.distance * math.cos(self.angle)
        self.z = self.distance * math.sin(self.angle)

    def draw(self, show_orbit=True):
        glPushMatrix()
        glTranslatef(self.x, 0, self.z)

        # Apply inclination tilt
        glRotatef(self.inclination, 0, 0, 1)

        # Axial rotation
        glRotatef(math.degrees(self.rot_angle), 0, 1, 0)

        # Draw planet
        glCallList(self.display_list)

        # Saturn rings
        if self.has_rings:
            self.draw_rings()

        glPopMatrix()

        # Orbit path
        if show_orbit:
            glCallList(self.orbit_line)

    def draw_rings(self):
        """Draw rings around Saturn."""
        inner = self.radius * 1.4
        outer = self.radius * 2.6
        segments = 48
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        for ring_idx in range(4):
            r_inner = inner + (outer - inner) * ring_idx / 4
            r_outer = inner + (outer - inner) * (ring_idx + 1) / 4
            alpha = 0.15 + 0.15 * (1 - ring_idx / 4)
            glColor4f(0.7, 0.6, 0.4, alpha)
            glBegin(GL_TRIANGLE_STRIP)
            for i in range(segments + 1):
                ang = 2 * math.pi * i / segments
                c, s = math.cos(ang), math.sin(ang)
                glVertex3f(r_inner * c, 0, r_inner * s)
                glVertex3f(r_outer * c, 0, r_outer * s)
            glEnd()

        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)

    def get_world_pos(self):
        return (self.x, 0.0, self.z)

    def __repr__(self):
        return f'<Planet {self.name}>'


# ─── Camera class ───────────────────────────────────────────────────────────

class Camera:
    """Orbital camera with spherical coordinates."""

    def __init__(self):
        self.theta = math.radians(45)    # horizontal angle
        self.phi = math.radians(30)      # vertical angle
        self.distance = 45               # distance from origin
        self.target = [0.0, 0.0, 0.0]    # look-at point
        self.fov = FOV

        self.mouse_down = False
        self.mouse_button = None
        self.last_mouse = (0, 0)
        self.dragging = False

    def rotate(self, dx, dy):
        self.theta += dx * 0.005
        self.phi += dy * 0.005
        self.phi = max(math.radians(1), min(math.radians(89), self.phi))

    def zoom(self, amount):
        self.distance = max(2, min(200, self.distance - amount))

    def pan(self, dx, dy):
        forward = self.get_forward()
        right = self.get_right()
        up = self.get_up()
        speed = self.distance * 0.002
        self.target[0] += (-right[0] * dx + up[0] * dy) * speed
        self.target[1] += (-right[1] * dx + up[1] * dy) * speed
        self.target[2] += (-right[2] * dx + up[2] * dy) * speed

    def move_forward(self, amount):
        forward = self.get_forward()
        speed = self.distance * 0.02
        self.target[0] += forward[0] * amount * speed
        self.target[1] += forward[1] * amount * speed
        self.target[2] += forward[2] * amount * speed

    def move_right(self, amount):
        right = self.get_right()
        speed = self.distance * 0.02
        self.target[0] += right[0] * amount * speed
        self.target[1] += right[1] * amount * speed
        self.target[2] += right[2] * amount * speed

    def get_forward(self):
        tx = math.cos(self.theta) * math.cos(self.phi)
        ty = math.sin(self.phi)
        tz = math.sin(self.theta) * math.cos(self.phi)
        return (tx, ty, tz)

    def get_right(self):
        f = self.get_forward()
        up = (0, 1, 0)
        rx = f[1] * up[2] - f[2] * up[1]
        ry = f[2] * up[0] - f[0] * up[2]
        rz = f[0] * up[1] - f[1] * up[0]
        return (rx, ry, rz)

    def get_up(self):
        f = self.get_forward()
        r = self.get_right()
        ux = r[1] * f[2] - r[2] * f[1]
        uy = r[2] * f[0] - r[0] * f[2]
        uz = r[0] * f[1] - r[1] * f[0]
        return (ux, uy, uz)

    def get_position(self):
        f = self.get_forward()
        return (
            self.target[0] + f[0] * self.distance,
            self.target[1] + f[1] * self.distance,
            self.target[2] + f[2] * self.distance,
        )

    def look_at(self, pos):
        self.target = list(pos)
        self.distance = 15

    def reset(self):
        self.__init__()

    def apply(self):
        glLoadIdentity()
        pos = self.get_position()
        gluLookAt(pos[0], pos[1], pos[2],
                  self.target[0], self.target[1], self.target[2],
                  0, 1, 0)


# ─── Star field ──────────────────────────────────────────────────────────────

class StarField:
    """Renders a background star field."""

    def __init__(self, count=3000, spread=200):
        self.stars = []
        for _ in range(count):
            x = random.uniform(-spread, spread)
            y = random.uniform(-spread, spread)
            z = random.uniform(-spread, spread)
            brightness = random.uniform(0.3, 1.0)
            size = random.uniform(0.5, 2.0)
            self.stars.append((x, y, z, brightness, size))

    def draw(self):
        glDisable(GL_LIGHTING)
        glDisable(GL_DEPTH_TEST)
        glPointSize(1.5)
        glBegin(GL_POINTS)
        for x, y, z, b, s in self.stars:
            glColor3f(b, b, b * 0.9)
            glVertex3f(x, y, z)
        glEnd()
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)


# ─── Solar System class ──────────────────────────────────────────────────────

class SolarSystem:
    """Orchestrates the simulation: planets, camera, rendering, UI."""

    def __init__(self):
        self.running = True
        self.paused = False
        self.speed = 1.0
        self.show_orbits = True
        self.show_labels = True
        self.focused_planet = None
        self.focus_transition = 0.0

        self.clock = pygame.time.Clock()
        self.font = None
        self.font_big = None
        self.minimap_surf = None

        self.camera = Camera()
        self.stars = StarField(4000, 300)
        self.planets = []
        self.light_pos = [0, 0, 0]

        self._build_planets()

        self.sun_list = None
        self._gl_compiled = False

        # Double-click detection
        self.last_click_time = 0
        self.last_click_pos = (0, 0)

    def _build_planets(self):
        # (name, distance, radius, color_name, orbital_speed, rot_speed, inclination, has_rings)
        planet_data = [
            ('Mercury',   5,  0.35, 'mercury', 1.6,  0.3,  0.03, False),
            ('Venus',     8,  0.70, 'venus',   1.2,  0.2,  177.4, False),
            ('Earth',     11, 0.75, 'earth',   1.0,  1.0,  23.4, False),
            ('Mars',      15, 0.45, 'mars',    0.8,  0.97, 25.2, False),
            ('Jupiter',   22, 2.20, 'jupiter', 0.4,  2.4,  3.1, False),
            ('Saturn',    30, 1.80, 'saturn',  0.3,  2.18, 26.7, True),
            ('Uranus',    38, 1.00, 'uranus',  0.2,  1.39, 97.8, False),
            ('Neptune',   46, 0.90, 'neptune', 0.15, 1.49, 28.3, False),
        ]
        for name, dist, rad, col, orb_spd, rot_spd, incl, rings in planet_data:
            p = Planet(name, dist, rad, COLORS[col],
                       orbital_speed=orb_spd, rot_speed=rot_spd,
                       inclination=math.radians(incl), has_rings=rings)
            self.planets.append(p)

    def setup_lighting(self):
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_LIGHT1)

        # Sun light (main)
        glLightfv(GL_LIGHT0, GL_POSITION, (0, 0, 0, 1))
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (1.0, 0.95, 0.8, 1))
        glLightfv(GL_LIGHT0, GL_SPECULAR, (1.0, 0.9, 0.7, 1))
        glLightfv(GL_LIGHT0, GL_AMBIENT, (0.15, 0.15, 0.2, 1))

        # Fill light (ambient)
        glLightfv(GL_LIGHT1, GL_POSITION, (-10, 20, -10, 1))
        glLightfv(GL_LIGHT1, GL_DIFFUSE, (0.2, 0.2, 0.25, 1))
        glLightfv(GL_LIGHT1, GL_AMBIENT, (0.05, 0.05, 0.08, 1))

        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT, GL_AMBIENT_AND_DIFFUSE)
        glMaterialfv(GL_FRONT, GL_SPECULAR, (0.2, 0.2, 0.2, 1))
        glMaterialf(GL_FRONT, GL_SHININESS, 20)

    def setup_opengl(self):
        glClearColor(0.0, 0.0, 0.02, 1.0)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_CULL_FACE)
        glCullFace(GL_BACK)
        glShadeModel(GL_SMOOTH)

        glViewport(0, 0, SCREEN_W, SCREEN_H)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(self.camera.fov, SCREEN_W / SCREEN_H, NEAR, FAR)
        glMatrixMode(GL_MODELVIEW)

        self.setup_lighting()

        # Compile GL resources now that context is active
        self.sun_list = compile_sphere_display_list(3.0, (1, 0.85, 0.3))
        for p in self.planets:
            p.compile_gl()
        self._gl_compiled = True

    def project_3d_to_2d(self, world_pos):
        """Project a 3D world point to 2D screen coordinates."""
        modelview = glGetDoublev(GL_MODELVIEW_MATRIX)
        projection = glGetDoublev(GL_PROJECTION_MATRIX)
        viewport = glGetIntegerv(GL_VIEWPORT)
        win_x, win_y, win_z = gluProject(
            world_pos[0], world_pos[1], world_pos[2],
            modelview, projection, viewport)
        return (int(win_x), int(SCREEN_H - win_y - 1))

    def handle_events(self):
        now = time.time()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                elif event.key == pygame.K_o:
                    self.show_orbits = not self.show_orbits
                elif event.key == pygame.K_l:
                    self.show_labels = not self.show_labels
                elif event.key == pygame.K_r:
                    self.camera.reset()
                    self.focused_planet = None
                elif event.key == pygame.K_EQUALS or event.key == pygame.K_PLUS:
                    self.speed = min(10.0, self.speed * 1.5)
                elif event.key == pygame.K_MINUS:
                    self.speed = max(0.1, self.speed / 1.5)

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 4:  # scroll up
                    self.camera.zoom(2)
                elif event.button == 5:  # scroll down
                    self.camera.zoom(-2)
                elif event.button == 1:  # left click
                    # Double-click detection
                    click_pos = pygame.mouse.get_pos()
                    dt = now - self.last_click_time
                    dist = math.hypot(click_pos[0] - self.last_click_pos[0],
                                      click_pos[1] - self.last_click_pos[1])
                    if dt < 0.3 and dist < 10:
                        self.handle_double_click(click_pos)
                    self.last_click_time = now
                    self.last_click_pos = click_pos
                    self.camera.mouse_down = True
                    self.camera.mouse_button = 1
                    self.camera.last_mouse = pygame.mouse.get_pos()
                elif event.button == 3:  # right click
                    self.camera.mouse_down = True
                    self.camera.mouse_button = 3
                    self.camera.last_mouse = pygame.mouse.get_pos()

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button in (1, 3):
                    self.camera.mouse_down = False
                    self.camera.mouse_button = None

            elif event.type == pygame.MOUSEMOTION:
                if self.camera.mouse_down:
                    mx, my = event.pos
                    lx, ly = self.camera.last_mouse
                    dx, dy = mx - lx, my - ly
                    if self.camera.mouse_button == 1:
                        self.camera.rotate(dx, dy)
                    elif self.camera.mouse_button == 3:
                        self.camera.pan(dx, dy)
                    self.camera.last_mouse = event.pos

            elif event.type == pygame.VIDEORESIZE:
                pass  # Keep fixed size for simplicity

    def handle_double_click(self, pos):
        # Find planet nearest to click position
        mx, my = pos
        closest = None
        closest_dist = 50  # pixel threshold
        for p in self.planets:
            sx, sy = self.project_3d_to_2d(p.get_world_pos())
            d = math.hypot(sx - mx, sy - my)
            if d < closest_dist:
                closest_dist = d
                closest = p
        if closest:
            self.focused_planet = closest
            self.camera.look_at(closest.get_world_pos())

    def update(self, dt):
        if self.paused:
            return

        # Handle WASD camera movement
        keys = pygame.key.get_pressed()
        if keys[pygame.K_w]:
            self.camera.move_forward(1)
        if keys[pygame.K_s]:
            self.camera.move_forward(-1)
        if keys[pygame.K_a]:
            self.camera.move_right(-1)
        if keys[pygame.K_d]:
            self.camera.move_right(1)

        # Follow focused planet
        if self.focused_planet:
            pos = self.focused_planet.get_world_pos()
            self.camera.target = [
                self.camera.target[0] + (pos[0] - self.camera.target[0]) * 0.05,
                self.camera.target[1] + (pos[1] - self.camera.target[1]) * 0.05,
                self.camera.target[2] + (pos[2] - self.camera.target[2]) * 0.05,
            ]

        # Update planets
        for p in self.planets:
            p.update(dt, self.speed)

    def draw_hud(self):
        """Draw HUD text and minimap on top of the 3D scene."""

        # ── Info text ──
        lines = [
            f'Solar System Simulation',
            f'FPS: {self.clock.get_fps():.0f}',
            f'Zoom: {self.camera.distance:.1f}',
            f'Speed: {self.speed:.1f}x{" (PAUSED)" if self.paused else ""}',
        ]
        y = 10
        for line in lines:
            surf = self.font.render(line, True, (200, 200, 220))
            self.screen.blit(surf, (12, y))
            y += 20

        # ── Controls help ──
        controls = [
            'Drag LMB=Rotate  RMB=Pan  Scroll=Zoom',
            'WASD=Move  R=Reset  SPACE=Pause',
            'O=Orbits  L=Labels  +/-=Speed  ESC=Exit',
        ]
        y = SCREEN_H - 50
        for line in controls:
            surf = self.font.render(line, True, (120, 120, 140))
            self.screen.blit(surf, (12, y))
            y += 18

        # ── Planet labels (3D projected) ──
        if self.show_labels:
            for p in self.planets:
                sx, sy = self.project_3d_to_2d(p.get_world_pos())
                if 0 < sx < SCREEN_W and 0 < sy < SCREEN_H:
                    # Check if planet is in front of camera
                    cam_pos = self.camera.get_position()
                    w_pos = p.get_world_pos()
                    dx = w_pos[0] - cam_pos[0]
                    dy = w_pos[1] - cam_pos[1]
                    dz = w_pos[2] - cam_pos[2]
                    forward = self.camera.get_forward()
                    dot = dx * forward[0] + dy * forward[1] + dz * forward[2]
                    if dot > 0:
                        text = self.font.render(
                            f'{p.name}  ({self._get_fps_firing_rate(p):.1f}°)',
                            True, (220, 220, 240))
                        self.screen.blit(text, (sx - text.get_width() // 2,
                                                sy - text.get_height() - 8))

        # ── Focus indicator ──
        if self.focused_planet:
            p = self.focused_planet
            sx, sy = self.project_3d_to_2d(p.get_world_pos())
            pygame.draw.circle(self.screen, (255, 255, 100), (sx, sy), 20, 2)

        # ── Minimap ──
        self.draw_minimap()

    def _get_fps_firing_rate(self, planet):
        """Return orbital angle in degrees (for display)."""
        return math.degrees(planet.angle) % 360

    def draw_minimap(self):
        """Draw a small overview map in the top-right corner."""
        map_size = 160
        map_x = SCREEN_W - map_size - 15
        map_y = 15
        center = (map_x + map_size // 2, map_y + map_size // 2)
        scale = map_size / 110  # map_size / max_distance

        # Background
        surf = pygame.Surface((map_size, map_size), pygame.SRCALPHA)
        surf.fill((10, 10, 30, 180))

        # Draw orbits as circles
        for p in self.planets:
            r = int(p.distance * scale)
            if r > 0:
                pygame.draw.circle(surf, (40, 40, 60), (map_size // 2, map_size // 2), r, 1)

        # Sun
        pygame.draw.circle(surf, (255, 220, 50), (map_size // 2, map_size // 2), 4)

        # Planets
        for p in self.planets:
            px = int(map_size // 2 + p.x * scale)
            py = int(map_size // 2 + p.z * scale)
            c = tuple(int(v * 255) for v in p.color)
            is_focused = (p is self.focused_planet)
            r = 4 if is_focused else 2
            pygame.draw.circle(surf, c, (px, py), r)
            if is_focused:
                pygame.draw.circle(surf, (255, 255, 100), (px, py), r + 2, 1)

        self.screen.blit(surf, (map_x, map_y))

        # Minimap label
        label = self.font.render('Overview', True, (150, 150, 180))
        self.screen.blit(label, (map_x + map_size // 2 - label.get_width() // 2,
                                 map_y + map_size + 3))

    def render(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        # Camera
        self.camera.apply()

        # Stars
        self.stars.draw()

        # ─── Draw Sun (with glow) ───
        glPushMatrix()
        # Glow effect
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glColor4f(1.0, 0.7, 0.2, 0.08)
        # Big glow quad
        glow_size = 20
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(0, 0, 0)
        for i in range(33):
            ang = 2 * math.pi * i / 32
            glVertex3f(glow_size * math.cos(ang), glow_size * math.sin(ang), 0)
        glEnd()
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)

        # Sun body (self-illuminated)
        glDisable(GL_LIGHTING)
        glCallList(self.sun_list)
        glEnable(GL_LIGHTING)
        glPopMatrix()

        # ─── Draw Planets ───
        for p in self.planets:
            p.draw(self.show_orbits)

    def run(self):
        pygame.init()
        pygame.font.init()
        self.font = pygame.font.SysFont('Arial', 14)
        self.font_big = pygame.font.SysFont('Arial', 18)
        pygame.display.set_mode((SCREEN_W, SCREEN_H),
                                pygame.DOUBLEBUF | pygame.OPENGL)
        pygame.display.set_caption('Solar System Simulation')
        self.screen = pygame.display.get_surface()
        self.setup_opengl()

        # Initial camera position
        self.camera.theta = math.radians(-30)
        self.camera.phi = math.radians(20)

        last_time = time.time()

        while self.running:
            now = time.time()
            dt = min(now - last_time, 0.05)  # cap dt
            last_time = now

            self.handle_events()
            self.update(dt)

            self.render()

            # Switch to 2D for HUD
            glMatrixMode(GL_PROJECTION)
            glPushMatrix()
            glLoadIdentity()
            glOrtho(0, SCREEN_W, SCREEN_H, 0, -1, 1)
            glMatrixMode(GL_MODELVIEW)
            glPushMatrix()
            glLoadIdentity()
            glDisable(GL_DEPTH_TEST)
            glDisable(GL_LIGHTING)

            self.draw_hud()

            glEnable(GL_DEPTH_TEST)
            glEnable(GL_LIGHTING)
            glMatrixMode(GL_PROJECTION)
            glPopMatrix()
            glMatrixMode(GL_MODELVIEW)
            glPopMatrix()

            pygame.display.flip()
            self.clock.tick(60)

        pygame.quit()
        sys.exit()


# ─── Entry point ────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print('Starting Solar System Simulation...')
    print('Controls:')
    print('  Drag LMB = Rotate   Drag RMB = Pan   Scroll = Zoom')
    print('  WASD = Move   R = Reset   SPACE = Pause')
    print('  O = Orbits   L = Labels   +/- = Speed')
    print('  Double-click planet = Focus   ESC = Exit')
    sim = SolarSystem()
    sim.run()
