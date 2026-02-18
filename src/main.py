import asyncio
from config import TICK_MS, BRIGHTNESS, INPUT_SWITCHES, COLOR_BG, COLOR_SNAKE, COLOR_HEAD, COLOR_FOOD, GRID_SIZE
from display import Display
from game import SnakeGame
from input import start_tasks, wait_restart
import ble

try:
    import aiorepl
    _HAS_AIOREPL = True
except ImportError:
    _HAS_AIOREPL = False

# Global references for REPL access
game_instance = None
display_instance = None
button_triggers = None


async def game_loop(char, game, display):
    """Main game loop: tick, update display, flush to BLE."""
    while not game.game_over:
        await asyncio.sleep_ms(TICK_MS)

        new_head, removed_tail, new_food = game.tick()

        if game.game_over:
            break

        # Update display framebuffer
        if new_head:
            display.set_pixel(new_head[0], new_head[1], *COLOR_HEAD)
            if len(game.body) > 1:
                old_head = game.body[1]
                display.set_pixel(old_head[0], old_head[1], *COLOR_SNAKE)

        if removed_tail:
            display.set_pixel(removed_tail[0], removed_tail[1], *COLOR_BG)

        if new_food:
            display.set_pixel(new_food[0], new_food[1], *COLOR_FOOD)

        # Flush to BLE in deterministic order: draw first, erase last
        # response=True on each write provides flow control; no extra delays needed
        display.get_dirty()  # clear dirty set, we control order manually
        if new_head:
            await ble.set_pixel(char, new_head[0], new_head[1], *COLOR_HEAD)
            if len(game.body) > 1:
                ox, oy = game.body[1]
                await ble.set_pixel(char, ox, oy, *COLOR_SNAKE)
        if new_food:
            await ble.set_pixel(char, new_food[0], new_food[1], *COLOR_FOOD)
        if removed_tail:
            await ble.set_pixel(char, removed_tail[0], removed_tail[1], *COLOR_BG)

    # Draw red border on game over
    for i in range(GRID_SIZE):
        for x, y in ((i, 0), (i, GRID_SIZE - 1), (0, i), (GRID_SIZE - 1, i)):
            await ble.set_pixel(char, x, y, 255, 0, 0)
            await asyncio.sleep_ms(30)

    print(f"Game Over! Score: {game.score}")


async def main(hardware_buttons=True):
    """Entry point: connect, initialize, run game.

    Args:
        hardware_buttons: If True, use real GPIO buttons. If False, use software triggers.
    """
    global game_instance, display_instance, button_triggers

    try:
        # Connect to iDotMatrix
        conn, char = await ble.find_and_connect(timeout_ms=10000)

        # Initialize display - MUST send init command first!
        await ble.init_display(char)
        await asyncio.sleep_ms(500)
        await ble.screen_on(char)
        await asyncio.sleep_ms(100)
        await ble.set_brightness(char, BRIGHTNESS)
        await asyncio.sleep_ms(100)
        await ble.fill_screen(char, *COLOR_BG)
        await asyncio.sleep_ms(1000)

        print("Display initialized")

        while True:
            # Initialize game
            game = SnakeGame()
            display = Display()

            # Store globals for REPL access
            game_instance = game
            display_instance = display

            # Draw initial state
            for x, y in game.body:
                display.set_pixel(x, y, *COLOR_SNAKE)
            if game.body:
                display.set_pixel(game.body[0][0], game.body[0][1], *COLOR_HEAD)
            if game.food:
                display.set_pixel(game.food[0], game.food[1], *COLOR_FOOD)

            # Flush initial state with pacing
            dirty = display.get_dirty()
            for x, y in dirty:
                r, g, b = display.get_pixel(x, y)
                await ble.set_pixel(char, x, y, r, g, b)
                await asyncio.sleep_ms(30)

            print(f"Game started! Snake at {game.body[0]}, food at {game.food}")

            # Start button input tasks
            button_tasks, button_triggers = start_tasks(game, hardware=hardware_buttons)

            if button_triggers:
                print("Software button mode - use REPL commands to control:")
                if INPUT_SWITCHES == 2:
                    print("  button_triggers['left'].set()   # turn left (CCW)")
                    print("  button_triggers['right'].set()  # turn right (CW)")
                else:
                    print("  button_triggers['up'].set()")
                    print("  button_triggers['down'].set()")
                    print("  button_triggers['left'].set()")
                    print("  button_triggers['right'].set()")

            try:
                await game_loop(char, game, display)
            finally:
                for task in button_tasks:
                    task.cancel()

            if not hardware_buttons:
                break

            print("Press both buttons to restart...")
            await wait_restart()

            await ble.fill_screen(char, *COLOR_BG)
            await asyncio.sleep_ms(1000)

        await conn.disconnect()
        print("Disconnected")

    except Exception as e:
        print(f"Error: {e}")
        import sys
        sys.print_exception(e)


async def run_with_repl():
    """Run main with aiorepl for interactive control."""
    # Start main in background
    main_task = asyncio.create_task(main(hardware_buttons=False))

    # Pass globals directly - aiorepl will have access to all module-level names
    repl_globals = globals()
    repl_globals['asyncio'] = asyncio

    print("REPL commands:")
    if INPUT_SWITCHES == 2:
        print("  button_triggers['left'].set()   # turn left (CCW)")
        print("  button_triggers['right'].set()  # turn right (CW)")
    else:
        print("  button_triggers['up'].set()")
        print("  button_triggers['down'].set()")
        print("  button_triggers['left'].set()")
        print("  button_triggers['right'].set()")
    print("  game_instance.score")

    repl_task = asyncio.create_task(aiorepl.task(repl_globals, prompt="snake> "))

    try:
        await main_task
    finally:
        repl_task.cancel()
        try:
            await repl_task
        except asyncio.CancelledError:
            pass


print("Starting game...")
try:
    asyncio.run(main(hardware_buttons=True))
except Exception as e:
    import sys
    sys.print_exception(e)
    import time
    time.sleep(3)
