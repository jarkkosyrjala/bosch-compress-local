# Changelog

All notable changes to Bosch Compress Local are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## 0.5.0 - 2026-12-15

### Added

- Show **Heat produced today** in kWh on gateways that provide the
  `outputProduced` recording ([#5](https://github.com/jarkkosyrjala/bosch-compress-local/issues/5)).
  On some systems this reading covers only the auxiliary heater. Check it
  against the controller's total heat output before using it for daily COP.

## 0.4.1 - 2026-11-17

### Fixed

- Report invalid numeric readings, including missing temperature markers such as
  −3276.8 °C, as unknown. Readings recover on the next valid update. Existing
  history is unchanged ([#3](https://github.com/jarkkosyrjala/bosch-compress-local/issues/3)).
- Preserve sensor statistics metadata and writable limits even when the first
  reading is invalid. Diagnostics identify affected paths and reasons without
  exposing raw invalid values.

## 0.4.0 - 2026-11-15

### Changed

- **Requires Home Assistant Core 2026.11.0 or newer.** Upgrade Core first.
  For Core 2026.8.3–2026.10.x, stay on
  [v0.3.0](https://github.com/jarkkosyrjala/bosch-compress-local/releases/tag/v0.3.0).
- Migrate climate and water heater entities to Home Assistant's native
  temperature API. Home Assistant handles display and service conversions
  while Bosch readings and writes remain in Celsius. Existing entity IDs and
  controls are preserved ([#1](https://github.com/jarkkosyrjala/bosch-compress-local/issues/1)).

## 0.3.0 - 2026-08-28

### Added

- Public-release metadata, MIT license, release documentation, and automated
  Ruff, pytest, hassfest, and HACS validation.
- Hardware, credential, security, Energy dashboard, and troubleshooting guidance.
- Original project-owned integration icon and logo assets.
- Persistent capability discovery for arbitrary numbers of heating and domestic
  hot-water circuits, including installations with none.
- Config-flow, reauthentication, options-flow, unload, and reload test coverage.

### Changed

- Align package and integration versions and public repository links.
- Poll optional energy recordings only when the gateway supports them and their
  enabled entities need updates.
- Use Home Assistant's public entity naming behavior, sentence-case names, and
  standard water-heater operation semantics.
- Validate host authorities, normalize IPv6 addresses, and clarify that the local
  sticker access key is the access token rather than the numeric login name.

## 0.2.0 - 2026-08-28

### Added

- Native, mode-aware room-temperature targets for heating circuits.
- Native Extra Warm Water and domestic-hot-water program controls.
- Current-day compressor and auxiliary-heater energy sensors backed by Bosch
  hourly recordings.

### Changed

- Use only the Bosch IP module for controls and data; no supplemental MQTT
  hardware or cloud connection is required.

## 0.1.0 - 2026-08-27

### Added

- Initial local Bosch IP-module integration with capability discovery, climate,
  water-heater, setting, sensor, diagnostics, and config-flow support.
