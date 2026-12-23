"""Single supported command entry point for M01 and later build tasks."""

import argparse
import hashlib
from pathlib import Path

from .build_rom import ROOT, build_baseline, build_rom
from .rom_address import address_table, from_offset, selected_bank, to_offset
from .rom_checksums import verify_rom


def number(text: str) -> int:
    return int(text, 0)


def show_address(args: argparse.Namespace) -> None:
    if args.table:
        print(address_table())
        return
    if args.offset is not None:
        offset = args.offset
    elif args.selector is not None:
        register, cpu = args.selector
        offset = to_offset(selected_bank(register), cpu)
    else:
        offset = to_offset(*args.logical)
    bank, cpu = from_offset(offset)
    alias, alias_cpu = from_offset(offset, mirror=True)
    print(f"offset=0x{offset:05X} canonical={bank:02X}:{cpu:04X} "
          f"mirror={alias:02X}:{alias_cpu:04X}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m scripts.oni5")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser('trace-events', help='verify natural village NPC entry and repeat')
    coverage = subparsers.add_parser('coverage', help='verify the initial original-ROM coverage inventory')
    coverage.add_argument('--create', action='store_true', help='create a new snapshot, never overwrite')
    cross = subparsers.add_parser('crosscheck', help='compare replay consumers and static event extents')
    cross.add_argument('--create', action='store_true', help='exclusively create the initial comparison')
    codec = subparsers.add_parser('event-codec', help='check event, list and macro round trips')
    codec.add_argument('--trace', action='store_true', help='also check natural name and font traces')
    codec.add_argument('--create', action='store_true', help='write initial audit without overwriting')
    maps = subparsers.add_parser('map-events', help='rebuild and check static map groups and text evidence')
    maps.add_argument('--create', action='store_true', help='create missing export directory; never overwrite')
    catalog = subparsers.add_parser('catalog', help='validate the text and trigger inventory')
    catalog.add_argument('--fixture', action='store_true', help='check only the synthetic catalog')
    subparsers.add_parser("cold-boot", help="check original DMG and SGB title frames offline")
    subparsers.add_parser('trace-title', help='trace the first title-menu glyph to ROM and VRAM')
    subparsers.add_parser('trace-windows', help='verify non-story window sources and Select')
    subparsers.add_parser('route', help='replay new game through inn, save and cold reload')
    timing = subparsers.add_parser('timing', help='verify original scene timing and delayed reload alignment')
    timing.add_argument('--fault-test', action='store_true', help='also verify three negative controls')
    replay = subparsers.add_parser('replay', help='verify replay or reproduce a saved stop')
    cases = replay.add_mutually_exclusive_group()
    cases.add_argument('--case', type=Path, help='input sequence and event breakpoints')
    cases.add_argument('--restore', type=Path, help='saved run directory under local/m02')
    cases.add_argument('--timeout-test', action='store_true', help='force and reproduce a frame timeout')
    verify = subparsers.add_parser("verify-rom", help="verify size and Game Boy checksums")
    verify.add_argument("rom", type=Path)
    baseline = subparsers.add_parser("baseline", help="rebuild the registered original without patches")
    baseline.add_argument("build_id")
    build = subparsers.add_parser("build", help="build a separate ROM from a guarded manifest")
    build.add_argument("source_rom", type=Path); build.add_argument("manifest", type=Path); build.add_argument("output_rom", type=Path)
    address = subparsers.add_parser("address", help="original 256 KiB MBC1 ROM only")
    mode = address.add_mutually_exclusive_group(required=True)
    mode.add_argument("--offset", type=number)
    mode.add_argument("--logical", nargs=2, type=number, metavar=("BANK", "CPU"))
    mode.add_argument("--selector", nargs=2, type=number, metavar=("REG5", "ROMX_CPU"))
    mode.add_argument("--table", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == 'coverage':
            from .coverage import check as check_coverage
            check_coverage(args.create)
        elif args.command == 'crosscheck':
            from .crosscheck import check as check_cross
            check_cross(args.create)
        elif args.command == 'trace-windows':
            from .windows import capture
            capture()
        elif args.command == 'event-codec':
            from .event_codec import check_codec
            check_codec(args.create, args.trace)
        elif args.command == 'map-events':
            from .map_events import verify_maps
            verify_maps(args.create)
        elif args.command == 'trace-events':
            from .events import capture
            capture()
        elif args.command == 'catalog':
            from .catalog import check_catalog
            check_catalog(args.fixture)
        elif args.command == 'timing':
            from .timing import verify_timing
            verify_timing(args.fault_test)
        elif args.command == 'route':
            from .route import verify_routes
            verify_routes()
        elif args.command == 'trace-title':
            from .title_trace import trace_titles
            trace_titles()
        elif args.command == 'replay':
            from .replay import verify
            verify(args)
        elif args.command == "cold-boot":
            from .cold_boot import check_titles
            check_titles()
        elif args.command == "verify-rom":
            data = args.rom.resolve(strict=True).read_bytes(); result = verify_rom(data)
            if not result.passed: raise ValueError(f"ROM verification failed: {result}")
            print(f"PASS {args.rom} ({len(data)} bytes) SHA-256 {hashlib.sha256(data).hexdigest()}")
        elif args.command == "address":
            show_address(args)
        elif args.command == "baseline":
            output, digest = build_baseline(args.build_id)
            print(f"PASS unchanged {output.relative_to(ROOT)} SHA-256 {digest}")
        else:
            output, digest = build_rom(args.source_rom, args.manifest, args.output_rom)
            print(f"PASS wrote {output} SHA-256 {digest}")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

if __name__ == "__main__":
    main()
