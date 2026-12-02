"""Command-line interface for the read-only iPhone Fixer utility."""

import argparse
import sys
from typing import Optional, Sequence

from device import (
    DeviceError,
    connected_devices,
    device_info,
    require_tool,
    select_device,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iphone-fixer",
        description="Read-only detection and basic information for iOS devices.",
    )
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("menu", help="Open the interactive device toolkit")
    subparsers.add_parser("list-devices", help="List connected device IDs")
    subparsers.add_parser("status", help="Show the number of connected devices")

    info_parser = subparsers.add_parser(
        "info", help="Show information for one connected device"
    )
    info_parser.add_argument(
        "--udid", help="Device ID to query when multiple devices are connected"
    )

    report_parser = subparsers.add_parser(
        "report", help="Show information for all connected devices"
    )
    report_parser.add_argument(
        "--udid", help="Show only the device with this ID"
    )

    subparsers.add_parser(
        "restore",
        help="Show safe guidance for restoring an iPhone with Apple's tools",
    )
    subparsers.add_parser(
        "downgrade",
        help="Explain supported iOS downgrade options (does not modify the device)",
    )
    return parser


def _not_detected_message() -> str:
    return (
        "DEVICE NOT DETECTED: no iOS device is currently visible over USB. "
        "This does not mean the phone is dead—it may just need a charge. "
        "Maybe it's a bootleg or maybe an Android in disguise? I don't know! "
        "If you're using a MacBook Neo, plug the cable into the port closest "
        "to you; that's the data port. "
        "Plug it into power and wait a while, then check that it is on and "
        "unlocked, reconnect the cable, try another USB port, and accept the "
        "trust prompt if shown. If it still will not power on or connect "
        "after these checks, consider a qualified repair technician."
    )


def _firmware_guidance(command: str) -> int:
    if command == "restore":
        print("iPhone Fixer is read-only and will not restore or erase your phone.")
        print("\nFor a supported restore, use Apple's Finder (Mac) or Apple Devices app (Windows):")
        print("  1. Back up the iPhone first; a restore can erase its data.")
        print("  2. Connect and unlock the phone, then trust the computer.")
        print("  3. Select the device and use Apple's Restore option.")
        print("  4. Follow Apple's prompts and keep the phone connected until complete.")
        print("\nIf the phone is unavailable, use Apple's official recovery-mode guidance.")
        print("Do not restore unless you understand the data-loss consequences.")
        return 0

    print("iPhone Fixer does not perform iOS downgrades or bypass Apple's signing checks.")
    print("Apple only permits installation of firmware versions it currently signs;")
    print("availability depends on the device and can change. Check Apple's official")
    print("support options before proceeding. Unsigned-firmware downgrade methods")
    print("may rely on exploits and can cause data loss or make a device unusable.")
    return 0


def _yes_no(value: Optional[str]) -> str:
    if value is None:
        return "Unavailable"
    normalized = value.strip().lower()
    if normalized in ("true", "yes", "1"):
        return "Yes"
    if normalized in ("false", "no", "0"):
        return "No"
    return value


def print_info(udid: str, include_udid: bool = False) -> None:
    info = device_info(udid)
    if include_udid:
        print("Device ID:    {}".format(udid))
    print("Device:       {}".format(info["Device"] or "Unavailable"))
    print("Product type: {}".format(info["Product type"] or "Unavailable"))
    print("iOS version:  {}".format(info["iOS version"] or "Unavailable"))
    print("Build:        {}".format(info["Build"] or "Unavailable"))

    battery = info["Battery level"]
    charging = info["Charging"]
    external_power = info["External power"]
    print(
        "Battery:      {}%".format(battery)
        if battery is not None
        else "Battery:      Unavailable"
    )
    print("Charging:     {}".format(_yes_no(charging)))
    print("External power: {}".format(_yes_no(external_power)))
    print("Status:       Connected")


def _menu_device_info() -> None:
    devices = connected_devices()
    if not devices:
        print(_not_detected_message())
        return

    print("Connected devices:")
    for index, udid in enumerate(devices, 1):
        print("  {}. {}".format(index, udid))
    selection = input("Choose a device number (or 0 to cancel): ").strip()
    if selection == "0":
        return
    if not selection.isdigit() or not 1 <= int(selection) <= len(devices):
        print("That selection is not in the list.")
        return
    print_info(select_device(devices[int(selection) - 1]))


def interactive_menu() -> int:
    """Offer a small interactive front end to the existing read-only tools."""
    while True:
        print("\n========================================")
        print("          iPhone Fixer Toolkit")
        print("========================================")
        print("  1. Scan and list connected devices")
        print("  2. Show details for one device")
        print("  3. Create a report for all devices")
        print("  4. Check libimobiledevice setup")
        print("  5. Show Apple's restore guidance")
        print("  6. Exit")
        try:
            choice = input("\nSelect an option: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return 0

        try:
            if choice == "1":
                devices = connected_devices()
                if devices:
                    print("Connected iOS devices: {}".format(len(devices)))
                    for udid in devices:
                        print("  {}".format(udid))
                else:
                    print(_not_detected_message())
            elif choice == "2":
                _menu_device_info()
            elif choice == "3":
                devices = connected_devices()
                if not devices:
                    print(_not_detected_message())
                else:
                    for index, udid in enumerate(devices):
                        if index:
                            print()
                        print_info(udid, include_udid=True)
            elif choice == "4":
                require_tool("idevice_id")
                require_tool("ideviceinfo")
                print("PASS: idevice_id and ideviceinfo are available.")
                print("Connected devices: {}".format(len(connected_devices())))
            elif choice == "5":
                _firmware_guidance("restore")
            elif choice == "6":
                print("Goodbye.")
                return 0
            else:
                print("Choose a number from 1 to 6.")
        except DeviceError as exc:
            print("Error: {}".format(exc), file=sys.stderr)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command or args.command == "menu":
        return interactive_menu()

    if args.command in ("restore", "downgrade"):
        return _firmware_guidance(args.command)

    try:
        if args.command == "list-devices":
            devices = connected_devices()
            if not devices:
                print(_not_detected_message(), file=sys.stderr)
                return 2
            for udid in devices:
                print(udid)
            return 0

        if args.command == "status":
            devices = connected_devices()
            print("Connected iOS devices: {}".format(len(devices)))
            if not devices:
                print(_not_detected_message())
                return 2
            return 0

        if args.command == "info":
            print_info(select_device(args.udid))
            return 0

        if args.command == "report":
            devices = connected_devices()
            if args.udid:
                if args.udid not in devices:
                    raise DeviceError(
                        "DEVICE NOT DETECTED: {} is not currently visible over USB. "
                        "It may simply need a charge; plug it into power and wait "
                        "a while. Maybe it's a bootleg or maybe an Android in "
                        "disguise? I don't know! If you're using a MacBook Neo, "
                        "plug the cable into the port closest to you; that's the "
                        "data port. Check power, unlock, cable/USB port, and trust "
                        "prompt. Detection failure alone cannot diagnose a dead "
                        "phone or prove repair is needed.".format(args.udid)
                    )
                devices = [args.udid]
            if not devices:
                print(_not_detected_message())
                return 2

            failed = False
            for index, udid in enumerate(devices):
                if index:
                    print()
                try:
                    print_info(udid, include_udid=True)
                except DeviceError as exc:
                    failed = True
                    print("Device ID:    {}".format(udid))
                    print("Error:        {}".format(exc), file=sys.stderr)
            return 1 if failed else 0
    except DeviceError as exc:
        print("Error: {}".format(exc), file=sys.stderr)
        return 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
