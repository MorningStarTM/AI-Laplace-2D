"""Entry point: python -m game"""
import pygame

from .menu import run_menu
from .play import run_race, WIDTH, HEIGHT


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("AI-Laplace-2D Racing")

    while True:
        map_id = run_menu(screen)
        if map_id is None:
            break
        run_race(screen, map_id)

    pygame.quit()


if __name__ == "__main__":
    main()
