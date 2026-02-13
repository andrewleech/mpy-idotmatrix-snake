"""Test: Low-level GATT operations (connect, discover, write).

Verifies that the Zephyr BLE stack can perform full GATT operations
when bypassing aioble. This is the positive control for the aioble
compatibility tests.

Configure TARGET_MAC below.

Run: mpremote connect <device> resume run tests/test_lowlevel_gatt.py
"""
import bluetooth
import time
from micropython import const

TARGET_MAC = "56:BE:4B:CC:7F:C7"
TARGET_ADDR_TYPE = 0
TARGET_SERVICE_UUID = 0x00FA
TARGET_CHAR_UUID = 0xFA02

ble = bluetooth.BLE()
ble.active(True)

conn_handle = [None]
connected = [False]
disconnected = [False]
services = []
chars = []
svc_done = [False]
char_done = [False]
write_done_count = [0]


# IRQ event constants (from micropython bluetooth docs)
_IRQ_PERIPHERAL_CONNECT = const(7)
_IRQ_PERIPHERAL_DISCONNECT = const(8)
_IRQ_GATTC_SERVICE_RESULT = const(9)
_IRQ_GATTC_SERVICE_DONE = const(10)
_IRQ_GATTC_CHARACTERISTIC_RESULT = const(11)
_IRQ_GATTC_CHARACTERISTIC_DONE = const(12)
_IRQ_GATTC_READ_RESULT = const(15)
_IRQ_GATTC_READ_DONE = const(16)
_IRQ_GATTC_WRITE_DONE = const(17)
_IRQ_GATTC_NOTIFY = const(18)
_IRQ_GATTC_INDICATE = const(19)


def irq(event, data):
    if event == _IRQ_PERIPHERAL_CONNECT:
        conn_handle[0] = data[0]
        connected[0] = True
    elif event == _IRQ_PERIPHERAL_DISCONNECT:
        disconnected[0] = True
    elif event == _IRQ_GATTC_SERVICE_RESULT:
        _ch, start, end, uuid = data
        services.append((start, end, str(uuid)))
    elif event == _IRQ_GATTC_SERVICE_DONE:
        svc_done[0] = True
    elif event == _IRQ_GATTC_CHARACTERISTIC_RESULT:
        _ch, def_handle, val_handle, props, uuid = data
        chars.append((val_handle, props, str(uuid)))
    elif event == _IRQ_GATTC_CHARACTERISTIC_DONE:
        char_done[0] = True
    elif event == _IRQ_GATTC_WRITE_DONE:
        write_done_count[0] += 1


ble.irq(irq)

mac = bytes.fromhex(TARGET_MAC.replace(":", ""))
passed = 0
failed = 0


def wait_for(flag_list, timeout_s=15, desc=""):
    for _ in range(timeout_s * 10):
        time.sleep(0.1)
        if flag_list[0]:
            return True
    print(f"  TIMEOUT waiting for {desc}")
    return False


def check(name, condition):
    global passed, failed
    if condition:
        print(f"  PASS: {name}")
        passed += 1
    else:
        print(f"  FAIL: {name}")
        failed += 1
    return condition


# Test 1: Connect
print("1. gap_connect()...")
ble.gap_connect(TARGET_ADDR_TYPE, mac)
if not wait_for(connected, 15, "connect"):
    print("ABORT: Cannot connect to target device")
    raise SystemExit(1)
check("Connection established", connected[0])

# Test 2: Service discovery
print("\n2. gattc_discover_services()...")
ble.gattc_discover_services(conn_handle[0])
wait_for(svc_done, 10, "service discovery")
check("Service discovery completed", svc_done[0])
check("At least one service found", len(services) > 0)

# Find target service by UUID string match
target_svc_str = f"0x{TARGET_SERVICE_UUID:04x}"
target_svc = None
for start, end, uuid_str in services:
    if target_svc_str in uuid_str.lower():
        target_svc = (start, end)
        break

check(f"Service 0x{TARGET_SERVICE_UUID:04X} found", target_svc is not None)

if target_svc is None:
    print(f"  Found services: {services}")
    ble.gap_disconnect(conn_handle[0])
    raise SystemExit(1)

# Test 3: Characteristic discovery
print(f"\n3. gattc_discover_characteristics({target_svc[0]}, {target_svc[1]})...")
ble.gattc_discover_characteristics(conn_handle[0], target_svc[0], target_svc[1])
wait_for(char_done, 10, "char discovery")
check("Characteristic discovery completed", char_done[0])
check("At least one characteristic found", len(chars) > 0)

# Find target characteristic by UUID string match
target_char_str = f"0x{TARGET_CHAR_UUID:04x}"
write_handle = None
for vh, props, uuid_str in chars:
    if target_char_str in uuid_str.lower():
        write_handle = vh
        break

check(f"Characteristic 0x{TARGET_CHAR_UUID:04X} found", write_handle is not None)

if write_handle is None:
    print(f"  Found chars: {chars}")
    ble.gap_disconnect(conn_handle[0])
    raise SystemExit(1)

# Test 4: Write with response
print(f"\n4. gattc_write(handle={write_handle}, response=True)...")
write_done_count[0] = 0
test_data = bytes([3, 0, 1])  # iDotMatrix init command
ble.gattc_write(conn_handle[0], write_handle, test_data, 1)
time.sleep(3)
check("Write acknowledgement received", write_done_count[0] > 0)

# Test 5: Multiple writes
print("\n5. Multiple sequential writes...")
write_done_count[0] = 0
cmds = [
    bytes([5, 0, 7, 1, 1]),         # screen on
    bytes([5, 0, 4, 128, 100]),      # brightness
    bytes([7, 0, 2, 2, 0, 255, 0]),  # fill green
]
for i, cmd in enumerate(cmds):
    ble.gattc_write(conn_handle[0], write_handle, cmd, 1)
    time.sleep(1)

check(f"All {len(cmds)} write acknowledgements received", write_done_count[0] == len(cmds))

# Fill black to clean up
ble.gattc_write(conn_handle[0], write_handle, bytes([7, 0, 2, 2, 0, 0, 0]), 1)
time.sleep(1)

# Disconnect
print("\n6. gap_disconnect()...")
disconnected[0] = False
ble.gap_disconnect(conn_handle[0])
wait_for(disconnected, 10, "disconnect")
check("Disconnected cleanly", disconnected[0])

print(f"\n=== {passed} passed, {failed} failed ===")
if failed:
    raise SystemExit(1)
