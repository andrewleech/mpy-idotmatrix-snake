# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Snake game for iDotMatrix 16x16 BLE LED displays, running on MicroPython microcontrollers (Pyboard-D, Pico W). Uses aioble for BLE communication and asyncio for concurrent game loop + input handling.

## Build / Deploy / Run

```bash
make picow-deploy        # Deploy all source files to Pico W
make picow-run           # Run game on Pico W via mpremote
make pybd-deploy         # Deploy to Pyboard-D
make pybd-run            # Run on Pyboard-D
make reset               # Hard reset default device
make picow-reset         # Hard reset Pico W
DEVICE=/dev/... make run # Override device path
```

All mpremote commands use `resume` to avoid resetting a running asyncio event loop.

## Architecture

```
input.py (GPIO/software buttons)
    → game.SnakeGame.set_direction()

main.game_loop() — ticks every TICK_MS (250ms)
    → game.tick() returns deltas: (new_head, removed_tail, new_food)
    → display.set_pixel() updates local framebuffer
    → ble.set_pixel() sends pixel commands over BLE

main.main() — manages BLE connection, game restart loop
```

**Modules:**
- `config.py` — constants: grid size, tick rate, pin assignments, colors, direction vectors
- `game.py` — `SnakeGame` state machine: tick-based movement, wrap-around edges, self-collision, food placement, direction anti-reversal
- `display.py` — 16x16 RGB framebuffer with dirty pixel tracking
- `ble.py` — aioble connection (direct MAC), iDotMatrix command protocol (init, pixel, fill, brightness)
- `input.py` — hardware button tasks (AsyncPinDb debounce + release-wait) and software event triggers; 2-switch relative turn and 4-switch absolute direction modes
- `main.py` — entry point, game loop, restart-on-game-over logic

**Key data flow:** Game loop flushes BLE writes in deterministic order (draw head, recolor old head, draw food, erase tail). All writes use `response=True` for flow control — `response=False` causes dropped pixels and `EALREADY` errors.

## iDotMatrix BLE Protocol

- Init command `[3, 0, 1]` MUST be sent before any other commands
- Write characteristic UUID 0xfa02 in service UUID 0x00fa
- Fill screen processes asynchronously on the display — wait 1000ms before pixel commands
- Pre-allocated mutable `bytearray` command buffers must be copied via `bytes()` before `char.write()` (BLE stack holds references)

## Input Modes

- **2-switch** (`INPUT_SWITCHES=2`): GP1 (turn left/CCW), GP19 (turn right/CW). Requires `UART(0).deinit()` to free GP1. Direction computed as `(current + delta) % 4`
- **4-switch** (`INPUT_SWITCHES=4`): GP2-GP5 for UP/DOWN/LEFT/RIGHT
- Both modes: active-low with internal pull-up, 10ms debounce, release-wait after each edge to prevent double-turn from bounce
- Software mode: `asyncio.Event` triggers for REPL testing without hardware

## BLE Stack Differences

- **Pyboard-D (NimBLE)**: aioble works reliably, direct MAC connect, clean error recovery
- **Pico W (Zephyr)**: aioble scan needs explicit `interval_us`/`window_us` parameters; killing mpremote during BLE ops can lock up the device entirely (recover with USB power cycle)

## Testing

```bash
make test-ble-lowlevel       # Low-level Zephyr BLE GATT test
make test-aioble-scan        # aioble scan parameter test
make test-aioble-connect     # aioble vs low-level connect comparison
```

Tests are in `tests/` and run on-device via mpremote.
