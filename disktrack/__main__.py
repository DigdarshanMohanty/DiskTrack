import argparse
import sqlite3

from .compare import compare_files
from .scanner import take_snapshot
from .storage import latest_scan_ids, load_snapshot, save_snapshot


def report_diff(old_id: int, new_id: int) -> None:
    old_root, before = load_snapshot(old_id)
    new_root, after = load_snapshot(new_id)
    if old_root != new_root:
        raise ValueError("Choose two scans of the same folder.")

    changes = compare_files(before, after)
    if not changes:
        print("No changes.")
        return

    groups = {}
    for status, delta, path in changes:
        groups.setdefault(status, []).append((path, delta))

    for status in ("grew", "shrank", "added", "removed"):
        entries = groups.get(status)
        if not entries:
            continue

        print(f"{status.capitalize()} ({len(entries)})")
        for path, delta in entries:
            if status == "added":
                detail = f"{after[path]} bytes"
            elif status == "removed":
                detail = f"{before[path]} bytes"
            else:
                detail = f"{before[path]} → {after[path]} bytes ({delta:+d})"

            print(f"  {path}  {detail}")


def main():
    parser = argparse.ArgumentParser(prog="disktrack")
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("scan", help="Save a snapshot of a folder")
    scan.add_argument("folder", help="Path to the folder to scan")
    diff = commands.add_parser("diff", help="Compare two saved scans")
    diff.add_argument("folder_or_id", metavar="FOLDER_OR_OLD_ID",
                      help="Folder for the latest two scans, or the first scan ID")
    diff.add_argument("new_id", nargs="?", type=int, help="Second scan ID")
    args = parser.parse_args()

    if args.command == "scan":
        try:
            files = take_snapshot(args.folder)
            current_id = save_snapshot(args.folder, files)
        except (OSError, sqlite3.Error, ValueError) as error:
            parser.exit(1, f"Scan failed: {error}\n")
        print(f"Saved scan #{current_id} for {args.folder}")
        return

    try:
        if args.new_id is None:
            old_id, new_id = latest_scan_ids(args.folder_or_id)
        else:
            try:
                old_id = int(args.folder_or_id)
            except ValueError:
                diff.error("provide one folder or two integer scan IDs")
            new_id = args.new_id
        report_diff(old_id, new_id)
    except (OSError, sqlite3.Error, ValueError, OverflowError) as error:
        parser.exit(1, f"Comparison failed: {error}\n")


if __name__ == "__main__":
    main()
