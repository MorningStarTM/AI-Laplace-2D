"""First screen: a grid of map thumbnails to click and start a race."""
import pygame

from .maps_registry import list_maps

CARD_W, CARD_H = 260, 170
GAP_X, GAP_Y = 40, 70
COLS = 4

BG_COLOR = (24, 26, 32)
CARD_BG = (18, 18, 22)
BORDER = (90, 90, 100)
BORDER_HOVER = (90, 200, 255)
TEXT = (230, 230, 230)


def run_menu(screen):
    maps = list_maps()
    if not maps:
        raise RuntimeError(
            "No maps found in racer2d/maps/. Run `racer2d-generate-maps` (or "
            "`python -m racer2d.tools.generate_maps`) first."
        )

    thumbs = [
        pygame.transform.smoothscale(
            pygame.image.load(m["thumbnail"]).convert(), (CARD_W, CARD_H)
        )
        for m in maps
    ]

    font = pygame.font.SysFont(None, 26)
    title_font = pygame.font.SysFont(None, 48)
    hint_font = pygame.font.SysFont(None, 22)

    width, height = screen.get_size()
    n_cols = min(COLS, len(maps))
    row_w = n_cols * CARD_W + (n_cols - 1) * GAP_X
    start_x = (width - row_w) // 2
    start_y = 150

    rects = []
    for i in range(len(maps)):
        col = i % n_cols
        row = i // n_cols
        x = start_x + col * (CARD_W + GAP_X)
        y = start_y + row * (CARD_H + GAP_Y)
        rects.append(pygame.Rect(x, y, CARD_W, CARD_H))

    clock = pygame.time.Clock()
    while True:
        clock.tick(60)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return None
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, m in zip(rects, maps):
                    if rect.collidepoint(event.pos):
                        return m["id"]

        screen.fill(BG_COLOR)
        title = title_font.render("Choose a Track", True, TEXT)
        screen.blit(title, (width // 2 - title.get_width() // 2, 50))
        hint = hint_font.render("Click a map to drive - Esc to quit", True, (160, 160, 170))
        screen.blit(hint, (width // 2 - hint.get_width() // 2, 105))

        mouse_pos = pygame.mouse.get_pos()
        for rect, m, thumb in zip(rects, maps, thumbs):
            hovered = rect.collidepoint(mouse_pos)
            pygame.draw.rect(screen, CARD_BG, rect)
            screen.blit(thumb, (rect.x, rect.y))
            pygame.draw.rect(screen, BORDER_HOVER if hovered else BORDER, rect, 3)
            label = font.render(m["name"], True, TEXT)
            screen.blit(label, (rect.centerx - label.get_width() // 2, rect.bottom + 8))

        pygame.display.flip()
