"""Test: aioble.scan() with default vs explicit interval/window parameters.

Expected: Both scans should find at least one named BLE device.
Actual on Zephyr BLE (v1.28.0-preview, RPI_PICO_W-zephyr_ble):
  - Default params: 0 results
  - Explicit params: results found

Run: mpremote connect <device> resume run tests/test_aioble_scan_defaults.py
"""
import asyncio
import aioble


async def scan_default():
    """Scan with default interval/window (passes None to gap_scan)."""
    count = 0
    async with aioble.scan(5000, active=True) as scanner:
        async for result in scanner:
            if result.name():
                count += 1
    return count


async def scan_explicit():
    """Scan with explicit interval/window."""
    count = 0
    async with aioble.scan(5000, interval_us=30000, window_us=30000, active=True) as scanner:
        async for result in scanner:
            if result.name():
                count += 1
    return count


async def main():
    print("=== aioble scan parameter test ===")

    print("\n1. Scanning with default params (5s)...")
    n_default = await scan_default()
    print(f"   Named devices found: {n_default}")

    print("\n2. Scanning with explicit interval_us=30000, window_us=30000 (5s)...")
    n_explicit = await scan_explicit()
    print(f"   Named devices found: {n_explicit}")

    print(f"\n=== Results ===")
    if n_default > 0 and n_explicit > 0:
        print("PASS: Both scans found devices")
    elif n_default == 0 and n_explicit > 0:
        print("FAIL: Default params returned 0 results, explicit params found devices")
        print("      aioble passes invalid default interval/window to Zephyr BLE stack")
    elif n_default == 0 and n_explicit == 0:
        print("SKIP: No named BLE devices in range (test inconclusive)")
    else:
        print(f"UNEXPECTED: default={n_default}, explicit={n_explicit}")


asyncio.run(main())
