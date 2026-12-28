# Security

## Reporting a problem

Please **don't open a public issue** for a security problem. Report it privately instead:
**Security → Report a vulnerability** on this repository
(<https://github.com/Emmaceejay/aigw-home-assistant/security/advisories/new>).

Say what you found, how to reproduce it, and which versions of the integration and of the device
firmware you used. We aim to answer within 7 days. Fixes for a confirmed problem are released as
soon as they're ready, and the advisory is published with the fix.

## Supported versions

Only the latest release gets security fixes. Update through the Marketplace (or HACS).

## What the integration does

- It talks only to devices on your local network, over their local API. It never connects to the
  internet and has no Python dependencies beyond Home Assistant itself.
- It signs in to each device as a member of your home: a challenge signed with HMAC-SHA256 using
  the member's key, bound to Home Assistant's own address (firmware 0.11.0). The key itself is
  never sent over the network. Sessions are tied to Home Assistant's IP address and end after 30
  minutes unused.
- The member key from the app's code is kept in Home Assistant's config entry storage
  (`.storage/core.config_entries`), like every integration's credentials. Protect your Home
  Assistant backups accordingly.
- The device enforces what's shared: a member can't read or switch channels it wasn't given, and
  can't change any settings.

## Known limits

- The local API is plain HTTP on your network, as for the phone app at home. Commands and states
  can be seen by someone already on your network; the key and owner settings can't.
- Devices with firmware older than 0.11.0 don't bind the sign-in to Home Assistant's address.
  With those, someone already on your network who pretends to be one of your devices (a false mDNS
  announcement) could pass Home Assistant's sign-in on to the real device. Update the devices: from
  0.11.0 the device checks the signature against the address it really comes from. Home
  Assistant then refuses to sign when the device sees it at another address, and never signs a
  device the old way again once it has bound.
- Because of that check, Home Assistant must reach the devices without NAT (for Home Assistant in
  Docker: host networking, as Home Assistant recommends).
