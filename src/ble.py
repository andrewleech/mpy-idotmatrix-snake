import aioble
import bluetooth
import asyncio

_IDM_PREFIX = "IDM-"
# Write characteristic can be specified as 16-bit or 128-bit UUID
_WRITE_CHAR_UUID_16 = bluetooth.UUID(0xfa02)
_WRITE_CHAR_UUID_128 = bluetooth.UUID("0000fa02-0000-1000-8000-00805f9b34fb")

# Known iDotMatrix MAC address for direct connection
_IDM_MAC = "56:BE:4B:CC:7F:C7"

# Pre-allocated command buffers - CORRECTED FORMATS from official library
_init_cmd = bytes([3, 0, 1])

_pixel_cmd = bytearray(10)
_pixel_cmd[0:5] = bytes([10, 0, 5, 1, 0])  # length, length_high, cmd, param1, param2

_fill_cmd = bytearray(7)
_fill_cmd[0:4] = bytes([7, 0, 2, 2])  # length, length_high, cmd, param

_brightness_cmd = bytearray(5)
_brightness_cmd[0:4] = bytes([5, 0, 4, 128])  # length, length_high, cmd, param

_screen_on_cmd = bytes([5, 0, 7, 1, 1])


async def connect_by_mac(mac_address, timeout_ms=15000, retries=5, retry_delay_ms=5000):
    """
    Connect directly to device by MAC address, bypassing scan.
    Retries on EIO errors (stale BLE connections).
    Returns (connection, characteristic) tuple.
    """
    print(f"Connecting to {mac_address}...")

    # Parse MAC address - use public address type (0)
    addr_bytes = bytes.fromhex(mac_address.replace(":", ""))
    device = aioble.Device(0, addr_bytes)

    for attempt in range(retries):
        try:
            connection = await device.connect(timeout_ms=timeout_ms)
            break
        except OSError as e:
            if attempt < retries - 1:
                print(f"Connection attempt {attempt + 1} failed: {e}, retrying in {retry_delay_ms}ms...")
                await asyncio.sleep_ms(retry_delay_ms)
            else:
                raise

    print("Connected, discovering services...")

    # Give connection time to stabilize
    await asyncio.sleep_ms(500)

    # Collect services first to avoid "Discovery in progress" error
    services_list = []
    async for service in connection.services():
        services_list.append(service)

    # Find characteristic by UUID in each service
    for service in services_list:
        char = await service.characteristic(_WRITE_CHAR_UUID_16, timeout_ms=2000)
        if char:
            print(f"Found write characteristic in service {service.uuid}")
            return connection, char

    # Characteristic not found
    await connection.disconnect()
    raise RuntimeError(f"Write characteristic not found on {mac_address}")


async def find_and_connect(timeout_ms=20000, use_direct_connect=True):
    """
    Scan for iDotMatrix device, connect, discover write characteristic.
    If use_direct_connect=True, tries direct MAC connection first.
    Returns (connection, characteristic) tuple.
    """
    # Try direct connection first if MAC address is known
    if use_direct_connect:
        print("Attempting direct connection to known MAC...")
        return await connect_by_mac(_IDM_MAC, timeout_ms=15000)

    print("Scanning for iDotMatrix...")
    device_count = 0
    # More aggressive scan: smaller interval, full window, active scanning
    async with aioble.scan(timeout_ms, interval_us=20000, window_us=20000, active=True) as scanner:
        async for result in scanner:
            device_count += 1
            name = result.name() or "<no name>"
            addr = result.device.addr_hex()
            # Print devices that might be our target
            if name != "<no name>" or addr.upper().startswith("56:BE:4B"):
                print(f"Found device: {name} [{addr}]")
            if result.name() and result.name().startswith(_IDM_PREFIX):
                print(f"Matched iDotMatrix: {result.name()} [{addr}]")
                device = result.device
                try:
                    print("Connecting...")
                    connection = await device.connect(timeout_ms=15000)
                    print("Connected, discovering services...")

                    # Enumerate all services to find write characteristic
                    async for service in connection.services():
                        async for char in service.characteristics():
                            if char.uuid == _WRITE_CHAR_UUID_16 or char.uuid == _WRITE_CHAR_UUID_128:
                                print(f"Found write characteristic in service {service.uuid}")
                                return connection, char

                    # Characteristic not found
                    await connection.disconnect()
                    raise RuntimeError("Write characteristic not found")

                except OSError as e:
                    print(f"Connection failed: {e}")
                    continue

    print(f"Scanned {device_count} devices, no iDotMatrix found")
    raise RuntimeError("iDotMatrix device not found")


async def set_pixel(char, x, y, r, g, b):
    """Send pixel update command."""
    _pixel_cmd[5] = r
    _pixel_cmd[6] = g
    _pixel_cmd[7] = b
    _pixel_cmd[8] = x
    _pixel_cmd[9] = y
    await char.write(bytes(_pixel_cmd), response=True)


async def fill_screen(char, r, g, b):
    """Fill entire screen with one color."""
    _fill_cmd[4] = r
    _fill_cmd[5] = g
    _fill_cmd[6] = b
    await char.write(bytes(_fill_cmd), response=True)


async def set_brightness(char, level):
    """Set display brightness (0-100)."""
    _brightness_cmd[4] = level
    await char.write(bytes(_brightness_cmd), response=True)


async def init_display(char):
    """Send init command required before other commands."""
    await char.write(_init_cmd, response=True)


async def screen_on(char):
    """Turn screen on."""
    await char.write(_screen_on_cmd, response=True)
