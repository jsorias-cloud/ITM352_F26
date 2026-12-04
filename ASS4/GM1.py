from pathlib import Path

import pygame

pygame.init()

# Screen
WIDTH = 800
HEIGHT = 300
GROUND_Y = 200
PLAYER_SIZE = 60
JUMPS_PER_ROUND = 4
JUMP_INTERVAL_MS = 1000
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("T-Rex Runner")

# Keep the photo beside this script so the game works from any working directory.
player_image_path = Path(__file__).with_name("my_photo.png")
if not player_image_path.is_file():
    raise FileNotFoundError(
        f"Player photo not found: {player_image_path}. "
        "Put your photo in the Ass4 folder and name it my_photo.png."
    )
player_img = pygame.image.load(str(player_image_path)).convert_alpha()
player_img = pygame.transform.scale(player_img, (PLAYER_SIZE, PLAYER_SIZE))

# Player position
x = 100
y = GROUND_Y
ground_y = GROUND_Y

# Jump variables
jumping = False
velocity_y = 0
gravity = 1

# Automatically repeat rounds of 4 jumps.
jump_count = 0

clock = pygame.time.Clock()
running = True
next_jump_time = pygame.time.get_ticks() + JUMP_INTERVAL_MS

while running:
    clock.tick(60)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    now = pygame.time.get_ticks()
    if not jumping and now >= next_jump_time:
        if jump_count == JUMPS_PER_ROUND:
            jump_count = 0
        jumping = True
        velocity_y = -15
        jump_count += 1

    # Jump physics
    if jumping:
        y += velocity_y
        velocity_y += gravity

        if y >= ground_y:
            y = ground_y
            jumping = False
            next_jump_time = now + JUMP_INTERVAL_MS

    # Draw screen
    screen.fill((255, 255, 255))

    # Ground
    pygame.draw.line(
        screen,
        (0, 0, 0),
        (0, GROUND_Y + PLAYER_SIZE),
        (WIDTH, GROUND_Y + PLAYER_SIZE),
        3,
    )

    # Player
    screen.blit(player_img, (x, y))

    pygame.display.flip()

pygame.quit()