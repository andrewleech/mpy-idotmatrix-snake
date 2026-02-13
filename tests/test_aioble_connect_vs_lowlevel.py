"""Test: aioble.Device.connect() vs low-level gap_connect().

Tests whether aioble's connect path works on the Zephyr BLE stack by
comparing it to the low-level bluetooth API.

Requires a BLE peripheral device in range. Configure TARGET_MAC below.

Run: mpremote connect <device> resume run tests/test_aioble_connect_vs_lowlevel.py
"""
import asyncio
import bluetooth
import time

# Configure this to a known BLE peripheral in range
TARGET_MAC = "56:BE:4B:CC:7F:C7"
TARGET_ADDR_TYPE = 0  # 0=public, 1=random

_mac_bytes = bytes.fromhex(TARGET_MAC.replace(":", ""))


def test_lowlevel_connect():
    """Test connection via low-level bluetooth API."""
    ble = bluetooth.BLE()
    ble.active(True)

    conn_handle = [None]
    connected = [False]
    disconnected = [False]

    def irq(event, data):
        if event == 7:  # _IRQ_PERIPHERAL_CONNECT
            conn_handle[0] = data[0]
            connected[0] = True
        elif event == 8:  # _IRQ_PERIPHERAL_DISCONNECT
            disconnected[0] = True

    ble.irq(irq)
    ble.gap_connect(TARGET_ADDR_TYPE, _mac_bytes)

    for _ in range(15):
        time.sleep(1)
        if connected[0]:
            break

    result = connected[0]

    if connected[0]:
        ble.gap_disconnect(conn_handle[0])
        for _ in range(10):
            time.sleep(1)
            if disconnected[0]:
                break

    # Clear IRQ handler
    ble.irq(lambda *_: None)
    return result


async def test_aioble_connect():
    """Test connection via aioble."""
    import aioble

    device = aioble.Device(TARGET_ADDR_TYPE, _mac_bytes)
    try:
        conn = await device.connect(timeout_ms=15000)
        await conn.disconnect()
        return True
    except Exception as e:
        print(f"   aioble error: {type(e).__name__}: {e}")
        return False


async def main():
    print("=== aioble connect vs low-level gap_connect ===")
    print(f"Target: {TARGET_MAC} addr_type={TARGET_ADDR_TYPE}")

    # Test low-level first (this will also confirm the device is in range)
    print("\n1. Low-level gap_connect()...")
    lowlevel_ok = test_lowlevel_connect()
    print(f"   Result: {'CONNECTED' if lowlevel_ok else 'FAILED'}")

    if not lowlevel_ok:
        print("\nSKIP: Target device not reachable, cannot test aioble")
        return

    # Wait for device to start advertising again after disconnect
    print("\n   Waiting 5s for device to re-advertise...")
    await asyncio.sleep_ms(5000)

    # Test aioble
    print("\n2. aioble Device.connect()...")
    aioble_ok = await test_aioble_connect()
    print(f"   Result: {'CONNECTED' if aioble_ok else 'FAILED'}")

    print(f"\n=== Results ===")
    if lowlevel_ok and aioble_ok:
        print("PASS: Both methods connect successfully")
    elif lowlevel_ok and not aioble_ok:
        print("FAIL: Low-level connects but aioble times out")
        print("      aioble's IRQ handling is incompatible with Zephyr BLE stack")
    else:
        print(f"UNEXPECTED: lowlevel={lowlevel_ok}, aioble={aioble_ok}")


asyncio.run(main())
