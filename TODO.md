# TODO - known gaps

At v1.1.1, CAS BACnet Stack `6.x` @ `1e7dffe2b` (6.0.23). Re-check every entry
whenever the stack version changes.

**This is a Blocked Example.** What a B-DAP is for, answering a Who-Is with an
I-Am on behalf of each device on a proxied network (DM-DAP-B, ANSI/ASHRAE
135-2024 Annex L.7.7, clause 19.9), needs items 1 and 2. Item 1 is work in this
repository; item 2 is a part of the stack that is not on its public API yet.
The README's Blocked Example note describes what the example does today.

What B-DAP requires (Annex L.7): DS-RP-B, DS-WP-B, DM-DDB-A, DM-DDB-B,
DM-DOB-B, DM-LM-B, NM-RC-B and DM-DAP-B. This example implements DS-RP-B,
DS-WP-B, DM-DDB-B and DM-DOB-B.

(The 135-2024 Annex L.7 table prints the proxying BIBB as "DM-DAB-B". Annex K
defines no BIBB by that name; K.5.37 DM-DAP-B, Device Address Proxying, is the
one that matches the profile.)

## 1. This example is not a router (NM-RC-B, DM-DAP-B, DM-DDB-A, DM-LM-B)

- **What:** the CAS BACnet Stack proxies while the device is a router: its
  router is enabled (`BACnetStack_AddRouterPort()` for two or more ports, then
  `BACnetStack_SetRouterEnabled()`), and a port proxies when it has a network
  number, `Device_Address_Proxy_Enable` TRUE and a non-zero
  `Device_Address_Proxy_Timeout`. The Device then has
  `Device_Address_Proxy_Table` and `Max_Proxied_I_Ams_Per_Second`. This example
  has one BACnet/IP port and does not route, so none of that switches on: its
  Device and Network Port list none of the proxy properties, and it answers a
  Who-Is only for itself.
- **Next step:** rebuild the example on
  [B-RTR-CPP](https://github.com/chipkin/BACnetProfileExample-B-RTR-CPP): two
  ports, the router enabled, `Device_Address_Proxy_Enable` TRUE on the proxied
  port. Enable AddListElement / RemoveListElement (DM-LM-B: a client edits the
  proxy table) and send Who-Is (DM-DDB-A). Add a Wire Test with a Python client
  on one network and a device on the proxied one, which must be found through
  the proxy. The commandable outputs (and the README section on them) can
  then go, if the router's own writable properties, such as
  `Device_Address_Proxy_Enable`, demonstrate DS-WP-B.
- **Routing reference:**
  <https://bacnetstack.com/documentation/data-links/overview/> and
  <https://bacnetstack.com/documentation/api-reference/routing/>.

## 2. The proxy table is not kept across a restart (DM-DAP-B)

Tracked by the stack team as stack #2032 (still open at 6.1.2).

- **What:** the stack builds `Device_Address_Proxy_Table` from the I-Ams it
  hears, and no function on its public API lets the application save the table
  and restore it after a restart.
- **No workaround in this repository:** the example uses only the stack's
  public API.
- **When it is fixed:** with item 1 done, save the table and restore it at
  start-up, claim DM-DAP-B and B-DAP, and remove the Blocked Example note.
