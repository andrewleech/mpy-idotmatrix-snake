"""Test: aioble.scan() filters devices that low-level scan finds.

Compares the set of device addresses found by aioble.scan() vs
ble.gap_scan() to detect any filtering discrepancies.

aioble scan runs first to avoid the low-level IRQ handler stealing
aioble's handler.

Run: mpremote connect <device> resume run tests/test_aioble_scan_filtering.py
"""
import asyncio
import bluetooth
import time


async def aioble_scan(duration_ms=5000):
    """Scan using aioble. Returns set of (addr_type, addr_hex) tuples."""
    import aioble

    results = set()
    async with aioble.scan(duration_ms, interval_us=30000, window_us=30000, active=True) as scanner:
        async for result in scanner:
            addr_type = result.device.addr_type
            addr_hex = bytes(result.device.addr).hex()
            results.add((addr_type, addr_hex))
    return results


def lowlevel_scan(duration_ms=5000):
    """Scan using low-level bluetooth API. Returns set of (addr_type, addr_hex) tuples."""
    ble = bluetooth.BLE()
    ble.active(True)

    results = set()

    def irq(event, data):
        if event == 5:  # _IRQ_SCAN_RESULT
            addr_type = data[0]
            addr_hex = bytes(data[1]).hex()
            results.add((addr_type, addr_hex))

    ble.irq(irq)
    ble.gap_scan(duration_ms, 30000, 30000, True)
    time.sleep(duration_ms // 1000 + 2)

    # Clear IRQ handler
    ble.irq(lambda *_: None)
    return results


async def main():
    print("=== aioble scan filtering test ===")
    print("Comparing devices found by aioble vs low-level scan\n")

    print("1. aioble scan (5s)...")
    aioble_devices = await aioble_scan(5000)
    print(f"   Found {len(aioble_devices)} unique addresses")

    print("\n2. Low-level gap_scan (5s)...")
    ll_devices = lowlevel_scan(5000)
    print(f"   Found {len(ll_devices)} unique addresses")

    # Compare
    only_lowlevel = ll_devices - aioble_devices
    only_aioble = aioble_devices - ll_devices

    print(f"\n=== Results ===")
    print(f"Devices in both:       {len(ll_devices & aioble_devices)}")
    print(f"Only in low-level:     {len(only_lowlevel)}")
    print(f"Only in aioble:        {len(only_aioble)}")

    if only_lowlevel:
        print(f"\nFAIL: {len(only_lowlevel)} device(s) visible to low-level but not aioble:")
        for addr_type, addr_hex in sorted(only_lowlevel):
            formatted = ':'.join(addr_hex[i:i+2] for i in range(0, 12, 2))
            print(f"  type={addr_type} addr={formatted}")
    elif len(ll_devices) == 0:
        print("\nSKIP: No BLE devices found (test inconclusive)")
    else:
        print("\nPASS: All low-level devices also visible to aioble")


asyncio.run(main())
