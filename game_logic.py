from pygame.sprite import Sprite
from pygame import Rect
import pygame as pg
from constants import *
from pygame.font import Font


def load_image(fullname, colorkey=None, scale=1):
    background = pg.image.load(sprite_mappings[FLOOR])
    image = pg.image.load(fullname)

    image = image.convert_alpha()

    size = image.get_size()
    size = (size[0] * scale, size[1] * scale)
    image = pg.transform.scale(image, size)

    if colorkey is not None:
        if colorkey == -1:
            colorkey = image.get_at((0, 0))
        image.set_colorkey(colorkey, pg.RLEACCEL)

    background.blit(image, (0, 0))

    return background, background.get_rect()


class Tile(Sprite):
    def __init__(self, x, y, kind):
        Sprite.__init__(self)
        self.kind = kind
        self.image, _ = load_image(sprite_mappings[kind])
        self.rect = Rect((x, y), (32, 32))
        self.update()

    def update(self):
        return

    def change_kind(self, kind):
        self.kind = kind
        self.image, _ = load_image(sprite_mappings[kind])
        self.update()


class NumberTile(Sprite):
    def __init__(self, x, y, number, font: Font) -> None:
        Sprite.__init__(self)
        tilesize = 32
        self.font = font
        self.number = number
        self.image = pg.Surface((tilesize, tilesize))
        self.image.fill("#808080")
        text = str(number)
        number = font.render(text, True, pg.Color("black"))
        width, height = font.size(text)
        self.image.blit(
            number, (tilesize // 2 - width // 2, tilesize // 2 - height // 2)
        )
        self.rect = Rect((x, y), (32, 32))

    def update(self):
        return
