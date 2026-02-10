"""
Test with CORRECT command formats from the official library!
"""
import asyncio
import aioble
import bluetooth

_IDM_MAC = "56:BE:4B:CC:7F:C7"
_WRITE_CHAR = bluetooth.UUID(0xfa02)


async def connect():
    """Quick connect."""
    addr_bytes = bytes.fromhex(_IDM_MAC.replace(":", ""))
    device = aioble.Device(0, addr_bytes)
    connection = await device.connect(timeout_ms=15000)
    await asyncio.sleep_ms(500)

    services_list = []
    async for service in connection.services():
        services_list.append(service)

    for service in services_list:
        char = await service.characteristic(_WRITE_CHAR, timeout_ms=2000)
        if char:
            return connection, char

    raise RuntimeError("Char not found")


async def test_correct_format(char):
    """Test with correct command formats from official library."""

    print("\n=== CORRECT FORMATS FROM OFFICIAL LIBRARY ===\n")

    print("1. Init")
    await char.write(bytes([3, 0, 1]), response=True)
    await asyncio.sleep_ms(500)

    print("2. Screen ON (correct format)")
    await char.write(bytes([5, 0, 7, 1, 1]), response=True)
    await asyncio.sleep_ms(500)

    print("3. Brightness 100 (correct format)")
    await char.write(bytes([5, 0, 4, 128, 100]), response=True)
    await asyncio.sleep_ms(500)

    print("4. Fill BRIGHT RED (correct format)")
    await char.write(bytes([7, 0, 2, 2, 255, 0, 0]), response=True)
    print("   WATCH FOR RED SCREEN!")
    await asyncio.sleep_ms(3000)

    print("5. Fill BRIGHT GREEN (correct format)")
    await char.write(bytes([7, 0, 2, 2, 0, 255, 0]), response=True)
    print("   WATCH FOR GREEN SCREEN!")
    await asyncio.sleep_ms(3000)

    print("6. Fill BRIGHT BLUE (correct format)")
    await char.write(bytes([7, 0, 2, 2, 0, 0, 255]), response=True)
    print("   WATCH FOR BLUE SCREEN!")
    await asyncio.sleep_ms(3000)

    print("7. Fill WHITE (correct format)")
    await char.write(bytes([7, 0, 2, 2, 255, 255, 255]), response=True)
    print("   WATCH FOR WHITE SCREEN!")
    await asyncio.sleep_ms(3000)

    print("8. Fill BLACK (correct format)")
    await char.write(bytes([7, 0, 2, 2, 0, 0, 0]), response=True)
    print("   WATCH FOR BLACK SCREEN!")
    await asyncio.sleep_ms(2000)

    print("9. Red pixel at center (15,15) - correct format")
    await char.write(bytes([10, 0, 5, 1, 0, 255, 0, 0, 15, 15]), response=True)
    await asyncio.sleep_ms(1000)

    print("10. Green pixel at (0,0) - correct format")
    await char.write(bytes([10, 0, 5, 1, 0, 0, 255, 0, 0, 0]), response=True)
    await asyncio.sleep_ms(1000)

    print("11. Blue pixel at (31,31) - correct format")
    await char.write(bytes([10, 0, 5, 1, 0, 0, 0, 255, 31, 31]), response=True)
    await asyncio.sleep_ms(1000)

    print("\n=== Test complete - you should have seen color changes! ===")


async def main():
    try:
        print("Connecting...")
        connection, char = await connect()
        print("Connected! WATCH THE DISPLAY!\n")

        await test_correct_format(char)

        print("\nHolding for 10 seconds...")
        await asyncio.sleep_ms(10000)

        await connection.disconnect()
        print("Disconnected")

    except Exception as e:
        print(f"Error: {e}")
        import sys
        sys.print_exception(e)


asyncio.run(main())
