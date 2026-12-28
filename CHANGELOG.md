# Changes

## 0.1.0

First version.

- Finds AI Gateway devices on the home network by itself (mDNS, `_aigw._tcp`).
- Set up with the code from the AI Gateway app (People → Connect Home Assistant). One entry per
  home; pasting a newer code updates it.
- Lights, switches and outlets, fans (with speed groups), sensors and binary sensors.
- Follows devices to new addresses by itself.
- Signs in bound to Home Assistant's own address with devices on firmware 0.11.0, and never the
  old way again once a device has bound: a false device on the network gets nothing.
