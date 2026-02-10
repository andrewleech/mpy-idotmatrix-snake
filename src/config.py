from micropython import const

GRID_SIZE = const(16)
TICK_MS = const(250)

PIN_UP = const(2)
PIN_DOWN = const(3)
PIN_LEFT = const(4)
PIN_RIGHT = const(5)

BRIGHTNESS = const(100)

# Direction constants
UP = const(0)
RIGHT = const(1)
DOWN = const(2)
LEFT = const(3)

# (dx, dy) for each direction
DIR_VECTORS = ((0, -1), (1, 0), (0, 1), (-1, 0))

# Colors (r, g, b)
COLOR_BG = (0, 0, 0)
COLOR_SNAKE = (0, 200, 0)
COLOR_HEAD = (0, 255, 60)
COLOR_FOOD = (255, 0, 0)
