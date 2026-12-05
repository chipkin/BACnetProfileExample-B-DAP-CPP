# B-DAP Wire Tests

Tests that drive the running example over BACnet/IP from outside it. B-DAP is a
**Blocked Example**: what it is for, answering Who-Is on behalf of the
devices on a proxied network, needs a router, and this example is not one yet
(see `../TODO.md`), so there is nothing to test for it yet. What is tested is
the device the way a client discovering it sees it: every property every object
lists must read as a value; and, as a management station, telling it to stop
initiating (DeviceCommunicationControl, the one extra the example carries). They
are written against the series' shared harness in
[`../wiretest/`](../wiretest/README.md) (vendored, like `common/`); everything
specific to this example is here. Python 3 standard library only - nothing to
`pip install`.

## Running

Build the example (README "Build"), then from the repository root:

```bash
python3 tests/run_wire_tests.py --exe build/BACnetExampleBDAP
```

On Windows, `--exe build\Release\BACnetExampleBDAP.exe`. It ends with
`ALL WIRE TESTS PASSED` (exit 0) or the scripts that failed. `--port` (default
47821) is the UDP port the test starts the device on. It takes a few seconds.
CI (`.github/workflows/release.yml`) runs it on Linux after the smoke test.

## The setup

```
test client (127.0.0.1, ephemeral UDP port)  - the client
    |  BACnet/IP, unicast
BACnetExampleBDAP  UDP --port                - Device 389021
```

The client is a Python BACnet client (`wiretest.Client`), never another example's
binary. It plays a BACnet client such as Chipkin BACnet Explorer.

## `discovery_test.py` - every listed property reads as a value

The same discovery test every example in the series has; only the device
instance, executable name, port and the expected objects differ.

1. **Who-Is** (for 389021, unicast) -> the device's I-Am. Who-Is is
   unconfirmed, so if no I-Am comes back in 3 s it is sent once more, with a
   visible `[RETRY]` line.
2. **Device `Object_List`** names exactly the Device, Analog Input 1, Binary
   Input 1, Multi-state Input 1, Analog Output 1, Binary Output 1, Multi-state
   Output 1 and Network Port 1. This is the control: a walk over nothing would
   pass.
3. For each object, **`Property_List`** reads, and a ReadProperty of every
   property it lists - plus `Object_Identifier`, `Object_Name`, `Object_Type`
   and `Property_List`, which cl. 12.1.1.4.1 leaves out of the list - returns a
   ComplexACK. An Error, Reject, Abort or no answer prints an `[UNREADABLE]` line
   and fails the check. 135-2024 cl. 12.1.1.4.1: Property_List holds "one
   property identifier for each property that exists within the object".
4. Network Port 1's **`IP_DNS_Server` (406)**, **`FD_BBMD_Address` (418)** and
   **`FD_Subscription_Lifetime` (419)** are each listed and read as a value.

It does not test device address proxying (DM-DAP-B): the device proxies
nothing, see [`../TODO.md`](../TODO.md). Because it reads every property the
Network Port lists, it would show a `Device_Address_Proxy_Enable` if one
appeared.

## `dcc_test.py` - DeviceCommunicationControl, with a password (DM-DCC-B, an extra)

B-DAP does not require DM-DCC-B; the example carries it as an extra (`main.cpp`
section 5). The device initiates nothing after its start-up I-Am, so there is
no message to watch stop; the test checks what a management station sees.

1. Started with `--dcc-password olive`: the console says a password is required,
   and does not print it.
2. **When it fails:** DISABLE_INITIATION with a wrong password, and with none ->
   Error SECURITY / PASSWORD_FAILURE (4/26) (cl. 16.1.1.3.1); the deprecated
   DISABLE with the right password -> Error SERVICES / SERVICE_REQUEST_DENIED
   (5/29). The device still answers a ReadProperty.
3. **DISABLE_INITIATION** with the right password -> SimpleACK, and the console
   shows it; a ReadProperty and a Who-Is are still answered (cl. 16.1.2).
4. **ENABLE** with the right password -> SimpleACK; the device answers.
5. Started without `--dcc-password`: ENABLE with no password -> SimpleACK.

## Results

Run 2026-10-15, stack `6.x` @ `64b2cfac5` (6.0.23), `wiretest/` 0.6.0,
`common/` 3.4.0:

| Platform | Build | Result |
|---|---|---|
| Windows, re-run 2026-10-26 at `6.x` @ `69b6249f`, `common/` 3.4.1 | CMake, VS 18 | 14/14 - PASS, no `[RETRY]` |
| Windows | STATIC (msbuild `ReleaseLib|x64` stack lib, VS 18 NMake) | 14/14 - PASS, 114 reads, no `[RETRY]` |
| Linux (WSL Ubuntu 22.04) | STATIC (`projects/linux` makefile stack lib) | 14/14 - PASS, 114 reads, no `[RETRY]` |
