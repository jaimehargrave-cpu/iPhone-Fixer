# iPhone Fixer

A read-only, terminal-based iOS device dashboard powered by `libimobiledevice`.
It discovers connected iPhones, iPads, and iPod touches and displays supported
device details without changing device state.

## Quick start

Requirements: Python 3.8+ and `libimobiledevice` (`idevice_id`, `ideviceinfo`).
On macOS: `brew install libimobiledevice`. On Linux, use your distribution's
package manager. Unlock the phone and accept the Trust This Computer prompt.

```bash
chmod +x iphone-fixer-detect.sh
./iphone-fixer-detect.sh
```

## Dashboard features

```bash
./iphone-fixer-detect.sh                         # all devices
./iphone-fixer-detect.sh --mask-serial            # privacy-friendly serials
./iphone-fixer-detect.sh --low-battery 20         # low-battery warnings
./iphone-fixer-detect.sh --watch                  # refresh dashboard
./iphone-fixer-detect.sh --watch --interval 5     # refresh every 5 seconds
./iphone-fixer-detect.sh --json                   # JSON
./iphone-fixer-detect.sh --csv                    # CSV
./iphone-fixer-detect.sh --udid DEVICE_UDID       # select one device
./bin/iphone-fixer doctor                         # diagnose setup/device access
```

Full CLI examples:

```bash
./bin/iphone-fixer report --json --mask-serial
./bin/iphone-fixer info --udid DEVICE_UDID --csv
python3 iphone_fixer/cli.py report --json
```

The report includes model/class and product identifiers, iOS/build, serial,
battery, charging, storage, SIM state, carrier, cellular, and exposed hardware
network fields. RAM is not available consistently through `ideviceinfo`, so it
is reported as unavailable instead of guessed. The model lookup is intentionally
small and product type remains authoritative.

Serial numbers and device IDs are identifying data. Review reports before
sharing; `--mask-serial` masks serials but leaves device IDs unchanged.

## Safety and scope

This project is read-only. It does not restore or downgrade firmware, jailbreak,
bypass activation, write device settings, or access private user content. The
menu-inspired dashboard is a presentation layer, not an implementation of
Legacy iOS Kit's modifying/exploit features.

## Commands

```bash
./bin/iphone-fixer --help
./bin/iphone-fixer list-devices
./bin/iphone-fixer status
./bin/iphone-fixer info
./bin/iphone-fixer report
./bin/iphone-fixer doctor
```

Watch mode refreshes text output every 3 seconds by default. JSON and CSV are
snapshot formats and cannot be combined with watch mode. Missing values are
`Unavailable` in text and `null` in JSON/CSV.
