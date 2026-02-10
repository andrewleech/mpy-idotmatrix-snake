import urandom
from config import GRID_SIZE, UP, RIGHT, DOWN, LEFT, DIR_VECTORS


class SnakeGame:
    """Snake game state machine with wrap-around edges."""

    def __init__(self):
        self.body = []
        self._occupied = set()
        self.direction = RIGHT
        self.last_direction = RIGHT
        self.food = None
        self.score = 0
        self.game_over = False
        self.reset()

    def reset(self):
        """Reset game to initial state."""
        mid = GRID_SIZE // 2
        self.body = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self._occupied = set(self.body)
        self.direction = RIGHT
        self.last_direction = RIGHT
        self.score = 0
        self.game_over = False
        self._place_food()

    def set_direction(self, new_dir):
        """Set direction, preventing 180-degree reversal."""
        if (self.last_direction + 2) % 4 != new_dir:
            self.direction = new_dir

    def tick(self):
        """
        Advance game by one step.
        Returns (new_head, removed_tail, new_food_or_None).
        """
        if self.game_over:
            return None, None, None

        self.last_direction = self.direction
        dx, dy = DIR_VECTORS[self.direction]
        head_x, head_y = self.body[0]
        new_x = (head_x + dx) % GRID_SIZE
        new_y = (head_y + dy) % GRID_SIZE
        new_head = (new_x, new_y)

        # Check self-collision
        if new_head in self._occupied:
            self.game_over = True
            return None, None, None

        # Add new head
        self.body.insert(0, new_head)
        self._occupied.add(new_head)

        # Check food collision
        new_food = None
        if new_head == self.food:
            self.score += 1
            self._place_food()
            new_food = self.food
            removed_tail = None
        else:
            # Remove tail
            removed_tail = self.body.pop()
            self._occupied.remove(removed_tail)

        return new_head, removed_tail, new_food

    def _place_food(self):
        """Place food at random empty position."""
        if len(self._occupied) >= GRID_SIZE * GRID_SIZE:
            # Board full (player won!)
            self.food = None
            self.game_over = True
            return

        # Try random positions
        for _ in range(100):
            x = urandom.randint(0, GRID_SIZE - 1)
            y = urandom.randint(0, GRID_SIZE - 1)
            pos = (x, y)
            if pos not in self._occupied:
                self.food = pos
                return

        # Fallback: linear scan (rare)
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                pos = (x, y)
                if pos not in self._occupied:
                    self.food = pos
                    return
