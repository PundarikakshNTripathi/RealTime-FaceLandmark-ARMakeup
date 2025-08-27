from dataclasses import dataclass
from typing import Tuple

@dataclass
class Style:
    """
    Defines a single makeup style with its BGR colors and opacity values
    for different facial regions.
    """
    name: str
    lipstick_bgr: Tuple[int, int, int]; lipstick_alpha: float
    eyeshadow_bgr: Tuple[int, int, int]; eyeshadow_alpha: float
    brow_bgr: Tuple[int, int, int]; brow_alpha: float
    blush_bgr: Tuple[int, int, int]; blush_alpha: float
    forehead_bgr: Tuple[int, int, int]; forehead_alpha: float

# Predefined looks (BGR colors + transparency levels)
STYLES = [
    Style("natural", (90,30,150),0.35, (120,90,160),0.18, (40,40,40),0.25, (120,80,180),0.18, (160,180,200),0.10),
    Style("glam", (20,20,220),0.55, (180,120,80),0.28, (20,20,20),0.40, (100,60,200),0.26, (180,200,240),0.14),
    Style("party", (0,50,255),0.65, (255,120,0),0.35, (0,0,0),0.50, (180,60,255),0.30, (200,220,255),0.16),
]