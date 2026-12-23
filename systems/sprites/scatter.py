"""Temporary stand-in until the drawn scatter arrives."""
import pygame
from systems.sprites.pixel_art import cached
from systems.sprites.paint import Picture, speckle, tones, limb, light, dome, rng
from systems.sprites.ground import MEADOW, STRAW, SLAB
SCATTER = {"tuft": 6, "dry_tuft": 4, "weed": 3, "flower": 4, "pebble": 4, "stone": 3, "leaf_litter": 3}
@cached
def scatter(kind: str, variant: int) -> pygame.Surface:
    d = rng(kind, variant); p = Picture(14, 12)
    if kind in ("tuft", "dry_tuft", "weed", "flower"):
        for i in range(6):
            x = 4 + d.random() * 6; h = 4 + d.random() * 6
            f = limb(p.shape, [(x, 12, .9), (x + (x - 7) * .5, 12 - h, .5)])
            p.paint(f > .1, tones(.35 + .5 * d.random(), MEADOW if kind != "dry_tuft" else STRAW, shape=p.shape))
        if kind == "flower": p.paint(dome(p.shape, 7, 3, 1.6, 1.6) > 0, (210, 80, 60))
    else:
        h = dome(p.shape, 7, 8, 3 + variant, 2.5, 3); p.paint(h > .3, tones(light(h), SLAB))
    return p.surface()
