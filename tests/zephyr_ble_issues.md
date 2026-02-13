# Zephyr BLE Stack Issues on Pico W

Firmware: `MicroPython v1.28.0-preview.106.gec6a746a2b.dirty` (`RPI_PICO_W-zephyr_ble` build)
Frozen aioble version: 0.4.0
Date: 2026-02-11

## Issue 1: aioble.scan() returns no results with default parameters

### Description
`aioble.scan(duration_ms)` without explicit `interval_us`/`window_us` returns zero scan results. The low-level `ble.gap_scan()` with the same duration finds devices immediately.

### Reproduction
```python
import asyncio, aioble

async def test():
    # FAILS: returns 0 results
    async with aioble.scan(5000, active=True) as scanner:
        async for result in scanner:
            print(result.name())  # never reached

    # WORKS: returns results when interval/window are explicit
    async with aioble.scan(5000, interval_us=30000, window_us=30000, active=True) as scanner:
        async for result in scanner:
            print(result.name())  # prints device names

asyncio.run(test())
```

### Root cause hypothesis
aioble's default `interval_us`/`window_us` values (likely `None`) are passed to `ble.gap_scan()`. On the Zephyr BLE stack, `None` may be interpreted differently than on NimBLE/BTStack, resulting in zero-duration scan windows.

### Impact
Any code using `aioble.scan(duration_ms)` without explicit interval/window parameters will silently find no devices.


## Issue 2: aioble.scan() filters out specific BLE devices visible to low-level API

### Description
Even with working scan parameters (`interval_us=30000, window_us=30000`), certain BLE devices visible to `ble.gap_scan()` are not yielded by `aioble.scan()`.

### Reproduction
```python
import asyncio, aioble, bluetooth, time

# Device: iDotMatrix LED display
# MAC: 56:BE:4B:CC:7F:C7, addr_type=0 (public)

async def aioble_scan():
    """Returns 0 results for target device."""
    async with aioble.scan(10000, interval_us=30000, window_us=30000, active=True) as scanner:
        async for result in scanner:
            if bytes(result.device.addr).hex() == '56be4bcc7fc7':
                print("FOUND via aioble")  # never reached
                return True
    return False

def lowlevel_scan():
    """Finds device immediately."""
    ble = bluetooth.BLE()
    ble.active(True)
    found = [False]
    def irq(event, data):
        if event == 5:  # _IRQ_SCAN_RESULT
            addr = bytes(data[1])
            if addr.hex() == '56be4bcc7fc7':
                found[0] = True
    ble.irq(irq)
    ble.gap_scan(5000, 30000, 30000, True)
    time.sleep(6)
    return found[0]

# Low-level finds it, aioble doesn't
# Other addr_type=0 devices ARE visible via aioble
```

### Notes
- Other `addr_type=0` (public) devices are visible via aioble (e.g., a device named "Blind")
- The target device sends two packets per advertising interval: one with name in scan response, one without
- RSSI is strong (-53 to -58 dBm)
- This is not a stale-connection issue; the device is in advertising state


## Issue 3: aioble.Device.connect() times out despite low-level gap_connect() succeeding

### Description
`aioble.Device(addr_type, addr).connect()` always times out. The low-level `ble.gap_connect(addr_type, addr)` connects immediately (IRQ event 7 fires within 1 second).

### Reproduction
```python
import asyncio, aioble, bluetooth, time

mac = bytes.fromhex("56BE4BCC7FC7")

async def aioble_connect():
    """Times out."""
    device = aioble.Device(0, mac)
    conn = await device.connect(timeout_ms=15000)  # TimeoutError

def lowlevel_connect():
    """Connects immediately."""
    ble = bluetooth.BLE()
    ble.active(True)
    connected = [False]
    def irq(event, data):
        if event == 7:
            connected[0] = True
    ble.irq(irq)
    ble.gap_connect(0, mac)
    time.sleep(5)
    return connected[0]  # True
```

### Root cause hypothesis
aioble's `_connect()` likely registers its own IRQ handler and calls `gap_connect()`, but the Zephyr BLE stack may deliver the `_IRQ_PERIPHERAL_CONNECT` event in a format or timing that aioble doesn't recognize.


## Issue 4: Device becomes unresponsive after aborted BLE operations

### Description
Killing `mpremote` (or the serial connection) while a BLE operation is in progress can leave the Pico W in a state where:
1. The serial port is accessible but the device does not respond to any commands
2. `mpremote reset` hangs indefinitely
3. `mpremote resume exec "print('test')"` hangs indefinitely
4. The only recovery is a physical USB power cycle

### Reproduction
1. Start a BLE scan or connection via `mpremote resume run <script>`
2. Kill the mpremote process (Ctrl-C or SIGTERM) while BLE operation is in progress
3. Attempt any mpremote command — device is unresponsive

### Notes
- On the Pyboard-D (NimBLE stack), similar abort scenarios leave the device responsive; only the display-side connection goes stale
- The Zephyr BLE stack appears to enter a deadlock state that prevents the MicroPython REPL from processing input
- This makes development significantly harder since BLE testing often requires interrupting scripts


## Issue 5: Low-level GATT operations work correctly

### Description (positive test)
When bypassing aioble entirely and using the low-level `bluetooth` API, all GATT operations work:
- `gap_connect()` — connects successfully
- `gattc_discover_services()` — finds all services (0x1800, 0x00fa, 0xae00)
- `gattc_discover_characteristics()` — finds characteristics within a service
- `gattc_write()` with response — write-with-response succeeds

This confirms the underlying Zephyr BLE stack is functional. The issues are in the aioble compatibility layer.

### Note on UUID objects from IRQ callbacks
UUID objects received in IRQ data (events 9, 11) hold references to internal buffers that may be invalidated after the IRQ handler returns. Storing raw UUID objects and accessing them later can cause hangs. Convert to strings inside the IRQ handler with `str(data[N])`.

### Note on IRQ event numbers
The original test used incorrect IRQ event numbers (e.g. 15 for `_IRQ_GATTC_WRITE_DONE`). The correct mapping from the MicroPython bluetooth docs is:

```
_IRQ_GATTC_READ_RESULT = 15
_IRQ_GATTC_READ_DONE = 16
_IRQ_GATTC_WRITE_DONE = 17
_IRQ_GATTC_NOTIFY = 18
_IRQ_GATTC_INDICATE = 19
```

`gattc_write()` with `response=True` correctly fires event 17 (`_IRQ_GATTC_WRITE_DONE`) on both Zephyr and NimBLE. Use named constants rather than raw numbers to avoid this class of bug.


---

## Retest Results

### Firmware
`MicroPython v1.28.0-preview.106.gf75097809f.dirty` (`RPI_PICO_W-zephyr_ble` build)
Date: 2026-02-11

Previous firmware hash: `gec6a746a2b`

### Results

| Issue | Test | Result |
|-------|------|--------|
| 1 | `test_aioble_scan_defaults.py` | **PASS** — default params found 67 devices, explicit found 69 |
| 2 | `test_aioble_scan_filtering.py` + targeted scan | **PASS** — iDotMatrix found via aioble (67 hits in 10s scan) |
| 3 | `test_aioble_connect_vs_lowlevel.py` | **PASS** — both low-level and aioble connect succeeded |
| 4 | Manual abort test (x2) | **FAIL** — see details below |
| 5 | `test_lowlevel_gatt.py` | **PASS** — 10/10 tests passed (connect, discover, write, disconnect) |

### Issue 4 retest detail

Reproduced twice during this session:

**Attempt 1**: `test_lowlevel_gatt.py` was running. It had completed `gap_connect()` and `gattc_discover_services()` (3 services found), then hung trying to access a stored UUID object (separate bug, now fixed). mpremote was killed while the BLE connection was active. After that:
- `mpremote connect <dev> reset` — hung indefinitely
- `mpremote connect <dev> resume exec "print('alive')"` — hung indefinitely
- Recovery: USB power cycle via `~/usb-replug.py 1-3 1`

**Attempt 2**: A debug GATT script was running (connected, mid-service-discovery). mpremote was killed. Same symptoms — device completely unresponsive to all mpremote commands. Recovery: USB power cycle.

**Attempt 3** (implicit): After the snake game ran successfully for 90+ seconds, mpremote was killed while the game loop was actively writing pixels over BLE. Power cycled preemptively.

The pattern is consistent with the original report: any kill of mpremote while a BLE connection is active leaves the Zephyr stack in a deadlocked state where the REPL cannot process input. This did not improve with the new firmware.

### End-to-end: Snake game
- Deployed via `make picow-deploy`, ran via `make picow-run`
- aioble connected to iDotMatrix, discovered service 0x00FA and characteristic 0xFA02
- Game loop ran for 90+ seconds with continuous BLE pixel writes, no errors
- **PASS**

### Summary
Issues 1-3 are fixed. Issue 4 (device lockup on abort) remains. The snake game runs on the Pico W via aioble without needing a low-level BLE backend.
