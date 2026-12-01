# iPhone Fixer

A read-only, terminal-based iOS device dashboard powered by `libimobiledevice`.
It discovers connected iPhones, iPads, and iPod touches and displays details
that the device exposes without changing device state.

## Quick start

Requirements: Python 3.8+ and `libimobiledevice` (`idevice_id`, `ideviceinfo`).
On macOS, install with `brew install libimobiledevice`; on Linux use your
package manager. Unlock the device and accept the Trust This Computer prompt.

```bash
chmod +x iphone-fixer-detect.sh
./iphone-fixer-detect.sh
```

## Dashboard features

```bash
./iphone-fixer-detect.sh                         # all connected devices
./iphone-fixer-detect.sh --mask-serial            # privacy-friendly serials
./iphone-fixer-detect.sh --low-battery 20         # low-battery warnings
./iphone-fixer-detect.sh --watch                  # refresh the text dashboard
./iphone-fixer-detect.sh --watch --interval 5     # refresh every 5 seconds
./iphone-fixer-detect.sh --json                   # JSON for automation
./iphone-fixer-detect.sh --csv                    # CSV for spreadsheets
./iphone-fixer-detect.sh --udid DEVICE_UDID       # select one device
./bin/iphone-fixer doctor                         # diagnose local setup/device access
```

JSON/CSV are available on the full CLI's `info` and `report` commands too:

```bash
./bin/iphone-fixer report --json --mask-serial
./bin/iphone-fixer info --udid DEVICE_UDID --csv
python3 iphone_fixer/cli.py report --json | jq '.[].battery_percent'
```

The dashboard shows model identifiers, iOS/build, serial (maskable), battery,
charging, storage, SIM status, carrier, and available hardware/network fields.
Use `doctor` to check dependencies, USB discovery, and whether trusted device
information can be read. Missing values are shown as `Unavailable` in text and
`null` in JSON/CSV. Device models, CPU architecture, carrier, SIM state, Wi-Fi
state, and RAM may not be exposed consistently by iOS/libimobiledevice. RAM is
reported unavailable rather than guessed. The model-name lookup is intentionally
small; the product type remains the authoritative identifier.

Serial numbers, device names, and device IDs are identifying data. Review output
before sharing it; `--mask-serial` masks serials but leaves device IDs intact.

## Safety and scope

This project is a read-only information dashboard. It does not restore or
 downgrade firmware, jailbreak, bypass activation, write device settings, or
access private user content. It is inspired by the polished, menu-driven feel
of comprehensive device toolkits, but does not implement their modifying or
exploit-based capabilities.

## Commands

```bash
./bin/iphone-fixer --help
./bin/iphone-fixer list-devices
./bin/iphone-fixer status
./bin/iphone-fixer info
./bin/iphone-fixer report
./bin/iphone-fixer doctor
```

`report --watch` refreshes text output every 3 seconds by default. JSON and CSV
are snapshot formats and cannot currently be combined with watch mode. Commands
only read device information through `libimobiledevice`.

## Project layout

```text
iPhone-Fixer/
├── bin/iphone-fixer
├── iphone_fixer/cli.py
├── iphone_fixer/device.py
├── iphone-fixer-detect.sh
└── README.md
```
