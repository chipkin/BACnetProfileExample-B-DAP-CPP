# BACnet B-DAP (Device Address Proxy) - C++ example

> **Blocked Example.** A B-DAP is "a BACnet network router that provides
> device address proxying for one or more directly connected networks"
> (ANSI/ASHRAE 135-2024 Annex L.7.7): it answers a Who-Is with an I-Am on
> behalf of each device on a proxied network (clause 19.9). The CAS BACnet
> Stack can proxy when it routes; this example has not yet been rebuilt as a
> router. What that means today:
>
> - **This example proxies nothing.** It has one BACnet/IP port and does not
>   route, so the stack's proxying never switches on: its Device and Network
>   Port list none of the proxy properties, and a Who-Is for any other
>   device's instance gets no answer from it. Four of the eight BIBBs B-DAP
>   requires are not implemented here (DM-DDB-A, DM-LM-B, NM-RC-B,
>   DM-DAP-B).
> - **The proxy table is not kept across a restart.** Even as a router, the
>   stack has no function yet that lets the application save and restore it
>   (stack #2032).
>
> What it does today: a single, non-routing BACnet/IP device with three sensor
> inputs and three commandable outputs - ReadProperty, WriteProperty,
> Who-Is/I-Am and Who-Has/I-Have.

A tutorial example showing how to implement as much of the BACnet **B-DAP
(BACnet Device Address Proxy)** device profile as this example does today, in
C++, using the
[CAS BACnet Stack](https://store.chipkin.com/services/stacks/bacnet-stack).
It listens on **BACnet/IP (UDP 47808)**, answers **ReadProperty** requests,
accepts **WriteProperty** to its commandable outputs, and is discoverable via
**Who-Is / I-Am** and **Who-Has / I-Have**.

**[Download a prebuilt binary](https://github.com/chipkin/BACnetProfileExample-B-DAP-CPP/releases)**
(Windows and Linux x64) - or build it yourself, see [Build](#build) below.

- **[TUTORIAL.md](TUTORIAL.md)** - how to extend this example and how to review
  it for conformance. Read it when you start turning this into your own device.
- **[docs/PICS.md](docs/PICS.md)** - the Protocol Implementation Conformance
  Statement: every object, every property, and who answers it.

> **Versions:** this document describes **example v1.2.0**, built and verified
> against **CAS BACnet Stack 6.4.0** (`6.x` @ `1cafa459b`), at
> **Protocol_Revision 30**, with the vendored `common/` helper at **v3.7.0**.
> Running the example prints all three - if what it prints disagrees with this
> line, trust the program and check `CHANGELOG.md`.

## What is the B-DAP (Device Address Proxy) profile?

**B-DAP (BACnet Device Address Proxy)**, defined in Annex L.7 (Miscellaneous)
of ANSI/ASHRAE 135-2024, is a BACnet router that answers Who-Is for the
devices on a network it proxies, for networks where passing every broadcast
Who-Is on to every device is impractical. The proxy learns each device on the proxied network from its I-Am, keeps them
in the Device's `Device_Address_Proxy_Table`, and answers a Who-Is from
elsewhere with an I-Am for each matching device, as if that device had sent
it (DM-DAP-B, Annex K.5.37). A Network Port turns proxying on with its
`Device_Address_Proxy_Enable` property.

The profile requires eight BIBBs: ReadProperty and WriteProperty (DS-RP-B,
DS-WP-B), finding devices and objects (DM-DDB-A, DM-DDB-B, DM-DOB-B), list
manipulation (DM-LM-B), router configuration (NM-RC-B) and device address
proxying (DM-DAP-B). It does not require COV, alarming, scheduling or
trending.

**How the CAS BACnet Stack does it.** A device proxies while it is a router:
its router is enabled with two or more ports
([routing between physical ports](https://bacnetstack.com/documentation/data-links/overview/)),
and a port proxies when it has a network number,
`Device_Address_Proxy_Enable` TRUE and a non-zero
`Device_Address_Proxy_Timeout`. The stack then learns, revalidates and
answers for the devices on that port by itself. On a device that does not
route, a port has neither property. More: the
[routing API](https://bacnetstack.com/documentation/api-reference/routing/)
on bacnetstack.com.

More: [the B-DAP profile](https://bacnetstack.com/documentation/profiles/b-dap/) on
bacnetstack.com, and [all the profiles](https://bacnetstack.com/profiles/).

## The device this example creates

```
Device 389021  "Chipkin Example B-DAP"   (Vendor 389 - Chipkin Automation Systems)
    │
    ├── Analog Input  1       "Bronze"      Present_Value  21.5    (REAL, degrees Celsius; read-only)
    ├── Binary Input  1       "Emerald"     Present_Value  inactive  (0 = inactive / 1 = active; read-only)
    ├── Multi-State Input 1   "Hot Pink"    Present_Value  1       (state, 1..3; read-only)
    ├── Analog Output 1       "Chartreuse"  Present_Value  20.0    (REAL setpoint; WRITABLE, commandable)
    ├── Binary Output 1       "Fuchsia"     Present_Value  inactive  (0/1; WRITABLE, commandable)
    ├── Multi-State Output 1  "Indigo"      Present_Value  1       (state, 1..3; WRITABLE, commandable)
    └── Network Port 1        "Vermilion"   the BACnet/IP port     (required on every device)
```

The three **input** objects (Bronze, Emerald, Hot Pink) are the shared minimum
every example in this series carries. The three **output** objects (Chartreuse,
Fuchsia, Indigo) demonstrate DS-WP-B; their `Present_Value` starts at the
`Relinquish_Default` (no slots commanded yet). Object names follow this series'
colour-naming convention. A B-DAP rebuilt as a router would add a second
Network Port for the proxied network.

## The scenario: a client finds the device and commands its outputs

What a B-DAP is for - a client on one network finding the devices on a proxied
network through the proxy - cannot be shown yet (the Blocked Example note).
What a client (any BACnet client, or the Python client in
[`tests/`](tests/README.md)) can do today:

1. **It discovers the device (DM-DDB-B, DM-DOB-B)** with Who-Is or Who-Has,
   and reads its `Object_List`.
2. **It reads the objects (DS-RP-B)** - every property each object lists.
3. **It commands an output (DS-WP-B)** - a WriteProperty of an output's
   `Present_Value` at a priority, then a WriteProperty of NULL to hand control
   back.

**When it fails**, the client gets an Error or a Reject: a write to a
read-only input is refused; a Binary Output value other than 0/1, or a
Multi-State Output state outside 1..3, answers `value-out-of-range`; a
ReadPropertyMultiple is rejected `unrecognized-service` (not part of this
profile).

### Commandable outputs (DS-WP-B)

A BACnet output object's `Present_Value` is not written directly. Instead it is
**commandable**: it is resolved from a 16-slot **`Priority_Array`** plus a
**`Relinquish_Default`**.

- A `WriteProperty(Present_Value, value, priority)` stores `value` in slot
  `priority` (1 = highest .. 16 = lowest). If the client omits the priority,
  BACnet uses 16.
- A `WriteProperty(Present_Value, NULL, priority)` **relinquishes** that slot.
- The stack reports the value in the **highest-priority non-null slot** as the
  effective `Present_Value`; if every slot is null, it reports
  `Relinquish_Default`.

This lets several controllers command the same output at different priorities
(e.g. a manual override at priority 8 beats a normal command at 16) and cleanly
hand control back by writing NULL. The application just stores the array (see the
`Commandable` struct in `main.cpp`); the stack does the priority resolution.

## What this example supports

The example implements four of the eight BIBBs the **B-DAP (BACnet Device
Address Proxy)** profile requires. This is **not** the full B-DAP profile; see
[TODO.md](TODO.md) for what is missing. Because DS-RP-B/DM-DDB-B/DM-DOB-B are
a superset of the **B-GENERAL** baseline, the device satisfies **B-GENERAL**
too. That is subsumption, not a second claim. It also carries one extra, marked
as such, that the profile does not require.

### BIBBs (BACnet Interoperability Building Blocks)

The first eight are what the B-DAP profile requires.

| BIBB | Description | Supported |
|------|-------------|:---------:|
| [DS-RP-B](https://bacnetstack.com/documentation/bibbs/ds-rp-b/) | Data Sharing - ReadProperty - B | ✅ |
| [DS-WP-B](https://bacnetstack.com/documentation/bibbs/ds-wp-b/) | Data Sharing - WriteProperty - B | ✅ |
| [DM-DDB-A](https://bacnetstack.com/documentation/bibbs/dm-ddb-a/) | Device Management - Dynamic Device Binding - A | ❌ not in this example - see [TODO.md](TODO.md) |
| [DM-DDB-B](https://bacnetstack.com/documentation/bibbs/dm-ddb-b/) | Device Management - Dynamic Device Binding - B | ✅ |
| [DM-DOB-B](https://bacnetstack.com/documentation/bibbs/dm-dob-b/) | Device Management - Dynamic Object Binding - B | ✅ |
| [DM-LM-B](https://bacnetstack.com/documentation/bibbs/dm-lm-b/) | Device Management - List Manipulation - B | ❌ not in this example - see [TODO.md](TODO.md) |
| [NM-RC-B](https://bacnetstack.com/documentation/bibbs/nm-rc-b/) | Network Management - Router Configuration - B | ❌ not in this example: it is not a router - see [TODO.md](TODO.md) |
| [DM-DAP-B](https://bacnetstack.com/documentation/bibbs/dm-dap-b/) | Device Management - Device Address Proxying - B | ❌ blocked: needs the router, and the table is not kept across a restart (stack #2032) - see [TODO.md](TODO.md) |
| [DM-DCC-B](https://bacnetstack.com/documentation/bibbs/dm-dcc-b/) | Device Management - DeviceCommunicationControl - B (extra, not required by B-DAP) | ✅ |

The stack implements DM-DDB-A, DM-LM-B and NM-RC-B; this example does not use
them yet, because they come with rebuilding it as a router.

The extra, DM-DCC-B, lets a management station tell the device to stop and
resume initiating messages
([DeviceCommunicationControl](https://bacnetstack.com/documentation/using-the-stack/device-communication-control/)).
A B-DAP does not have to support it. Section 5 of [`main.cpp`](main.cpp) is all
of it, so you can drop it if your device does not want it.

### Services (executed / B-side)

| Service | Notes |
|---------|-------|
| ReadProperty | Responds to property reads (DS-RP-B). |
| WriteProperty | Accepts writes to the commandable outputs' Present_Value (DS-WP-B). |
| Who-Is / I-Am | Answers Who-Is with I-Am, and broadcasts an I-Am on start-up (DM-DDB-B). |
| Who-Has / I-Have | Answers Who-Has with I-Have (DM-DOB-B). |
| DeviceCommunicationControl | Stops/resumes initiating messages, with an optional password (DM-DCC-B, extra). |

### Object types

| Object type | Instance | Name | Access |
|-------------|:--------:|------|--------|
| Device | 389021 | Chipkin Example B-DAP | - |
| Analog Input | 1 | Bronze | read-only |
| Binary Input | 1 | Emerald | read-only |
| Multi-State Input | 1 | Hot Pink | read-only |
| Analog Output | 1 | Chartreuse | writable (commandable) |
| Binary Output | 1 | Fuchsia | writable (commandable) |
| Multi-State Output | 1 | Indigo | writable (commandable) |
| Network Port | 1 | Vermilion | - |

Every required property of every object, and who answers it, is in
[docs/PICS.md](docs/PICS.md).

## Requires the CAS BACnet Stack (licensed product)

This example **builds against the CAS BACnet Stack, which is a commercial Chipkin
product** - it is not free or open source, and there is no public/trial build.
The stack is referenced here as the **private** git submodule
`submodules/cas-bacnet-stack`; you can only fetch and build it once you have a CAS
BACnet Stack license and access to that repository.

**To get the CAS BACnet Stack (and access to build this example), contact
Chipkin:** <https://store.chipkin.com/services/stacks/bacnet-stack> or
sales@chipkin.com.

You do not need a stack licence to *read* this example, or to run a
[prebuilt release binary](https://github.com/chipkin/BACnetProfileExample-B-DAP-CPP/releases).
The licence is what lets you *build* it - that is the part the stack submodule
gates.

## What's in this repository

This is a **self-contained** project. It ships:

- `main.cpp` - the example device.
- `common/` - the shared helper (UDP, callbacks, CLI, keyboard) vendored in.
- `CMakeLists.txt` - the build, the same on Windows, Linux, and macOS.
- `docs/PICS.md` - the conformance statement.
- `TODO.md` - known gaps: what stands between this example and a full B-DAP.
- `tests/` - the [Wire Tests](#wire-tests), and `wiretest/`, the shared Python
  harness they are written against (vendored, like `common/`).
- `submodules/cas-bacnet-stack/` - the **CAS BACnet Stack as a git submodule**
  (private; requires a license - see above). Its sources are compiled into the
  executable, so there is no library or DLL to build, ship, or install.

## Prerequisites

- A C++17 compiler (MSVC, GCC, or Clang).
- CMake >= 3.15.
- Git (to fetch the stack submodule).

### Windows

- **C++ compiler** - install
  [Visual Studio Community](https://visualstudio.microsoft.com/downloads/)
  (free) and select the **"Desktop development with C++"** workload.
- **CMake** - from <https://cmake.org/download/>, or `winget install Kitware.CMake`.

### Linux / macOS

- Debian/Ubuntu: `sudo apt install build-essential cmake git`
- macOS: `xcode-select --install` and `brew install cmake`

## Build

CMake only, and the same two commands on every platform:

```bash
git clone --recursive https://github.com/chipkin/BACnetProfileExample-B-DAP-CPP.git
cd BACnetProfileExample-B-DAP-CPP

cmake -B build -S .
cmake --build build --config Release
```

Already cloned without `--recursive`? Run `git submodule update --init --recursive`
first - the build needs the stack submodule.

> **The first build takes a few minutes** - it compiles the entire CAS BACnet
> Stack (~600 source files) into the executable. Rebuilds after that are
> incremental and take seconds.

If your CAS BACnet Stack lives somewhere other than the bundled submodule, point
CMake at it: `cmake -B build -S . -D CAS_STACK_DIR=/path/to/cas-bacnet-stack`.

More: [Building the examples](https://bacnetstack.com/documentation/getting-started/building-the-examples/)
and [stack presets](https://bacnetstack.com/documentation/configuration/presets/)
on bacnetstack.com. This example builds with the stack's default options. There
is no `STACK_OPTION_PROFILE_B_DAP` preset: a device proxies while its physical
router is enabled, which needs `STACK_OPTION_ROUTER_PHYSICAL` (the default
build has it). For a smaller build of
this example as it is today, choose the options yourself: ReadProperty,
WriteProperty and the discovery services, and the Analog, Binary and
Multi-State Input and Output and Network Port object types.

## Run

```bash
# Linux / macOS
./build/BACnetExampleBDAP

# Windows
.\build\Release\BACnetExampleBDAP.exe
```

Expected output:

```
BACnet B-DAP (Device Address Proxy) Example - C++ v1.2.0
CAS BACnet Stack version: 6.4.0.0
Common helper (common/) version: 3.7.0
FYI: Listening for BACnet/IP on UDP port 47808 (Network Port 1).
TX 21 bytes to 192.168.3.255:47808 (broadcast) (Network Port 1) - Unconfirmed: I-Am
FYI: Device 389021 ("Chipkin Example B-DAP") ready. Vendor ID 389. Press 'h' for help.
```

The `TX` line is the start-up I-Am the device broadcasts to announce itself. It
goes to the **local subnet broadcast** address (here `192.168.3.255`, computed
from the Network Port's interface), not the global `255.255.255.255`. As clients
talk to the device you'll see `RX ... bytes from ...` and `TX ... bytes to ...`
lines showing the traffic; a WriteProperty to an output also prints a line such
as `WriteProperty: Analog Output 1 (Chartreuse) <- 42.50 @ priority 8`.

The device listens on UDP **47808** (BACnet/IP). Allow that port through your
firewall. To use a different port, pass `--port` (see below).

> **A wall of red `Error:` lines at start-up is expected and is not your bug** -
> it is the stack's own debug logging (the device hearing its own broadcast I-Am,
> and a one-time BACnet/SC UUID notice). [TUTORIAL.md](TUTORIAL.md#troubleshooting)
> explains both. More: [Troubleshooting](https://bacnetstack.com/documentation/getting-started/troubleshooting/)
> and [debug logging](https://bacnetstack.com/documentation/using-the-stack/debug-logging/)
> on bacnetstack.com.

### Command-line options

| Option | Default | Meaning |
|--------|---------|---------|
| `--port <n>` | `47808` | UDP port to listen on (BACnet/IP). |
| `--deviceID <n>` | `389021` | The device's BACnet instance number (BACnet requires this to be configurable). |
| `--deviceName <text>` | `Chipkin Example B-DAP` | The Device object's `Object_Name`, 1..255 bytes, no control characters. It must be unique across the BACnet internetwork, so give every unit its own (BACnet requires it to be configurable, like the instance). An invalid value prints a warning and keeps the default. |
| `--dcc-password <string>` | `""` (none) | The password DeviceCommunicationControl requires. Empty accepts any request. It crosses the wire in plaintext: a guard against accidents, not security. |
| `--xml` | off | Print every received and sent BACnet message as an indented XML block instead of a one-line summary (very verbose; for protocol debugging). |
| `--help`, `-h` | - | Show usage and exit. |
| `--version` | - | Print the example, stack, and `common/` helper versions, then exit. |

### Interactive commands

While the example runs, these keys are available:

| Key | Action |
|-----|--------|
| `h` | Show the version information and this command list. |
| `q` | Quit. |
| up arrow | Increase Analog Input 1 (`Bronze`) by 1.1. |
| down arrow | Decrease Analog Input 1 (`Bronze`) by 1.1. |

The up/down keys change the live `Present_Value` of the analog input, so a client
re-reading it sees the new value.

## Verify

Use a BACnet client such as the
[**CAS BACnet Explorer**](https://store.chipkin.com/products/tools/cas-bacnet-explorer):

1. **Discover** - send a **Who-Is**. The device replies with **I-Am** from
   instance **389021** (vendor **389**). It also broadcasts an I-Am at start-up.
2. **Browse the object model** - the device shows eight objects: the Device
   (`Chipkin Example B-DAP`), three inputs, three outputs, and the Network Port (`Vermilion`).
   Reading the Device's `Object_List` returns all eight.
3. **Read the Device** - ReadProperty `389021` -> `Object_Name` returns
   `"Chipkin Example B-DAP"`; `Protocol_Revision` returns `30`; `Description` returns the
   profile description string.
4. **Read a sensor** - ReadProperty Analog Input `1` -> `Present_Value` returns
   `21.5`; `Units` returns `degrees-Celsius`; `Object_Name` returns `"Bronze"`.
5. **Command an output (the DS-WP-B test)** - ReadProperty Analog Output `1`
   -> `Present_Value` returns `20.0` (its `Relinquish_Default`, nothing commanded
   yet). Now **WriteProperty** Analog Output `1` `Present_Value` = `42.5` at
   priority `8`. Re-read `Present_Value`: it returns `42.5`, and
   `Priority_Array[8]` shows `42.5`. **WriteProperty** `Present_Value` = `NULL`
   at priority `8` to relinquish; `Present_Value` returns to `20.0`. Repeat for
   Binary Output `1` (`"Fuchsia"`, active/inactive) and Multi-State Output `1`
   (`"Indigo"`, state 1..3).
6. **Confirm the profile boundary** - a **WriteProperty** to a read-only *input*
   (e.g. Analog Input 1) is rejected. That is correct: inputs are sensors.
7. **Discover by object (DM-DOB-B)** - send a **Who-Has** naming Analog Input 1
   (`"Bronze"`). The device replies with **I-Have**. `Protocol_Services_Supported`
   read from the Device confirms `who-has` and `i-have` are both enabled.
8. **No proxying** - this example does not answer Who-Is on behalf of any
   other device, and its Network Port has no `Device_Address_Proxy_Enable`;
   see the Blocked Example note and [TODO.md](TODO.md).
9. **DeviceCommunicationControl** (the extra) `disable-initiation` -> accepted;
   the device still answers reads. (The plain `disable` is answered
   `service-request-denied` at Protocol_Revision >= 20 - a deprecation the
   stack applies, not a quirk of this example.)

For a property-by-property review against the conformance statement, see
[TUTORIAL.md](TUTORIAL.md).

## Wire Tests

The **Wire Tests** are the checks above, automated: Python scripts that start the
example and act as a BACnet client, talking to it over BACnet/IP (UDP) from
outside, as a real controller would. Python 3 standard library only.

| Script | What it proves |
|--------|----------------|
| `discovery_test.py` | Who-Is, the Device's `Object_List`, then for every object its `Property_List` and a ReadProperty of every property it lists - every read comes back as a value; an Error, Reject or Abort fails the run. |
| `dcc_test.py` | **The extra, DM-DCC-B.** Started with `--dcc-password`: a wrong or missing password is refused with `password-failure`, the deprecated `disable` with `service-request-denied`; `disable-initiation` and `enable` with the right password are accepted, and the device keeps answering reads and Who-Is. Started without it, no password is needed. |

Run them all:

```bash
python3 tests/run_wire_tests.py --exe build/BACnetExampleBDAP          # Linux/macOS
python tests\run_wire_tests.py --exe build\Release\BACnetExampleBDAP.exe   # Windows
```

It ends with `ALL WIRE TESTS PASSED` (exit 0). CI runs it on Linux after the
smoke test. [tests/README.md](tests/README.md) says what each check proves. They
do not test proxying: the device proxies nothing (see the Blocked Example note
at the top).

## The BACnet profile example series

<!-- PROFILE-TABLE:BEGIN (the same table is in every example repository: change them all together) -->
There is one example repository per standardized device profile in ASHRAE 135-2024 Annex L. An example marked ⛔ is blocked: the stack cannot yet perform that profile's function through its public API, and the example's README says what it does today. Pick the profile your device claims, then the language you build in. "Ask" means the example hasn't been built yet for that language - [contact Chipkin](https://store.chipkin.com/contact-us) if you need one.

### Controllers (Annex L.4)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-SS**](https://bacnetstack.com/documentation/profiles/b-ss/) Smart Sensor | [B-SS-CPP](https://github.com/chipkin/BACnetProfileExample-B-SS-CPP) | [B-SS-Node](https://github.com/chipkin/BACnetProfileExample-B-SS-Node) | [B-SS-CS](https://github.com/chipkin/BACnetProfileExample-B-SS-CS) | [B-SS-Rust](https://github.com/chipkin/BACnetProfileExample-B-SS-Rust) | [B-SS-Python](https://github.com/chipkin/BACnetProfileExample-B-SS-Python) | [B-SS-Go](https://github.com/chipkin/BACnetProfileExample-B-SS-Go) |
| [**B-SA**](https://bacnetstack.com/documentation/profiles/b-sa/) Smart Actuator | [B-SA-CPP](https://github.com/chipkin/BACnetProfileExample-B-SA-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ASC**](https://bacnetstack.com/documentation/profiles/b-asc/) Application Specific Controller | [B-ASC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ASC-CPP) | [B-ASC-Node](https://github.com/chipkin/BACnetProfileExample-B-ASC-Node) | [B-ASC-CS](https://github.com/chipkin/BACnetProfileExample-B-ASC-CS) | Ask | [B-ASC-Python](https://github.com/chipkin/BACnetProfileExample-B-ASC-Python) | Ask |
| [**B-AAC**](https://bacnetstack.com/documentation/profiles/b-aac/) Advanced Application Controller | [B-AAC-CPP](https://github.com/chipkin/BACnetProfileExample-B-AAC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-BC**](https://bacnetstack.com/documentation/profiles/b-bc/) Building Controller | [B-BC-CPP](https://github.com/chipkin/BACnetProfileExample-B-BC-CPP) | Ask | [B-BC-CS](https://github.com/chipkin/BACnetProfileExample-B-BC-CS) | Ask | [B-BC-Python](https://github.com/chipkin/BACnetProfileExample-B-BC-Python) | Ask |

### Life safety controllers (Annex L.5)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-LSC**](https://bacnetstack.com/documentation/profiles/b-lsc/) Life Safety Controller | [B-LSC-CPP](https://github.com/chipkin/BACnetProfileExample-B-LSC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ALSC**](https://bacnetstack.com/documentation/profiles/b-alsc/) Advanced Life Safety Controller | [B-ALSC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ALSC-CPP) | Ask | Ask | Ask | Ask | Ask |

### Access control controllers (Annex L.6)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-ACC**](https://bacnetstack.com/documentation/profiles/b-acc/) Access Control Controller | [B-ACC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ACC-CPP) ⛔ blocked on stack #2150, #2044 | Ask | Ask | Ask | Ask | Ask |
| [**B-AACC**](https://bacnetstack.com/documentation/profiles/b-aacc/) Advanced Access Control Controller | [B-AACC-CPP](https://github.com/chipkin/BACnetProfileExample-B-AACC-CPP) ⛔ blocked on stack #2150, #2044 | Ask | Ask | Ask | Ask | Ask |

### Lighting controllers (Annex L.11)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-LD**](https://bacnetstack.com/documentation/profiles/b-ld/) Lighting Device | [B-LD-CPP](https://github.com/chipkin/BACnetProfileExample-B-LD-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-LS**](https://bacnetstack.com/documentation/profiles/b-ls/) Lighting Supervisor | [B-LS-CPP](https://github.com/chipkin/BACnetProfileExample-B-LS-CPP) | Ask | Ask | Ask | Ask | Ask |

### Elevator controllers (Annex L.13)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-EM**](https://bacnetstack.com/documentation/profiles/b-em/) Elevator Monitor | [B-EM-CPP](https://github.com/chipkin/BACnetProfileExample-B-EM-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-EC**](https://bacnetstack.com/documentation/profiles/b-ec/) Elevator Controller | [B-EC-CPP](https://github.com/chipkin/BACnetProfileExample-B-EC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-AEC**](https://bacnetstack.com/documentation/profiles/b-aec/) Advanced Elevator Controller | [B-AEC-CPP](https://github.com/chipkin/BACnetProfileExample-B-AEC-CPP) | Ask | Ask | Ask | Ask | Ask |

### Authentication and authorization (Annex L.14)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-AS**](https://bacnetstack.com/documentation/profiles/b-as/) Authorization Server | [B-AS-CPP](https://github.com/chipkin/BACnetProfileExample-B-AS-CPP) ⛔ blocked on stack #2043 | Ask | Ask | Ask | Ask | Ask |

### Miscellaneous (Annex L.7, combinable with any one family)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-BBMD**](https://bacnetstack.com/documentation/profiles/b-bbmd/) Broadcast Management Device | [B-BBMD-CPP](https://github.com/chipkin/BACnetProfileExample-B-BBMD-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ACDC**](https://bacnetstack.com/documentation/profiles/b-acdc/) Access Control Door Controller | [B-ACDC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ACDC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ACCR**](https://bacnetstack.com/documentation/profiles/b-accr/) Access Control Credential Reader | [B-ACCR-CPP](https://github.com/chipkin/BACnetProfileExample-B-ACCR-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-RTR**](https://bacnetstack.com/documentation/profiles/b-rtr/) Router | [B-RTR-CPP](https://github.com/chipkin/BACnetProfileExample-B-RTR-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-GW**](https://bacnetstack.com/documentation/profiles/b-gw/) Gateway | [B-GW-CPP](https://github.com/chipkin/BACnetProfileExample-B-GW-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-DAP**](https://bacnetstack.com/documentation/profiles/b-dap/) Device Address Proxy | [B-DAP-CPP](https://github.com/chipkin/BACnetProfileExample-B-DAP-CPP) ⛔ blocked on stack #2032 | Ask | Ask | Ask | Ask | Ask |
| [**B-SCHUB**](https://bacnetstack.com/documentation/profiles/b-schub/) BACnet/SC Hub | [B-SCHUB-CPP](https://github.com/chipkin/BACnetProfileExample-B-SCHUB-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-GENERAL**](https://bacnetstack.com/documentation/profiles/b-general/) General device (Annex L.8) | *(satisfied by every example above)* | — | — | — | — | — |

### Operator interfaces and workstations (Annex L.1–L.3, L.9–L.10, L.12)

Client-side profiles.

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-OD**](https://bacnetstack.com/documentation/profiles/b-od/) Operator Display | [B-OD-CPP](https://github.com/chipkin/BACnetProfileExample-B-OD-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-OWS**](https://bacnetstack.com/documentation/profiles/b-ows/) Operator Workstation | planned | — | — | — | — | — |
| [**B-AWS**](https://bacnetstack.com/documentation/profiles/b-aws/) Advanced Operator Workstation | planned | — | — | — | — | — |
| [**B-XAWS**](https://bacnetstack.com/documentation/profiles/b-xaws/) Extended Advanced Operator Workstation | planned | — | — | — | — | — |
| [**B-LSAP**](https://bacnetstack.com/documentation/profiles/b-lsap/) Life Safety Annunciator Panel | planned | — | — | — | — | — |
| [**B-LSWS**](https://bacnetstack.com/documentation/profiles/b-lsws/) Life Safety Workstation | planned | — | — | — | — | — |
| [**B-ALSWS**](https://bacnetstack.com/documentation/profiles/b-alsws/) Advanced Life Safety Workstation | planned | — | — | — | — | — |
| [**B-ACSD**](https://bacnetstack.com/documentation/profiles/b-acsd/) Access Control Security Display | planned | — | — | — | — | — |
| [**B-ACWS**](https://bacnetstack.com/documentation/profiles/b-acws/) Access Control Workstation | planned | — | — | — | — | — |
| [**B-AACWS**](https://bacnetstack.com/documentation/profiles/b-aacws/) Advanced Access Control Workstation | planned | — | — | — | — | — |
| [**B-LOD**](https://bacnetstack.com/documentation/profiles/b-lod/) Lighting Operator Display | planned | — | — | — | — | — |
| [**B-ALWS**](https://bacnetstack.com/documentation/profiles/b-alws/) Advanced Lighting Workstation | planned | — | — | — | — | — |
| [**B-LCS**](https://bacnetstack.com/documentation/profiles/b-lcs/) Lighting Control Station | planned | — | — | — | — | — |
| [**B-ALCS**](https://bacnetstack.com/documentation/profiles/b-alcs/) Advanced Lighting Control Station | planned | — | — | — | — | — |
| [**B-ED**](https://bacnetstack.com/documentation/profiles/b-ed/) Elevator Display | planned | — | — | — | — | — |
| [**B-EWS**](https://bacnetstack.com/documentation/profiles/b-ews/) Elevator Workstation | planned | — | — | — | — | — |
| [**B-AEWS**](https://bacnetstack.com/documentation/profiles/b-aews/) Advanced Elevator Workstation | planned | — | — | — | — | — |

⛔ = Blocked Example (blocked on the named stack gap). "Ask" = not yet built for that language; contact Chipkin if you need it. Profile definitions: ANSI/ASHRAE 135-2024 Annex L, and each profile's page on <https://bacnetstack.com/profiles/>. BIBB definitions: Annex K. Get the stack: <https://store.chipkin.com/services/stacks/bacnet-stack>.
<!-- PROFILE-TABLE:END -->

## References

- **ANSI/ASHRAE Standard 135** (BACnet) - the protocol standard. Object model
  (Clause 12), services (Clause 15), BACnet/IP (Annex J), device profiles
  (Annex L). Purchase / preview via the [ASHRAE store](https://www.ashrae.org/technical-resources/standards-and-guidelines).
- **What is BACnet?** - the BACnet primer:
  <https://bacnetstack.com/documentation/getting-started/bacnet-primer/>.
- **CAS BACnet Stack documentation** - <https://bacnetstack.com/documentation/>.
- **CAS BACnet Stack** - product page:
  <https://store.chipkin.com/services/stacks/bacnet-stack>.
- **CAS BACnet Explorer** - client for testing this device:
  <https://store.chipkin.com/products/tools/cas-bacnet-explorer>.
- **B-RTR (Router) example** - a router built on the stack, the starting point
  for a B-DAP that proxies: <https://github.com/chipkin/BACnetProfileExample-B-RTR-CPP>.
- **Shared helper used by this example** - [`common/README.md`](common/README.md).

See also [TUTORIAL.md](TUTORIAL.md), [docs/PICS.md](docs/PICS.md),
[CHANGELOG.md](CHANGELOG.md) and [TODO.md](TODO.md) (known gaps).
