"""Command-line interface for the read-only iPhone Fixer utility."""

import argparse
import csv
import datetime
import json
import os
import sys
import time
from typing import Optional, Sequence

from device import (
    DeviceError,
    connected_devices,
    device_info,
    require_tool,
    select_device,
)


MODEL_NAMES = {
    "iPhone8,1": "iPhone 6s",
    "iPhone13,2": "iPhone 12",
}

REPORT_FIELDS = [
    "device_id", "status", "device_name", "device_class", "product_type",
    "model_name", "ios_version", "build", "serial_number", "hardware_model",
    "cpu_architecture", "ram_bytes", "sim_status", "sim_connected", "carrier",
    "cellular_technology", "wifi_status", "battery_percent", "charging",
    "external_power", "storage_total_bytes", "storage_available_bytes",
]


def _add_output_options(parser: argparse.ArgumentParser) -> None:
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--json", action="store_true", help="Output JSON")
    group.add_argument("--csv", action="store_true", help="Output CSV")
    parser.add_argument(
        "--mask-serial", action="store_true",
        help="Mask all but the last four serial-number characters",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iphone-fixer",
        description="A colorful, read-only dashboard for connected iOS devices.",
    )
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("list-devices", help="List connected device IDs")
    subparsers.add_parser("status", help="Show the number of connected devices")

    info_parser = subparsers.add_parser("info", help="Show information for one device")
    info_parser.add_argument("--udid", help="Device ID to query")
    _add_output_options(info_parser)

    report_parser = subparsers.add_parser(
        "report", help="Show information for all connected devices"
    )
    report_parser.add_argument("--udid", help="Show only the device with this ID")
    _add_output_options(report_parser)
    report_parser.add_argument(
        "--watch", action="store_true", help="Refresh the text dashboard continuously"
    )
    report_parser.add_argument(
        "--interval", type=float, default=3.0,
        help="Seconds between refreshes in watch mode (default: 3)",
    )
    report_parser.add_argument(
        "--low-battery", type=int, metavar="PERCENT",
        help="Show a warning when battery is at or below this percentage",
    )
    subparsers.add_parser("doctor", help="Check local tools, USB detection, and device access")
    return parser


def _as_int(value: Optional[str]) -> Optional[int]:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _as_bool(value: Optional[str]) -> Optional[bool]:
    if value is None:
        return None
    normalized = value.strip().lower()
    if normalized in ("true", "yes", "1"):
        return True
    if normalized in ("false", "no", "0"):
        return False
    return None


def _sim_connected(status: Optional[bool]) -> str:
    if status is None:
        return "Unknown / not exposed"
    return "Yes" if status else "No"


def _report_data(udid: str, mask_serial: bool = False) -> dict:
    info = device_info(udid)
    serial = info["Serial number"]
    if mask_serial and serial:
        serial = "*" * max(0, len(serial) - 4) + serial[-4:]
    product_type = info["Product type"]
    return {
        "device_id": udid,
        "status": "Connected",
        "device_name": info["Device"],
        "device_class": info["Device class"],
        "product_type": product_type,
        "model_name": MODEL_NAMES.get(product_type),
        "ios_version": info["iOS version"],
        "build": info["Build"],
        "serial_number": serial,
        "hardware_model": info["Hardware model"],
        "cpu_architecture": info["CPU architecture"],
        "ram_bytes": info["RAM bytes"],
        "sim_status": info["SIM status"],
        "sim_connected": info["SIM connected"],
        "carrier": info["Carrier"],
        "cellular_technology": info["Cellular technology"],
        "wifi_status": info["Wi-Fi status"],
        "battery_percent": _as_int(info["Battery level"]),
        "charging": _as_bool(info["Charging"]),
        "external_power": _as_bool(info["External power"]),
        "storage_total_bytes": _as_int(info["Total storage bytes"]),
        "storage_available_bytes": _as_int(info["Available storage bytes"]),
    }


def _storage_summary(data: dict) -> str:
    total = data.get("storage_total_bytes")
    available = data.get("storage_available_bytes")
    if not isinstance(total, int) or not isinstance(available, int) or total <= 0:
        return "Unavailable"
    used = max(0, total - available)
    return "{:.1f} GB total, {:.1f} GB free ({:.0f}% used)".format(
        total / 1e9, available / 1e9, used * 100 / total
    )


def _display(value: object) -> str:
    if value is None or value == "":
        return "Unavailable"
    if value is True:
        return "Yes"
    if value is False:
        return "No"
    return str(value)


def _render_text(devices: list, low_battery: Optional[int] = None) -> None:
    print("╭─ IPHONE FIXER · DEVICE DASHBOARD ─────────────────────────╮")
    print("│ Read-only diagnostics · {} device(s) connected".format(len(devices)))
    print("╰───────────────────────────────────────────────────────────╯")
    for index, data in enumerate(devices):
        if index:
            print("\n" + "─" * 61)
        title = data.get("device_name") or data.get("model_name") or "iOS device"
        print("\n▸ {}  [{}]".format(title, data["device_id"]))
        rows = [
            ("Model", "{} ({})".format(
                _display(data.get("model_name")), _display(data.get("product_type"))
            )),
            ("iOS", "{} · build {}".format(
                _display(data.get("ios_version")), _display(data.get("build"))
            )),
            ("Serial", _display(data.get("serial_number"))),
            ("Hardware / CPU", "{} / {}".format(
                _display(data.get("hardware_model")),
                _display(data.get("cpu_architecture")),
            )),
            ("RAM", "Not exposed by ideviceinfo"),
            ("Battery", "{}{} · charging {} · external power {}".format(
                _display(data.get("battery_percent")),
                "%" if data.get("battery_percent") is not None else "",
                _display(data.get("charging")),
                _display(data.get("external_power")),
            )),
            ("Storage", _storage_summary(data)),
            ("SIM connected?", _sim_connected(data.get("sim_connected"))),
            ("SIM / carrier", "{} / {}".format(
                _display(data.get("sim_status")), _display(data.get("carrier"))
            )),
            ("Cellular / Wi-Fi", "{} / {}".format(
                _display(data.get("cellular_technology")),
                _display(data.get("wifi_status")),
            )),
            ("Status", data.get("status", "Unknown")),
        ]
        for label, value in rows:
            print("  {:<18} {}".format(label, value))
        battery = data.get("battery_percent")
        if low_battery is not None and battery is not None and battery <= low_battery:
            print("  ⚠ LOW BATTERY       {}% is at/below {}%".format(battery, low_battery))


def _render_csv(devices: list) -> None:
    writer = csv.DictWriter(sys.stdout, fieldnames=REPORT_FIELDS, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(devices)


def _collect(devices: list, mask_serial: bool = False) -> tuple:
    results = []
    failed = False
    for udid in devices:
        try:
            results.append(_report_data(udid, mask_serial=mask_serial))
        except DeviceError as exc:
            failed = True
            results.append({"device_id": udid, "status": "Error", "error": str(exc)})
    return results, failed


def _doctor() -> int:
    print("IPHONE FIXER · DOCTOR\n")
    checks = []
    for tool in ("python3", "idevice_id", "ideviceinfo"):
        try:
            require_tool(tool) if tool != "python3" else None
            available = tool == "python3" or True
            checks.append((tool, available, "available"))
        except DeviceError as exc:
            checks.append((tool, False, str(exc)))
    for name, ok, detail in checks:
        print("[{}] {} — {}".format("OK" if ok else "MISSING", name, detail))

    try:
        devices = connected_devices()
        print("[{}] USB discovery — {} device(s) found".format(
            "OK" if devices else "CHECK", len(devices)
        ))
        for udid in devices:
            try:
                info = device_info(udid)
                print("[OK] {} — information readable ({})".format(
                    udid, info.get("Device") or info.get("Product type") or "device"
                ))
            except DeviceError as exc:
                print("[CHECK] {} — {}".format(udid, exc))
    except DeviceError as exc:
        print("[FAIL] USB discovery — {}".format(exc))
        return 1
    if not devices:
        print("\nTip: unlock the phone, trust this computer, and check the USB cable.")
    return 0


def _report_once(args: argparse.Namespace) -> int:
    devices = connected_devices()
    if args.udid:
        if args.udid not in devices:
            raise DeviceError("Device not found: {}".format(args.udid))
        devices = [args.udid]
    if not devices:
        if args.json:
            print("[]")
        elif args.csv:
            _render_csv([])
        else:
            print("No iOS devices detected. Unlock and trust the device, then try again.")
        return 2

    results, failed = _collect(devices, mask_serial=args.mask_serial)
    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    elif args.csv:
        _render_csv(results)
    else:
        _render_text(results, low_battery=args.low_battery)
    return 1 if failed else 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0

    try:
        if args.command == "doctor":
            return _doctor()
        if args.command == "list-devices":
            devices = connected_devices()
            if not devices:
                print("No iOS devices detected.")
                return 2
            print("\n".join(devices))
            return 0
        if args.command == "status":
            devices = connected_devices()
            print("Connected iOS devices: {}".format(len(devices)))
            return 0 if devices else 2
        if args.command == "info":
            udid = select_device(args.udid)
            data = _report_data(udid, mask_serial=args.mask_serial)
            if args.json:
                print(json.dumps(data, indent=2, ensure_ascii=False))
            elif args.csv:
                _render_csv([data])
            else:
                _render_text([data])
            return 0
        if args.command == "report":
            if args.low_battery is not None and not 0 <= args.low_battery <= 100:
                parser.error("--low-battery must be between 0 and 100")
            if args.interval <= 0:
                parser.error("--interval must be greater than zero")
            if args.watch and (args.json or args.csv):
                parser.error("--watch currently supports text output only")
            if not args.watch:
                return _report_once(args)
            while True:
                if sys.stdout.isatty():
                    # ANSI clear-screen; output remains plain when redirected.
                    print("\033[2J\033[H", end="")
                print("Updated: {}\n".format(
                    datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
                ))
                try:
                    _report_once(args)
                except DeviceError as exc:
                    print("Error: {}".format(exc), file=sys.stderr)
                time.sleep(args.interval)
    except DeviceError as exc:
        if getattr(args, "json", False):
            print(json.dumps({"error": str(exc)}))
        else:
            print("Error: {}".format(exc), file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
