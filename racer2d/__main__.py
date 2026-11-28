"""Entry point: python -m racer2d (or the `racer2d-play` console script)"""
import pygame

from .menu import run_menu
from .play import run_race, WIDTH, HEIGHT


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Racer2D")

    while True:
        map_id = run_menu(screen)
        if map_id is None:
            break
        run_race(screen, map_id)

    pygame.quit()


if __name__ == "__main__":
    main()
