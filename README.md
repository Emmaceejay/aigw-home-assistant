# AI Gateway devices for Home Assistant

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Emmaceejay&repository=aigw-home-assistant&category=integration)

Your DSGV Tech Solutions (AI Gateway) switches, lights, sockets, fans and sensors in Home Assistant, **straight
over your home network**: no gateway, no MQTT broker, no cloud and no account. Home Assistant finds
the devices by itself and switches them like a family member of your home does.

## What you get

| On the device | In Home Assistant |
|---|---|
| A light channel | `light` (on/off) |
| A socket channel | `switch` (outlet) |
| Any other channel | `switch` |
| A fan channel | `fan` (on/off) |
| Fan speed channels (an interlock group with a fan) | one `fan` with its speeds |
| Temperature, humidity, pressure, light, distance, level, power, energy, CO₂, dust | `sensor`, with units and device classes |
| Motion, presence, door, leak, rain, vibration, flame | `binary_sensor` |

Only the channels you share with Home Assistant show up. The device itself checks every command,
so Home Assistant can't switch anything you didn't share.

## Needs

- Home Assistant **2026.2** or newer, on the same network as the devices.
- ESP32 devices with firmware **0.9.0** or newer (sensors need **0.11.0**).
- The AI Gateway phone app, as the owner of the devices.

ESP8266 devices (ESP-01S, Sonoff Basic and other 1 MB boards) have no room for family members.
Connect those through MQTT instead: in the app, the device's page → **Setup** → **Home Assistant**.
Home Assistant's own MQTT integration then finds them.

## Install

**From the Marketplace** (Home Assistant 2026.11 and newer):

1. Click the **Open your Home Assistant instance** button above. Or, in Home Assistant: **Settings →
   Marketplace**, then add this repository from its link,
   `https://github.com/Emmaceejay/aigw-home-assistant`, as an **Integration**.
2. Open **AI Gateway devices** and click **Download**.
3. Restart Home Assistant.

**With HACS** (Home Assistant before 2026.11): HACS → ⋮ → **Custom repositories** → add
`https://github.com/Emmaceejay/aigw-home-assistant` as an **Integration**, then **Download** and
restart.

**By hand:** copy `custom_components/aigw` into your Home Assistant's `config/custom_components/`
folder, then restart.

## Connect

1. **In the app:** Settings → **People** → **Connect Home Assistant**. Choose the devices (or single
   channels) Home Assistant may switch, tap **Make the code** and confirm with your screen lock.
2. **In Home Assistant:** Settings → **Devices & services**. Your devices show up under
   **Discovered** (or use **Add integration** → **AI Gateway devices**). Click **Configure** and
   paste the code.

All devices in the code come in at once, as one entry for your home.

### Later

- **Add or take away devices:** in the app, People → **Home Assistant**, change the devices and
  **Save**. The devices learn the change when they're online. To get new devices into Home
  Assistant, tap **Copy the code** and paste it again (Add integration → AI Gateway devices): Home
  Assistant updates the entry it has.
- **A device gets a new address:** nothing to do. Home Assistant follows it on the network.
- **Disconnect Home Assistant:** in the app, People → Home Assistant → **Remove**. Each device
  forgets Home Assistant's key once it's online. Then delete the entry in Home Assistant.

## Privacy and security

- Everything stays on your home network. The integration never uses the internet.
- The code from the app holds Home Assistant's own key and the names and network IDs of the shared
  devices. It doesn't hold your owner keys. **Keep it private**: whoever has it can switch the
  shared devices from inside your network. If it leaks, remove Home Assistant in the app and
  connect it again.
- Home Assistant signs in to each device with a challenge (the key never travels over the
  network). With firmware 0.11.0 the sign-in is bound to Home Assistant's own address, so a false
  device on your network can't pass it on. The session is tied to Home Assistant's address and
  ends after 30 minutes unused.
- Home Assistant must reach the devices directly, without NAT. For Home Assistant in Docker, use
  host networking, as Home Assistant recommends.
- Found a security problem? See [SECURITY.md](SECURITY.md). Please don't open a public issue.

## Problems

- **"Discovered" doesn't show the device:** check it's on the same network and subnet as Home
  Assistant. Some routers block mDNS between Wi-Fi and wired: use **Add integration** instead; the
  code carries the addresses the app knew.
- **A device is "Unavailable":** it's off, out of Wi-Fi, or no longer shared with Home Assistant (in
  the app: People → Home Assistant).
- Issues: <https://github.com/Emmaceejay/aigw-home-assistant/issues>. Settings → System → Logs, and
  turn on debug logging for **AI Gateway devices**, helps a lot.
