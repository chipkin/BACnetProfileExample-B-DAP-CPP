# AGENTS.md

Guidance for AI coding agents working in this repository. See
<https://agents.md/> for the format. Human contributors should read
[README.md](README.md) first, then [TUTORIAL.md](TUTORIAL.md).

## What this project is

A **tutorial** C++ example that implements the BACnet **B-DAP (Device Address Proxy)**
device profile using the CAS BACnet Stack. It is one of a series - one git repo
per BACnet profile. B-DAP requires eight BIBBs (Annex L.7, and the stack's
`docs/_manual/data/profile-bibb-matrix.json`): DS-RP-B, DS-WP-B, DM-DDB-A,
DM-DDB-B, DM-DOB-B, DM-LM-B, NM-RC-B and DM-DAP-B. This example implements
DS-RP-B, DS-WP-B, DM-DDB-B and DM-DOB-B: three read-only sensor inputs plus
three commandable output objects (WriteProperty, DS-WP-B), the object model
of B-SA-CPP. It is a **Blocked Example**: the stack (6.3.0) proxies only on a
device whose physical router is enabled with two or more ports
(`CASBACnetStackDLL.h`, the `BACnetStackSetting` DAB comment), this example
is not a router yet, and keeping the proxy table over a restart still needs
stack #2032. See `TODO.md` and do not add fake/stubbed support for proxying. The top priority is that
the code reads like a tutorial a customer can learn from and copy-paste.
Favour clarity over cleverness.

## Layout

This repository is self-contained:

- `main.cpp` - the example device.
- `common/` - the shared helper (vendored).
- `README.md` - what this example is. Keep it short and about THIS example only.
- `TUTORIAL.md` - how to extend and review the example. Long-form material that
  would bloat the README belongs here.
- `docs/PICS.md` - the Protocol Implementation Conformance Statement. Its
  objects-and-properties section is GENERATED from `docs/objects.json`; do not
  hand-edit between the `OBJECTS-PROPERTIES` markers.
- `docs/objects.json` - the input to that generator. Update it in the same change
  as any `main.cpp` change that adds an object or a `GetProperty*` branch.
- `TODO.md` - the known gaps (the router rebuild, and stack #2032); keep it
  current when the stack gains the missing export.
- `submodules/cas-bacnet-stack/` - the **CAS BACnet Stack** as a git submodule
  (private; compiled from source). After cloning, run
  `git submodule update --init --recursive`.

The `PROFILE-TABLE` block in README.md is also generated, from the example-series
repository's `docs/profile-table.md`. Edit it there, not here.

## Build

Plain CMake, identical on every platform, in the adapter's default SOURCE mode
(the stack's sources are compiled into the executable - no prebuilt library, no
DLL, no per-platform pre-step):

```bash
git submodule update --init --recursive   # once, if not cloned with --recursive
cmake -B build -S .
cmake --build build --config Release
```

The first build compiles the whole stack (~600 files) and takes a few minutes;
rebuilds after that are incremental and fast. Use `-D CAS_STACK_DIR=...` only if
your stack lives outside the bundled submodule. Do not reintroduce a link-mode
flag or a series-root build script into the documented build: a customer
downloads this repository on its own and must be able to build it with the two
commands above.

## Run

```bash
./build/BACnetExampleBDAP [--port 47808] [--deviceID 389021] [--deviceName <text>] [--dcc-password <string>] [--xml]   # Linux/macOS
.\build\Release\BACnetExampleBDAP.exe [--port 47808] [--deviceID 389021] [--deviceName <text>] [--dcc-password <string>] [--xml]   # Windows
```

Interactive keys while running: `h` help, `q` quit, up/down nudge Analog Input 1.

## Conventions

- Device is named "Chipkin Example B-DAP"; objects use the series' colour names; vendor id 389.
- Implement **only** the services and objects the B-DAP profile requires (today
  DS-RP-B, DS-WP-B, DM-DDB-B, DM-DOB-B; DM-DDB-A, DM-LM-B, NM-RC-B and
  DM-DAP-B are documented as not implemented) - but expose **every required
  property** of each object for Protocol_Revision 30.
  The one exception is DM-DCC-B (DeviceCommunicationControl, `main.cpp`
  section 5), an extra every example in the series carries; README and PICS
  mark it "not required by B-DAP".
- Keep internal stack names (source files, internal issue history, test-tool
  runs) out of README, TODO, PICS and code comments; customers cannot see them.
  Private stack issues are named "stack #NNNN", never linked.
- Outputs are **commandable**: store the 16-slot `Priority_Array` +
  `Relinquish_Default` in the app (the `Commandable` struct); let the stack
  resolve `Present_Value`. Writes land via the `SetProperty*` callbacks (value)
  and `SetPropertyNull` (relinquish).
- Match the surrounding code style: `const`-correct parameters, check every stack
  return value, keep `main.cpp` linear and well-commented.
- **Never edit `common/` in this repo alone** - it is a vendored copy shared by
  every example in the series, with its own version (`COMMON_VERSION`) and
  changelog (`common/CHANGELOG.md`). To change it: edit, bump the version, add
  a changelog entry, then re-copy `common/` into every example repository.

## How to verify a change

The Wire Tests in `tests/` automate part of this (README "Wire Tests"): discovery
and DeviceCommunicationControl -
`python3 tests/run_wire_tests.py --exe build/BACnetExampleBDAP`. Run them after any
change. Beyond them, verification is behavioural:

1. Build, then run one instance on a clear UDP port.
2. With a BACnet client (e.g. the CAS BACnet Explorer), send **Who-Is** and
   confirm **I-Am** from the device instance.
3. **ReadProperty** every required property of every object and confirm the
   values; confirm `Protocol_Revision` is 30 and `Object_List` lists all objects.
4. **WriteProperty** a commandable output's `Present_Value` at a priority, re-read
   it (and its `Priority_Array`), then write NULL to relinquish and confirm it
   falls back to `Relinquish_Default`. Confirm a write to a read-only input is
   rejected, and confirm an out-of-range write (e.g. Binary Output value `2`)
   is rejected with `value-out-of-range`.
5. If you changed the objects or their properties, regenerate `docs/PICS.md`
   (`python tools/gen-objects-properties.py BACnetProfileExample-B-DAP-CPP` from
   the series root) and confirm no row comes out flagged with ⚠.

## Where the code came from

Copy-source bookkeeping, kept here rather than in the customer-facing files:
`main.cpp` started from B-SA-CPP (the sensor inputs, the commandable outputs
and the `Commandable` struct), with B-SA's actuator simulation left out.
`tests/discovery_test.py` was copied from B-SS-CPP; only the device instance,
executable name, port and expected objects differ.

## Releasing

Bump `APP_VERSION` in `main.cpp` and add an entry to [CHANGELOG.md](CHANGELOG.md),
then tag `vX.Y.Z`. The GitHub Actions workflow builds and publishes the release.

## License

See [LICENSE](LICENSE). The CAS BACnet Stack is a separate, commercially
licensed product and is not covered by it.
