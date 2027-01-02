<h1><img src="assets/logo.png" width="28" alt=""> groovelint for Home Assistant</h1>

**English** · [Deutsch](README.de.md)

[![CI](https://github.com/gbomacfly/ha-groovelint/actions/workflows/ci.yml/badge.svg)](https://github.com/gbomacfly/ha-groovelint/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/gbomacfly/ha-groovelint)](https://github.com/gbomacfly/ha-groovelint/releases)
[![Marketplace](https://img.shields.io/badge/Marketplace-add%20from%20link-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

This integration brings [groovelint](https://github.com/gbomacfly/groovelint) into Home Assistant: how many problems your music library has, whether a scan is running, and which previews wait for you.

![The integration in Home Assistant](assets/integration.png)

> [!WARNING]
> **Fully "vibe-coded".** All code, tests and texts here were written by an AI
> (Claude, Anthropic). **No human has reviewed the code line by line.** Use at your own
> risk, see [LICENSE](LICENSE).

## Requirements

- Home Assistant 2026.10 or newer
- A running [groovelint](https://gbomacfly.github.io/groovelint/), version 0.14 or newer, that Home Assistant can reach

## Installation

### With the Marketplace

[![Open this repository in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=gbomacfly&repository=ha-groovelint&category=integration)

1. Click the button. Or open **Settings > Marketplace**, click **Add from link** at the top right and enter `https://github.com/gbomacfly/ha-groovelint`.
2. Install **groovelint** and restart Home Assistant.

The Marketplace is part of Home Assistant since 2026.11 and replaces HACS. In Home Assistant 2026.10, open HACS, choose **Custom repositories** in the menu at the top right and add the same address with the type **Integration**.

### By hand

Copy the folder `custom_components/groovelint` into the folder `custom_components` of your Home Assistant configuration and restart Home Assistant.

## Setup

If groovelint runs as an app (add-on) in Home Assistant, it appears by itself under **Settings > Devices & services**. Click **Add** there.

Otherwise:

[![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=groovelint)

Click the button, or open **Settings > Devices & services > Add integration** and choose **groovelint**.

| Field | Meaning |
| ----- | ------- |
| Address | Where you open groovelint in the browser, for example `http://192.168.1.10:3230` |
| API key | Only needed if groovelint has a password. Create one in groovelint under **Settings → API** with the right **Start tasks**. With the right **Read**, the buttons do not work. |
| Check certificate | Only matters for `https`. Turn it off for a self-signed certificate. |

You can change all of this later with **Reconfigure**.

If a login such as Authelia stands in front of groovelint, use an address without it.

## Entities

| Entity | Content |
| ------ | ------- |
| Problems, Albums with problems | The result of the last scan |
| Waiting previews | Previews that nobody has applied yet, among the 100 newest changes |
| Busy, Progress | Whether a scan or another task is running, and how far it is |
| Errors | On if the last task had errors. The attribute `errors` lists the first ten. |
| Tracks, Albums, Artists, Genres, Size, Playing time | Your collection. The last four need the [statistics](https://github.com/gbomacfly/groovelint/blob/main/docs/GUIDE.md#statistics) of groovelint. |
| Rule … | How many problems one rule has found. These sensors are switched off at first. Turn on the ones you want. |
| Button **Scan now** | Starts a scan |
| Button **Back up now** | Makes a backup, if a folder for it is set up in groovelint |

Home Assistant asks groovelint every minute, and every 10 seconds while a task is running. Artists, genres, size and playing time are renewed after each task and every hour.

The integration changes no files. Previews are applied in groovelint.

## Example: a message after new problems

Replace `notify.mobile_app_phone` with the action of your device:

```yaml
alias: New problems in the music library
triggers:
  - trigger: state
    entity_id: sensor.groovelint_problems
    not_from: [unavailable, unknown]
    not_to: [unavailable, unknown]
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.state | int > trigger.from_state.state | int }}"
actions:
  - action: notify.mobile_app_phone
    data:
      title: groovelint
      message: "{{ trigger.to_state.state }} problems in the music library"
```

The entity ID depends on the language of Home Assistant. You find yours on the page of the integration.

## Problems

- **groovelint can't be reached:** Open the address in a browser. In a container, `localhost` means the container itself, so use the IP address of the server.
- **groovelint does not allow this name:** Without a password, groovelint only answers to IP addresses and names that it knows. Use the IP address, or add the name to [`GROOVELINT_HOSTS`](https://github.com/gbomacfly/groovelint/blob/main/docs/GUIDE.md#behind-a-reverse-proxy).
- **A button reports an error:** The key needs the right **Start tasks**. You can change it in groovelint, and the key stays the same.
- **Anything else:** Download the diagnostics on the page of the integration and open an [issue](https://github.com/gbomacfly/ha-groovelint/issues). They contain no addresses, keys or file names.

## Removal

Delete groovelint under **Settings > Devices & services**, then uninstall it in the Marketplace and restart Home Assistant.

## More

[Changes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Accessibility](ACCESSIBILITY.md) · [Code of conduct](CODE_OF_CONDUCT.md)

License: [Apache-2.0](LICENSE)
