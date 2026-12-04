from pathlib import Path

import pygame

WIDTH = 800
HEIGHT = 300
GROUND_Y = 200
PLAYER_SIZE = 60
PLAYER_X = 100
JUMP_VELOCITY = -15
GRAVITY = 1
OBSTACLE_SPEED = 4
OBSTACLE_START_X = 500
OBSTACLE_SPACING = 300
NEW_OBSTACLE_SPACING_1 = 100
NEW_OBSTACLE_SPACING_2 = 300
OBSTACLE_SIZES = [
    (26, 42),
    (34, 52),
    (44, 34),
    (28, 48),
    (32, 40),
    (24, 50),
]
OBSTACLE_COLORS = [
    (245, 80, 140),
    (145, 85, 220),
    (40, 175, 200),
    (245, 165, 45),
    (80, 185, 110),
    (230, 90, 90),
]
OBSTACLE_SPACINGS = [
    OBSTACLE_SPACING,
    OBSTACLE_SPACING,
    OBSTACLE_SPACING,
    NEW_OBSTACLE_SPACING_1,
    NEW_OBSTACLE_SPACING_2,
    OBSTACLE_SPACING,
]

player_image_path = Path(__file__).with_name("my_photo.png")
if not player_image_path.is_file():
    raise FileNotFoundError(
        f"Player photo not found: {player_image_path}. "
        "Put your photo in the Ass4 folder and name it my_photo.png."
    )

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("K-pop Runner")

player_img = pygame.image.load(str(player_image_path)).convert_alpha()
player_img = pygame.transform.scale(player_img, (PLAYER_SIZE, PLAYER_SIZE))


def create_obstacles():
    obstacles = []
    obstacle_x = OBSTACLE_START_X
    for index, (width, height) in enumerate(OBSTACLE_SIZES):
        obstacles.append(
            pygame.Rect(
                obstacle_x,
                GROUND_Y + PLAYER_SIZE - height,
                width,
                height,
            )
        )
        obstacle_x += OBSTACLE_SPACINGS[index]
    return obstacles


x = PLAYER_X
y = GROUND_Y
velocity_y = 0
jumping = False
game_over = False
obstacles = create_obstacles()

clock = pygame.time.Clock()
title_font = pygame.font.Font(None, 36)
message_font = pygame.font.Font(None, 42)
title = title_font.render("K-pop Runner  |  SPACE to jump", True, (40, 40, 55))

running = True
while running:
    clock.tick(60)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE and not jumping and not game_over:
                jumping = True
                velocity_y = JUMP_VELOCITY
            elif event.key == pygame.K_r and game_over:
                y = GROUND_Y
                velocity_y = 0
                jumping = False
                game_over = False
                obstacles = create_obstacles()

    if not game_over:
        if jumping:
            y += velocity_y
            velocity_y += GRAVITY

            if y >= GROUND_Y:
                y = GROUND_Y
                velocity_y = 0
                jumping = False

        for obstacle in obstacles:
            obstacle.x -= OBSTACLE_SPEED

        for index, obstacle in enumerate(obstacles):
            if obstacle.right < 0:
                previous = obstacles[index - 1]
                obstacle.left = previous.left + OBSTACLE_SPACINGS[index - 1]

        player_rect = pygame.Rect(x + 15, y + 15, PLAYER_SIZE - 30, PLAYER_SIZE - 15)
        if any(player_rect.colliderect(obstacle) for obstacle in obstacles):
            game_over = True

    screen.fill((250, 248, 255))
    screen.blit(title, (20, 15))

    pygame.draw.line(
        screen,
        (45, 45, 55),
        (0, GROUND_Y + PLAYER_SIZE),
        (WIDTH, GROUND_Y + PLAYER_SIZE),
        3,
    )

    for obstacle, color in zip(obstacles, OBSTACLE_COLORS):
        pygame.draw.rect(screen, color, obstacle, border_radius=5)

    screen.blit(player_img, (x, y))

    if game_over:
        message = message_font.render("Game over! Press R to restart", True, (180, 35, 90))
        screen.blit(message, message.get_rect(center=(WIDTH // 2, HEIGHT // 2)))

    pygame.display.flip()

pygame.quit()