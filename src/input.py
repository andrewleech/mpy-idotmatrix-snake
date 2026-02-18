from machine import Pin, UART
import asyncio
try:
    from asyncpin import AsyncPinDb
    _HAS_ASYNCPIN = True
except ImportError:
    _HAS_ASYNCPIN = False
from config import (PIN_UP, PIN_DOWN, PIN_LEFT, PIN_RIGHT,
                    PIN_TURN_LEFT, PIN_TURN_RIGHT,
                    INPUT_SWITCHES, UP, DOWN, LEFT, RIGHT)


async def _button_task(pin_db, direction, game):
    """Task that waits for button presses and updates game direction."""
    while True:
        await pin_db.wait_edge()
        if pin_db.pin.value() != 0:
            continue  # release bounce settled HIGH, ignore
        if not game.game_over:
            game.set_direction(direction)
        while pin_db.pin.value() == 0:
            await asyncio.sleep_ms(10)


async def _relative_turn_task(pin_db, turn_dir, game):
    """Task that waits for button presses and turns relative to current heading."""
    while True:
        await pin_db.wait_edge()
        if pin_db.pin.value() != 0:
            continue  # release bounce settled HIGH, ignore
        if not game.game_over:
            new_dir = (game.direction + turn_dir) % 4
            game.set_direction(new_dir)
        while pin_db.pin.value() == 0:
            await asyncio.sleep_ms(10)


async def _software_button_task(event, direction, game):
    """Software-triggered button task for testing without hardware."""
    while True:
        await event.wait()
        event.clear()
        if not game.game_over:
            game.set_direction(direction)


async def _software_relative_turn_task(event, turn_dir, game):
    """Software-triggered relative turn task for testing without hardware."""
    while True:
        await event.wait()
        event.clear()
        if not game.game_over:
            new_dir = (game.direction + turn_dir) % 4
            game.set_direction(new_dir)


async def wait_restart():
    """Wait for both buttons pressed simultaneously to restart."""
    if INPUT_SWITCHES == 2:
        left = Pin(PIN_TURN_LEFT, Pin.IN, Pin.PULL_UP)
        right = Pin(PIN_TURN_RIGHT, Pin.IN, Pin.PULL_UP)
        while not (left.value() == 0 and right.value() == 0):
            await asyncio.sleep_ms(20)
        while left.value() == 0 or right.value() == 0:
            await asyncio.sleep_ms(10)
    else:
        pins = [Pin(p, Pin.IN, Pin.PULL_UP) for p in (PIN_UP, PIN_DOWN, PIN_LEFT, PIN_RIGHT)]
        while sum(1 for p in pins if p.value() == 0) < 2:
            await asyncio.sleep_ms(20)
        while any(p.value() == 0 for p in pins):
            await asyncio.sleep_ms(10)


def start_tasks(game, hardware=True):
    """
    Create and return button input tasks.
    Returns (list of asyncio tasks, dict of software triggers or None).

    If hardware=False, returns software event triggers for testing.
    """
    tasks = []

    if INPUT_SWITCHES == 2:
        return _start_2switch(game, hardware, tasks)
    else:
        return _start_4switch(game, hardware, tasks)


def _start_2switch(game, hardware, tasks):
    # GP1 is claimed by UART0 at boot — release it
    UART(0).deinit()

    turns = [
        (PIN_TURN_LEFT, -1),   # CCW
        (PIN_TURN_RIGHT, +1),  # CW
    ]

    if hardware and _HAS_ASYNCPIN:
        for pin_num, turn_dir in turns:
            pin = Pin(pin_num, Pin.IN, Pin.PULL_UP)
            pin_db = AsyncPinDb(pin, Pin.IRQ_FALLING, debounce_ms=10)
            task = asyncio.create_task(_relative_turn_task(pin_db, turn_dir, game))
            tasks.append(task)
        return tasks, None
    else:
        triggers = {}
        names = {-1: 'left', +1: 'right'}
        for pin_num, turn_dir in turns:
            event = asyncio.Event()
            task = asyncio.create_task(
                _software_relative_turn_task(event, turn_dir, game))
            tasks.append(task)
            triggers[names[turn_dir]] = event
        return tasks, triggers


def _start_4switch(game, hardware, tasks):
    pins = [
        (PIN_UP, UP),
        (PIN_DOWN, DOWN),
        (PIN_LEFT, LEFT),
        (PIN_RIGHT, RIGHT),
    ]

    if hardware and _HAS_ASYNCPIN:
        for pin_num, direction in pins:
            pin = Pin(pin_num, Pin.IN, Pin.PULL_UP)
            pin_db = AsyncPinDb(pin, Pin.IRQ_FALLING, debounce_ms=10)
            task = asyncio.create_task(_button_task(pin_db, direction, game))
            tasks.append(task)
        return tasks, None
    else:
        triggers = {}
        for pin_num, direction in pins:
            event = asyncio.Event()
            task = asyncio.create_task(
                _software_button_task(event, direction, game))
            tasks.append(task)
            dir_names = {UP: 'up', DOWN: 'down', LEFT: 'left', RIGHT: 'right'}
            triggers[dir_names[direction]] = event
        return tasks, triggers
