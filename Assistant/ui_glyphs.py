"""Font Awesome SVG-derived masks, tinted locally; no icon font or network."""
from functools import lru_cache
from PIL import Image
from suite_storage import ASSETS

@lru_cache(maxsize=32)
def mask(name):
    with Image.open(ASSETS/'ui_icons'/f'{name}.png') as im:return im.convert('RGBA').getchannel('A')

@lru_cache(maxsize=256)
def tinted(name,color):
    alpha=mask(name);im=Image.new('RGBA',alpha.size,color);im.putalpha(alpha);return im
