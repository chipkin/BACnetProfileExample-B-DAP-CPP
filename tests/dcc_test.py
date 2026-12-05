#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
# Public-domain example code (CC0) - see ../LICENSE.
"""B-DAP Wire Test: DeviceCommunicationControl, with a password (DM-DCC-B - an extra).

    python3 tests/dcc_test.py [--exe build/BACnetExampleBDAP] [--port 47821]

B-DAP does not require DM-DCC-B; this example carries it as an extra (main.cpp
section 5). Cl. 16.1.1.3.1: "If the 'Password' parameter is invalid or absent when a
password is required ... an Error-PDU with 'Error Class' = SECURITY and 'Error Code' =
PASSWORD_FAILURE shall be issued." Cl. 16.1.2: with DISABLE_INITIATION "the responding
BACnet-user shall discontinue the initiation of messages except for I-Am requests
issued in accordance with the Who-Is service procedure" - it stops initiating, and
keeps answering. The plain DISABLE (stop answering too) is deprecated, and a device at
Protocol_Revision 30 refuses it.

This device initiates nothing after its start-up I-Am, so there is no message for the
test to watch stop. What it checks is what a management station sees:

    1. When it fails: DISABLE_INITIATION with a wrong password, and with none ->
       SECURITY / PASSWORD_FAILURE each time; the deprecated DISABLE with the right
       password -> SERVICES / SERVICE_REQUEST_DENIED. The device still answers.
    2. DISABLE_INITIATION with the right password -> SimpleACK, and the console says
       so; a ReadProperty and a Who-Is are still answered ("disable initiation", not
       "disable").
    3. ENABLE with the right password -> SimpleACK; the device answers as before.
    4. Started without --dcc-password, the device requires none: a request with no
       password is accepted.

Exit code 0 = every check passed.
"""
import argparse
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY))

import wiretest  # noqa: E402  (the vendored harness at the repository root)
from wiretest import alarm, record  # noqa: E402

# Match main.cpp.
DEVICE_INSTANCE = 389021
ANALOG_INPUT = (wiretest.OBJECT_TYPE_ANALOG_INPUT, 1)   # "Bronze"

PASSWORD = "olive"   # started with --dcc-password olive
DCC_DISABLE = 1      # deprecated (cl. 16.1.1.1.2); wiretest names only ENABLE and DISABLE_INITIATION
ERROR_CODE_SERVICE_REQUEST_DENIED = 29
SECURITY_PASSWORD_FAILURE = (alarm.ERROR_CLASS_SECURITY, alarm.ERROR_CODE_PASSWORD_FAILURE)
SERVICES_SERVICE_REQUEST_DENIED = (alarm.ERROR_CLASS_SERVICES, ERROR_CODE_SERVICE_REQUEST_DENIED)


def parser():
    arguments = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arguments.add_argument("--exe", default=str(wiretest.default_exe(REPOSITORY, "BACnetExampleBDAP")),
                           help="path to BACnetExampleBDAP (default: build/BACnetExampleBDAP)")
    arguments.add_argument("--port", type=int, default=47821,
                           help="the B-DAP device's UDP port (default 47821)")
    return arguments


def dcc(client, port, enable_disable, password=None):
    return client.request(lambda invoke_id: alarm.device_communication_control_request(
        invoke_id, enable_disable, password), port, timeout=2.0)


def answers(client, port):
    """True if the device still answers a ReadProperty (Analog Input 1 Present_Value)."""
    answer = client.read_property(port, *ANALOG_INPUT, wiretest.PROPERTY_PRESENT_VALUE, timeout=2.0)
    return answer.answered and answer.frame.pdu_type == wiretest.PDU_COMPLEX_ACK


def who_is(client, port, attempts=3):
    """Who-Is for this one device, unicast; the I-Am frame that comes back, or None.
    Who-Is is unconfirmed, so it is sent again, with a [RETRY] line, if no I-Am comes."""
    for attempt in range(attempts):
        if attempt:
            print("[RETRY] Who-Is got no I-Am in 1.0 s - sent again", flush=True)
        client.frames.clear()
        client.send(wiretest.bvlc(wiretest.npdu(wiretest.who_is(DEVICE_INSTANCE, DEVICE_INSTANCE))), port)
        frame = client.wait_for(lambda candidate: wiretest.i_am_device_instance(candidate.payload) == DEVICE_INSTANCE,
                                1.0)
        if frame is not None:
            return frame
    return None


def with_password(args, client):
    example = wiretest.start(args.exe, ["--port", args.port, "--dcc-password", PASSWORD], "B-DAP")
    try:
        record("Started with --dcc-password: the console says a password is required (and not what it is)",
               "requires a password (--dcc-password)" in example.output() and PASSWORD not in example.output())

        # 1. When it fails.
        answer = dcc(client, args.port, alarm.DCC_DISABLE_INITIATION, "wrong")
        record("When it fails: DISABLE_INITIATION, wrong password -> SECURITY / PASSWORD_FAILURE",
               answer.error == SECURITY_PASSWORD_FAILURE, answer.describe())
        answer = dcc(client, args.port, alarm.DCC_DISABLE_INITIATION)
        record("When it fails: DISABLE_INITIATION, no password -> SECURITY / PASSWORD_FAILURE",
               answer.error == SECURITY_PASSWORD_FAILURE, answer.describe())
        answer = dcc(client, args.port, DCC_DISABLE, PASSWORD)
        record("When it fails: DISABLE (deprecated), right password -> SERVICES / SERVICE_REQUEST_DENIED",
               answer.error == SERVICES_SERVICE_REQUEST_DENIED, answer.describe())
        record("... and after the refusals the device still answers a ReadProperty", answers(client, args.port))

        # 2. Disable initiation: still answering.
        answer = dcc(client, args.port, alarm.DCC_DISABLE_INITIATION, PASSWORD)
        record("DISABLE_INITIATION with the right password -> SimpleACK",
               answer.answered and answer.frame.pdu_type == wiretest.PDU_SIMPLE_ACK, answer.describe())
        record("... the console shows the request", "DeviceCommunicationControl: disable-initiation" in example.output())
        record("... a ReadProperty is still answered", answers(client, args.port))
        record("... a Who-Is is still answered with an I-Am (cl. 16.1.2 exempts it)",
               who_is(client, args.port) is not None)

        # 3. Enable.
        answer = dcc(client, args.port, alarm.DCC_ENABLE, PASSWORD)
        record("ENABLE with the right password -> SimpleACK",
               answer.answered and answer.frame.pdu_type == wiretest.PDU_SIMPLE_ACK, answer.describe())
        record("... the console shows the request", "DeviceCommunicationControl: enable" in example.output())
        record("... and the device answers a ReadProperty", answers(client, args.port))
    finally:
        example.stop()
        if not all(wiretest.results.RESULTS):
            example.keep_log()


def without_password(args, client):
    example = wiretest.start(args.exe, ["--port", args.port], "B-DAP")
    try:
        answer = dcc(client, args.port, alarm.DCC_ENABLE)
        record("Started without --dcc-password: ENABLE with no password -> SimpleACK (none required)",
               answer.answered and answer.frame.pdu_type == wiretest.PDU_SIMPLE_ACK, answer.describe())
    finally:
        example.stop()
        if not all(wiretest.results.RESULTS):
            example.keep_log()


def main():
    args = parser().parse_args()
    client = wiretest.Client(retries=3)
    try:
        with_password(args, client)
        without_password(args, client)
    finally:
        client.close()
    return wiretest.summary()


if __name__ == "__main__":
    sys.exit(main())
