import math
import pygame

# Инициализация графики
pygame.init()

# Реальное разрешение экрана смартфона Honor
screen_info = pygame.display.Info()
REAL_WIDTH = screen_info.current_w
REAL_HEIGHT = screen_info.current_h

screen = pygame.display.set_mode((REAL_WIDTH, REAL_HEIGHT), pygame.FULLSCREEN)

# Внутреннее разрешение для скорости работы
WIDTH, HEIGHT = 600, 360  
virtual_surface = pygame.Surface((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# Настройки игрока
player_x, player_y = 1.5, 1.5
player_angle = 0.0
player_h = 0.0  # Высота игрока (0.0 - первый этаж, 1.0 - второй этаж)
FOV = math.pi / 3
HALF_FOV = FOV / 2
NUM_RAYS = 60  
STEP_ANGLE = FOV / NUM_RAYS
MAX_DEPTH = 16  
SCALE = WIDTH // NUM_RAYS

shoot_anim = 0

# КАРТА ЛАБИРИНТА 16x16
# 1 — Красная стена, 0 — Пусто, E — Лифт (Синий), S — Лестница (Зеленая)
TEXT_MAP = [
    "1111111111111111",
    "1000100000000001",
    "1010101111101101",
    "1010001000100101",
    "1011111010110101",
    "1000000010010101",
    "1111111E11010101",  # 'E' - Лифт в центре
    "1000000001000101",
    "1011101101111101",
    "1010100100000001",
    "1010110111111101",
    "1000010000000101",
    "1111S11111100101",  # 'S' - Лестница внизу
    "1000000000100001",
    "1011111100111101",
    "1111111111111111"
]

MAP_SIZE = 16
MAP = []
for row in TEXT_MAP:
    line = []
    for char in row:
        if char == "1": line.append(1)  # Стена
        elif char == "E": line.append(2)  # Лифт
        elif char == "S": line.append(3)  # Лестница
        else: line.append(0)  # Пусто
    MAP.append(line)

# ЧЕТЫРЕ ИМПА (Два внизу, два наверху лабиринта)
IMPS = [
    {"x": 14.5, "y": 1.5, "color": (110, 38, 14), "hp": 3, "floor": 0.0},  
    {"x": 9.5, "y": 9.5, "color": (90, 30, 10), "hp": 3, "floor": 0.0},
    {"x": 13.5, "y": 13.5, "color": (140, 50, 20), "hp": 3, "floor":  1.0}, # На втором этаже
    {"x": 2.5, "y": 13.5, "color": (100, 40, 15), "hp": 3, "floor": 1.0}   # На втором этаже
]

# Лифтовой механизм
lift_active = False
lift_target = 0.0

# Зоны сенсорных кнопок
btn_up = pygame.Rect(110, HEIGHT - 140, 70, 60)
btn_down = pygame.Rect(110, HEIGHT - 70, 70, 60)
btn_left = pygame.Rect(30, HEIGHT - 100, 70, 60)
btn_right = pygame.Rect(190, HEIGHT - 100, 70, 60)
btn_shoot = pygame.Rect(WIDTH - 120, HEIGHT - 110, 90, 80)

move_forward = False
move_backward = False
turn_left = False
turn_right = False

running = True
while running:
    shoot_triggered = False

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            rx, ry = event.pos
            mx = int(rx * (WIDTH / REAL_WIDTH))
            my = int(ry * (HEIGHT / REAL_HEIGHT))
            
            if btn_up.collidepoint(mx, my):    move_forward = True
            if btn_down.collidepoint(mx, my):  move_backward = True
            if btn_left.collidepoint(mx, my):  turn_left = True
            if btn_right.collidepoint(mx, my): turn_right = True
            if btn_shoot.collidepoint(mx, my) and shoot_anim == 0:
                shoot_triggered = True
                
        elif event.type == pygame.MOUSEBUTTONUP:
            move_forward = False
            move_backward = False
            turn_left = False
            turn_right = False

    # Физика ходьбы с учетом лифтов и лестниц
    current_tile = MAP[int(player_y)][int(player_x)]
    
    # Работа ЛЕСТНИЦЫ (плавный подъем при движении по ней)
    if current_tile == 3:
        if move_forward and player_h < 1.0: player_h += 0.03
        if move_backward and player_h > 0.0: player_h -= 0.03

    # Работа ЛИФТА (активация при входе)
    if current_tile == 2 and not lift_active:
        lift_active = True
        lift_target = 1.0 if player_h < 0.5 else 0.0

    if lift_active:
        if player_h < lift_target:
            player_h += 0.02
            if player_h >= lift_target: player_h = lift_target; lift_active = False
        elif player_h > lift_target:
            player_h -= 0.02
            if player_h <= lift_target: player_h = lift_target; lift_active = False

    # Движение игрока
    if move_forward:
        nx = player_x + math.cos(player_angle) * 0.07
        ny = player_y + math.sin(player_angle) * 0.07
        if 0 <= int(nx) < MAP_SIZE and 0 <= int(ny) < MAP_SIZE and MAP[int(ny)][int(nx)] != 1:
            player_x, player_y = nx, ny
    if move_backward:
        nx = player_x - math.cos(player_angle) * 0.07
        ny = player_y - math.sin(player_angle) * 0.07
        if 0 <= int(nx) < MAP_SIZE and 0 <= int(ny) < MAP_SIZE and MAP[int(ny)][int(nx)] != 1:
            player_x, player_y = nx, ny
    if turn_left:   player_angle -= 0.06
    if turn_right:  player_angle += 0.06

    # Интеллект импов (преследуют только если вы на их этаже)
    for imp in IMPS:
        if imp["hp"] > 0 and abs(imp["floor"] - player_h) < 0.3:
            dx, dy = player_x - imp["x"], player_y - imp["y"]
            dist = math.sqrt(dx*dx + dy*dy)
            if 0.8 < dist < 7.0:
                nx = imp["x"] + (dx / dist) * 0.02
                ny = imp["y"] + (dy / dist) * 0.02
                if 0 <= int(nx) < MAP_SIZE and 0 <= int(ny) < MAP_SIZE and MAP[int(ny)][int(nx)] != 1:
                    imp["x"], imp["y"] = nx, ny

    # Стрельба
    if shoot_triggered:
        shoot_anim = 4
        for imp in IMPS:
            if imp["hp"] > 0 and abs(imp["floor"] - player_h) < 0.3:
                idx, idy = imp["x"] - player_x, imp["y"] - player_y
                idist = math.sqrt(idx*idx + idy*idy)
                i_ang = math.atan2(idy, idx) - player_angle
                if i_ang < -math.pi: i_ang += 2 * math.pi
                if i_ang > math.pi: i_ang -= 2 * math.pi
                if abs(i_ang) < 0.25 and idist < 7:
                    imp["hp"] -= 1

    # Графика: Потолок и Пол смещаются по вертикали в зависимости от высоты player_h
    horizon = HEIGHT // 2 + int(player_h * 60) # Линия горизонта двигается!
    virtual_surface.fill((15, 15, 15))
    pygame.draw.rect(virtual_surface, (35, 35, 35), (0, horizon, WIDTH, HEIGHT - horizon))

    depth_buffer = [MAX_DEPTH] * NUM_RAYS

    # 3D Рендеринг стен, лифтов и лестниц
    start_angle = player_angle - HALF_FOV
    for ray in range(NUM_RAYS):
        cur_angle = start_angle + ray * STEP_ANGLE
        sin_a = math.sin(cur_angle)
        cos_a = math.cos(cur_angle)

        for depth in range(1, int(MAX_DEPTH * 30)):
            d = depth / 30.0
            tx, ty = int(player_x + cos_a * d), int(player_y + sin_a * d)

            if 0 <= tx < MAP_SIZE and 0 <= ty < MAP_SIZE and MAP[ty][tx] > 0:
                tile_type = MAP[ty][tx]
                d *= math.cos(player_angle - cur_angle)
                depth_buffer[ray] = d
                
                # Высота объектов на экране
                wall_height = min(int(HEIGHT / (d + 0.001)), HEIGHT * 2)
                
                # Позиция стены по вертикали меняется от высоты игрока
                wall_y = horizon - wall_height // 2 - int(player_h * (HEIGHT / (d + 0.001)))
                
                # Расчет цвета (затухание)
                shadow = max(0, min(255, int(230 / (1 + d * d * 0.15))))
                
                if tile_type == 1:    wall_color = (shadow, 0, 0)          # Красная стена
                elif tile_type == 2:  wall_color = (0, 0, shadow)          # Синий ЛИФТ
                elif tile_type == 3:  wall_color = (0, shadow, 0)          # Зеленая ЛЕСТНИЦА

                pygame.draw.rect(virtual_surface, wall_color, (ray * SCALE, wall_y, SCALE, wall_height))
                break

    # Отрисовка Импов с учетом этажа
    for imp in IMPS:
        if imp["hp"] <= 0: continue
        # Проверяем, виден ли имп (на правильной ли он высоте относительно игрока)
        floor_diff = imp["floor"] - player_h
        
        dx, dy = imp["x"] - player_x, imp["y"] - player_y
        distance = math.sqrt(dx*dx + dy*dy)
        imp_angle = math.atan2(dy, dx) - player_angle
        if imp_angle < -math.pi: imp_angle += 2 * math.pi
        if imp_angle > math.pi: imp_angle -= 2 * math.pi

        if -HALF_FOV < imp_angle < HALF_FOV and distance > 0.2:
            screen_x = int((imp_angle + HALF_FOV) / FOV * WIDTH)
            imp_size = min(int(HEIGHT / distance), HEIGHT)
            
            # Корректируем высоту импа на экране в зависимости от этажа
            screen_y = horizon - imp_size // 2 + int(floor_diff * (HEIGHT / distance))
            
            ray_index = int((imp_angle + HALF_FOV) / FOV * NUM_RAYS)
            if 0 <= ray_index < NUM_RAYS and distance < depth_buffer[ray_index]:
                bw, bh = imp_size // 3, imp_size // 2
                pygame.draw.rect(virtual_surface, imp["color"], (screen_x - bw // 2, screen_y + imp_size // 4, bw, bh))
                hs = imp_size // 4
                pygame.draw.rect(virtual_surface, (80, 20, 5), (screen_x - hs // 2, screen_y + imp_size // 12, hs, hs))

    # Дробовик
    gx, gy = WIDTH // 2 - 25, HEIGHT - 100
    if shoot_anim > 0:
        pygame.draw.circle(virtual_surface, (255, 255, 200), (WIDTH // 2, HEIGHT // 2), 25)
        pygame.draw.rect(virtual_surface, (80, 80, 80), (gx, gy + 15, 50, 100))
        shoot_anim -= 1
    else:
        pygame.draw.rect(virtual_surface, (60, 60, 60), (gx, gy, 50, 100))

    # Интерфейс кнопок
    pygame.draw.rect(virtual_surface, (200, 200, 200), btn_up, 2)
    pygame.draw.rect(virtual_surface, (200, 200, 200), btn_down, 2)
    pygame.draw.rect(virtual_surface, (200, 200, 200), btn_left, 2)
    pygame.draw.rect(virtual_surface, (200, 200, 200), btn_right, 2)
    pygame.draw.rect(virtual_surface, (250, 40, 40), btn_shoot, 3)

    # Выводим на полный экран смартфона
    scaled_surface = pygame.transform.scale(virtual_surface, (REAL_WIDTH, REAL_HEIGHT))
    screen.blit(scaled_surface, (0, 0))

    pygame.display.flip()
    clock.tick(30)

pygame.quit()
