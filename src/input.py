from machine import Pin
import asyncio
try:
    from asyncpin import AsyncPinDb
    _HAS_ASYNCPIN = True
except ImportError:
    _HAS_ASYNCPIN = False
from config import PIN_UP, PIN_DOWN, PIN_LEFT, PIN_RIGHT, UP, DOWN, LEFT, RIGHT


async def _button_task(pin_db, direction, game):
    """Task that waits for button presses and updates game direction."""
    while True:
        await pin_db.wait_edge()
        if not game.game_over:
            game.set_direction(direction)


async def _software_button_task(event, direction, game):
    """Software-triggered button task for testing without hardware."""
    while True:
        await event.wait()
        event.clear()
        if not game.game_over:
            game.set_direction(direction)


def start_tasks(game, hardware=True):
    """
    Create and return button input tasks.
    Returns (list of 4 asyncio tasks, dict of software triggers or None).

    If hardware=False, returns software event triggers for testing.
    """
    pins = [
        (PIN_UP, UP),
        (PIN_DOWN, DOWN),
        (PIN_LEFT, LEFT),
        (PIN_RIGHT, RIGHT),
    ]

    tasks = []

    if hardware and _HAS_ASYNCPIN:
        # Hardware button mode
        for pin_num, direction in pins:
            pin = Pin(pin_num, Pin.IN, Pin.PULL_UP)
            pin_db = AsyncPinDb(pin, Pin.IRQ_FALLING, debounce_ms=10)
            task = asyncio.create_task(_button_task(pin_db, direction, game))
            tasks.append(task)
        return tasks, None
    else:
        # Software trigger mode for testing
        triggers = {}
        for pin_num, direction in pins:
            event = asyncio.Event()  # Use Event instead of ThreadSafeFlag
            task = asyncio.create_task(_software_button_task(event, direction, game))
            tasks.append(task)
            # Store trigger by direction name for easy access
            dir_names = {UP: 'up', DOWN: 'down', LEFT: 'left', RIGHT: 'right'}
            triggers[dir_names[direction]] = event
        return tasks, triggers
