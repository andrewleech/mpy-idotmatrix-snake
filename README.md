# mpy-idotmatrix-snake

Snake game for iDotMatrix 16x16 BLE LED displays, running on MicroPython.

## Hardware

- **Microcontroller**: Pyboard-D (STM32F767) or Raspberry Pi Pico W
- **Display**: iDotMatrix 16x16 BLE LED matrix
- **Input**: 2 buttons (relative left/right turn) or 4 buttons (absolute direction)

Buttons are active-low, connecting GPIO to GND with internal pull-ups enabled.

### Pin Assignments

| Mode | Pin | Function |
|------|-----|----------|
| 2-switch | GP1 | Turn left (CCW) |
| 2-switch | GP19 | Turn right (CW) |
| 4-switch | GP2 | Up |
| 4-switch | GP3 | Down |
| 4-switch | GP4 | Left |
| 4-switch | GP5 | Right |

## Dependencies

- [aioble](https://github.com/micropython/micropython-lib/tree/master/micropython/bluetooth/aioble) — MicroPython async BLE library
- [asyncpin](https://github.com/andrewleech/micropython-asyncpin) — async GPIO edge detection with debounce (optional, for hardware buttons)
- [aiorepl](https://github.com/micropython/micropython-lib/tree/master/micropython/aiorepl) — async REPL (optional, for interactive debugging)

Install aioble on-device:
```bash
mpremote connect <device> mip install aioble
```

## Usage

```bash
make picow-deploy    # Deploy to Pico W
make picow-run       # Run game

make pybd-deploy     # Deploy to Pyboard-D
make pybd-run        # Run game
```

On game over a red border is drawn. Press both buttons simultaneously to restart.

## Configuration

Edit `src/config.py` to change grid size, tick rate, input mode, brightness, and colors.

## License

MIT — see [LICENSE](LICENSE).
