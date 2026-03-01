import flet as ft

# Алиасы
COLORS = getattr(ft, "colors", None) or getattr(ft, "Colors", None)
ICONS  = getattr(ft, "icons", None)  or getattr(ft, "Icons", None)

# Параметры отображения узлов
NODE_DIAM = 26
NODE_RADIUS = NODE_DIAM / 2
