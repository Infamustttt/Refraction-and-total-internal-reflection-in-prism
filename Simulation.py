import pygame
import math

pygame.init()
screen = pygame.display.set_mode((1280, 860))
clock = pygame.time.Clock()
font = pygame.font.SysFont("consolas", 26)
bigfont = pygame.font.SysFont("segoeui", 38, bold=True)

size = 300
px, py = 440, 680
vertices = [(px, py), (px + size, py), (px, py - size)]
edges = [(vertices[0], vertices[1]), (vertices[1], vertices[2]), (vertices[2], vertices[0])]

laser_pos = [980, 260]
target_pos = [620, 460]
dragging_laser = dragging_target = slider_dragging = False

n_min, n_max = 1.30, 2.00
n_glass = 1.52

def dot(a, b): return a[0]*b[0] + a[1]*b[1]
def sub(a, b): return (a[0]-b[0], a[1]-b[1])
def add(a, b): return (a[0]+b[0], a[1]+b[1])
def scale(k, v): return (k*v[0], k*v[1])
def norm(v):
    m = math.hypot(*v)
    return (v[0]/m, v[1]/m) if m > 1e-8 else v

hit_log = []

def refract_vector(incident, normal, n1, n2):
    """Just Snells law and math"""

    cos_i = -dot(incident, normal)
    
    if cos_i < 0:
        # Internal hit
        normal = scale(-1, normal)
        cos_i = -cos_i
        n1, n2 = n2, n1
    
    eta = n1 / n2
    k = 1.0 - eta * eta * (1.0 - cos_i * cos_i)
    
    if k < 0:
        return None  # Total internal reflection
    
    # Refracted direction
    refracted = add(scale(eta, incident), scale(eta * cos_i - math.sqrt(k), normal))
    return norm(refracted)

def cast_ray(start, direction, inside=False, depth=0):
    global hit_log
    if depth == 0:
        hit_log = []
    if depth > 20:
        return []
    
    direction = norm(direction)
    best_t = float('inf')
    hit_pos = hit_normal = hit_edge_idx = None
    
    for idx, (a, b) in enumerate(edges):
        edge_vec = sub(b, a)
        normal = norm((-edge_vec[1], edge_vec[0]))  # outward normal
        denom = dot(direction, normal)
        if abs(denom) < 1e-8: continue
        t = dot(sub(a, start), normal) / denom
        if t < 0.01: continue 
        candidate = add(start, scale(t, direction))
        proj = dot(sub(candidate, a), edge_vec) / dot(edge_vec, edge_vec)
        if 0 <= proj <= 1 and t < best_t:
            best_t = t
            hit_pos = candidate
            hit_normal = normal
            hit_edge_idx = idx
    
    if not hit_pos:
        return [(start, add(start, scale(3000, direction)))]
    
    segments = [(start, hit_pos)]
    
    # Determine refractive indices
    n1 = n_glass if inside else 1.0
    n2 = 1.0 if inside else n_glass
    
    refract_normal = scale(-1, hit_normal) if inside else hit_normal
    
    # Calculate angle for display
    cos_i = abs(dot(direction, refract_normal))
    cos_i = max(-1.0, min(1.0, cos_i))
    i_angle_display = math.degrees(math.acos(cos_i))
    surface_angle = 90.0 - i_angle_display
    
    surface_names = ["Bottom face", "Hypotenuse", "Left face"]
    surface = surface_names[hit_edge_idx]
    internal_reflections = sum(1 for e in hit_log if e[2] == "TIR")
    
    force_exit = inside and internal_reflections >= 6
    
    # Try refraction
    refracted_dir = refract_vector(direction, refract_normal, n1, n2) if not force_exit else None
    
    if refracted_dir is None:
        # Total internal reflection
        refl = sub(direction, scale(2 * dot(direction, refract_normal), refract_normal))
        segments += cast_ray(add(hit_pos, scale(0.5, refl)), refl, inside, depth + 1)
        mark = " - TIR"
        code = "TIR"
    else:
        # Refraction
        segments += cast_ray(add(hit_pos, scale(0.5, refracted_dir)), refracted_dir, not inside, depth + 1)
        mark = " -FORCED EXIT" if force_exit else ""
        code = "FORCED" if force_exit else "REFRACT"
    
    hit_log.append((round(i_angle_display, 1), round(surface_angle, 1), code, surface + mark))
    return segments

# Rendering Main Game 
running = True
while running:
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            mx, my = e.pos
            if math.hypot(mx - laser_pos[0], my - laser_pos[1]) < 25: dragging_laser = True
            elif math.hypot(mx - target_pos[0], my - target_pos[1]) < 22: dragging_target = True
            elif 950 <= mx <= 1250 and 140 <= my <= 200: slider_dragging = True
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            dragging_laser = dragging_target = slider_dragging = False
        elif e.type == pygame.MOUSEMOTION:
            if dragging_laser: laser_pos[:] = e.pos
            if dragging_target: target_pos[:] = e.pos
            if slider_dragging:
                mx = e.pos[0]
                n_glass = max(n_min, min(n_max, n_min + (mx - 950) / 300 * (n_max - n_min)))
                n_glass = round(n_glass, 2)

    direction = sub(target_pos, laser_pos)

    screen.fill((0, 0, 0))
    
    pygame.draw.polygon(screen, (255, 255, 255), vertices)
    pygame.draw.polygon(screen, (200, 200, 200), vertices, 9)

    rays = cast_ray(tuple(laser_pos), direction)
    for a, b in rays:
        pygame.draw.line(screen, (255, 80, 80), a, b, 8)

    pygame.draw.circle(screen, (255, 255, 255), laser_pos, 25)
    pygame.draw.circle(screen, (180, 180, 180), laser_pos, 25, 7)
    pygame.draw.circle(screen, (255, 255, 255), target_pos, 22)
    pygame.draw.circle(screen, (100, 100, 100), target_pos, 22, 6)

    pygame.draw.rect(screen, (30, 30, 30), (950, 140, 300, 60), border_radius=30)
    pygame.draw.rect(screen, (255, 255, 255), (950, 140, 300, 60), 7, border_radius=30)
    slider_x = 950 + int(300 * (n_glass - n_min) / (n_max - n_min))
    pygame.draw.circle(screen, (255, 255, 255), (slider_x, 170), 30)

    crit = math.degrees(math.asin(1 / n_glass)) if n_glass > 1 else 0
    screen.blit(bigfont.render("TIR in Right Angled Prism", True, (255, 255, 255)), (40, 70))
    screen.blit(bigfont.render(f"n = {n_glass:.2f}", True, (255, 255, 255)), (1000, 210))
    screen.blit(bigfont.render(f"Critical angle = {crit:.1f}°", True, (255, 255, 255)), (905, 250))
    screen.blit(bigfont.render("Hit Log", True, (255, 255, 255)), (80, 140))

    for i, (i_ang, surf_ang, code, text) in enumerate(hit_log):
        if i >= 20: break
        color = (255, 100, 100) if code == "TIR" else ((255, 220, 120) if code == "FORCED" else (220, 220, 220))
        txt = font.render(f"{i+1:2}. i = {i_ang:5.1f}° (normal) | {surf_ang:4.1f}° (surface) → {text}", True, color)
        screen.blit(txt, (60, 210 + i*34))

    screen.blit(font.render("Red = laser · White = aim · Drag slider = change n", True, (200, 200, 200)), (40, 810))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
