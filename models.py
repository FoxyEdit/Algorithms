from dataclasses import dataclass
from config import COLORS

@dataclass
class Node:
    idx: int
    x: float
    y: float
    color: str = COLORS.BLUE_GREY_200
