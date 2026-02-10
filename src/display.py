from config import GRID_SIZE


class Display:
    """Framebuffer with dirty-pixel tracking for efficient BLE updates."""

    def __init__(self):
        self._fb = bytearray(GRID_SIZE * GRID_SIZE * 3)
        self._dirty = set()
        self._full_clear = False

    def set_pixel(self, x, y, r, g, b):
        """Set pixel color, mark dirty only if changed."""
        idx = (y * GRID_SIZE + x) * 3
        if self._fb[idx] != r or self._fb[idx + 1] != g or self._fb[idx + 2] != b:
            self._fb[idx] = r
            self._fb[idx + 1] = g
            self._fb[idx + 2] = b
            self._dirty.add((x, y))

    def get_pixel(self, x, y):
        """Get current pixel color."""
        idx = (y * GRID_SIZE + x) * 3
        return (self._fb[idx], self._fb[idx + 1], self._fb[idx + 2])

    def get_dirty(self):
        """Return and clear dirty pixel set."""
        dirty = self._dirty
        self._dirty = set()
        return dirty

    def has_full_clear(self):
        """Check if full clear flag is set."""
        flag = self._full_clear
        self._full_clear = False
        return flag

    def mark_full_clear(self):
        """Mark that entire screen should be cleared via fill command."""
        self._full_clear = True
        self._dirty.clear()
