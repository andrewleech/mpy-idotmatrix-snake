# MicroPython Documentation Gaps - aioble Module

Issues encountered during iDotMatrix BLE Snake game development that are poorly documented or not documented at all.

## 1. aioble Service/Characteristic Discovery API

**Issue**: The correct iteration pattern for discovering services and characteristics is not documented.

**What doesn't work**:
```python
# This causes "Discovery in progress" error
async for service in connection.services():
    async for char in service.characteristics():  # FAILS
        ...
```

**What works**:
```python
# Must collect services first, then iterate characteristics
services_list = []
async for service in connection.services():
    services_list.append(service)

for service in services_list:
    async for char in service.characteristics():  # NOW WORKS
        ...
```

**Documentation needed**:
- Explain that only one discovery operation can be active at a time
- Show the correct pattern for nested discovery
- Explain the lifecycle of discovery iterators

**Files affected**: `aioble/client.py`, `aioble/device.py`

---

## 2. DeviceConnection vs scan result connection objects

**Issue**: Different connection methods return different object types with different APIs.

**Scan-based connection**:
```python
async with aioble.scan() as scanner:
    async for result in scanner:
        connection = await result.device.connect()
        # connection has: .services(), .service(), .disconnect()
```

**Direct MAC connection**:
```python
device = aioble.Device(addr_type, addr_bytes)
connection = await device.connect()
# SAME API as scan-based, but this wasn't obvious
```

**Initial confusion**: Assumed these might return different types with different methods like:
- `.discover_services()` (doesn't exist)
- `.characteristic()` (exists on Service, not Connection)

**Documentation needed**:
- Clearly state both connection methods return `DeviceConnection` with identical API
- Document the complete DeviceConnection API in one place
- Show examples of both connection patterns

---

## 3. Characteristic discovery methods

**Issue**: Multiple ways to get characteristics, not clearly differentiated.

**Methods that exist**:
```python
# Method 1: Iterate all characteristics
async for char in service.characteristics():
    ...

# Method 2: Find specific characteristic by UUID
char = await service.characteristic(uuid, timeout_ms=2000)
```

**Confusion**: Initially tried `connection.characteristic()` which doesn't exist.

**Documentation needed**:
- Clear API hierarchy: Connection -> Service -> Characteristic
- Document which methods exist at which level
- Explain when to use iteration vs. direct lookup

---

## 4. UUID format handling (16-bit vs 128-bit)

**Issue**: Characteristics can advertise as 16-bit or 128-bit UUIDs, matching is inconsistent.

**Example**:
```python
# Device advertises characteristic as UUID(0xfa02) (16-bit)
# Protocol spec shows UUID as "0000fa02-0000-1000-8000-00805f9b34fb" (128-bit)

# These are NOT automatically equivalent:
bluetooth.UUID(0xfa02) != bluetooth.UUID("0000fa02-0000-1000-8000-00805f9b34fb")
```

**Workaround**:
```python
# Must check both
if char.uuid == bluetooth.UUID(0xfa02) or char.uuid == bluetooth.UUID("0000fa02-..."):
```

**Documentation needed**:
- Explain UUID equivalence rules
- Document how BLE standard UUIDs (16-bit) map to 128-bit
- Provide utility for comparing short/long UUID formats
- Explain when devices use 16-bit vs 128-bit advertising

---

## 5. Characteristic properties (_properties attribute)

**Issue**: Characteristic properties (READ, WRITE, NOTIFY) are stored in undocumented `_properties` attribute.

**Current approach** (based on code inspection):
```python
if hasattr(char, '_properties'):
    prop_val = char._properties
    if prop_val & 0x02: props.append("READ")
    if prop_val & 0x04: props.append("WRITE_NO_RESPONSE")
    if prop_val & 0x08: props.append("WRITE")
    if prop_val & 0x10: props.append("NOTIFY")
    if prop_val & 0x20: props.append("INDICATE")
```

**Problems**:
- Underscore prefix suggests private attribute
- Bitmask values not documented
- No public API to query properties
- No way to know if a characteristic supports read/write/notify without trial-and-error

**Documentation needed**:
- Public API for querying characteristic properties
- Constants for property bits (READ, WRITE, NOTIFY, etc.)
- Or property methods: `char.supports_read()`, `char.supports_notify()`

---

## 6. asyncio.ThreadSafeFlag vs asyncio.Event compatibility

**Issue**: `ThreadSafeFlag` usage differs between MicroPython versions/ports.

**Pico W behavior** (expected):
```python
flag = asyncio.ThreadSafeFlag()
await flag  # Works
```

**Pyboard-D behavior** (broken):
```python
flag = asyncio.ThreadSafeFlag()
await flag  # TypeError: 'ThreadSafeFlag' object isn't iterable
```

**Workaround**: Use `asyncio.Event` for Pyboard-D, but it lacks `.set()` being IRQ-safe.

**Documentation needed**:
- Clearly document which ports support ThreadSafeFlag
- Document version differences in asyncio primitives
- Recommend Event vs ThreadSafeFlag based on use case
- Explain thread-safety guarantees of each

---

## 7. BLE write response handling

**Issue**: No clear documentation on when to use `response=True` vs `response=False`.

**Our testing**:
```python
# Both succeed on iDotMatrix, but display doesn't update
await char.write(data, response=False)  # Write without response
await char.write(data, response=True)   # Write with response
```

**Questions**:
- Does `response=True` wait for ATT Write Response?
- Does it return success/failure status?
- What exceptions can be raised?
- Performance implications?

**Documentation needed**:
- Explain ATT protocol write types
- When each should be used
- Error handling differences
- Timeout behavior

---

## 8. Device address types (public vs random)

**Issue**: Address type (0=public, 1=random) not well explained.

**Our experience**:
```python
# Random address (1) connected but service discovery failed
device = aioble.Device(1, addr_bytes)  # Random - partial success

# Public address (0) fully worked
device = aioble.Device(0, addr_bytes)  # Public - full success
```

**Questions**:
- How to determine if a device uses public or random addressing?
- Do you just try both?
- Are there hints from advertising packets?
- Security/pairing implications?

**Documentation needed**:
- Explain BLE address types
- How to identify which type a device uses
- Best practices for direct connection
- Fallback strategies

---

## 9. Scan filtering is ineffective

**Issue**: Scanning in a busy BLE environment is problematic.

**Our experience**:
- 500+ devices discovered in 20-second scan
- Target device (iDotMatrix) often not found even when advertising
- No effective filtering options beyond manual name checking
- Scan results include duplicates

**Documentation needed**:
- Best practices for scanning in noisy environments
- How to use scan filters (if any exist)
- Scan window/interval tuning guide
- When to use direct MAC connection vs scanning

---

## 10. aioble module discovery vs standard micropython docs

**Issue**: aioble is a micropython-lib package but its documentation is separate from main MicroPython docs.

**Current state**:
- Main docs cover low-level `bluetooth` module
- aioble is higher-level but documented separately (if at all)
- Hard to find aioble examples
- Unclear what ports support aioble frozen vs need mip install

**Recommendation**:
- Integrate aioble docs into main MicroPython documentation
- Clear "BLE Guide" section showing progression: bluetooth module → aioble
- Port support matrix for BLE features
- More complete examples covering common use cases

---

## Summary

Most issues stem from:
1. Incomplete API documentation (methods exist but undocumented)
2. Async iteration patterns not explained
3. Port/version differences not called out
4. Limited examples for real-world BLE protocols
5. Gap between low-level bluetooth and high-level aioble docs

**Suggested improvements**:
- Complete API reference for aioble
- BLE protocol guide with examples
- Troubleshooting section for common issues
- Port compatibility matrix
