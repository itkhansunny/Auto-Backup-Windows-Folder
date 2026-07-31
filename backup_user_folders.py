"""
Auto Backup Windows Folder

A high-performance, asynchronous Python utility engineered to automate the 
organization and archival of critical directories (Desktop, Downloads, Documents). 
This script systematically handles multi-threaded folder synchronization, utilizes 
MD5 hashing for intelligent duplication-prevention, gracefully handles runtime 
OS lockouts, and generates comprehensive log trails via integrated telemetry.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import os
import shutil
import sys
import threading
import concurrent.futures
from pathlib import Path

os.system("")  # Bootstraps ANSI escape codes rendering natively in Windows environments

class Colors:
    """Stores standard ANSI color codes for rich console telemetry output."""
    HEADER = "\033[95m"
    OKBLUE = "\033[94m"
    OKCYAN = "\033[96m"
    OKGREEN = "\033[92m"
    WARNING = "\033[93m"
    FAIL = "\033[91m"
    ENDC = "\033[0m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"

# Thread-safety locks for asynchronous operations
log_lock = threading.Lock()
print_lock = threading.Lock()
completed_tasks = 0

def append_log(log_path: Path, message: str) -> None:
    """
    Safely writes system events to the centralized log file spanning multiple threads.
    """
    timestamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with log_lock:
        with log_path.open("a", encoding="utf-8") as log_file:
            log_file.write(f"[{timestamp}] {message}\n")


def parse_args() -> argparse.Namespace:
    """Parses environment and command-line execution parameters."""
    parser = argparse.ArgumentParser(
        description="High-performance utility to archive standard user environments efficiently."
    )
    parser.add_argument(
        "--sources",
        type=Path,
        nargs="+",
        default=[Path.home() / "Desktop", Path.home() / "Downloads", Path.home() / "Documents"],
        help="Target directories to ingest and backup.",
    )
    parser.add_argument(
        "--dest-root",
        type=Path,
        default=Path(__file__).resolve().parent,
        help="Master storage repository where daily archival clones generate.",
    )
    parser.add_argument(
        "--date-format",
        default="%d-%m-%Y",
        help="Chronological string formatting for generated backup folders (Standard: DD-MM-YYYY).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulates data transfer metrics and logs without executing physical disk writes.",
    )
    parser.add_argument(
        "--log-file",
        type=Path,
        default=None,
        help="Explicitly routes log outputs to a custom physical path.",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=8,
        help="Allocates independent software threads to process unique folders in parallel.",
    )
    parser.add_argument(
        "--skip-folders",
        nargs="+",
        default=["My Music", "My Pictures", "My Videos"],
        help="A specific list of junction folders to unequivocally ignore (prevents recursion loops).",
    )
    parser.add_argument(
        "--merge-dirs",
        nargs="+",
        default=["Lightshot"],
        help="Directories that explicitly require recursive file merging instead of standard clone/move.",
    )
    return parser.parse_args()


def calculate_md5(file_path: Path) -> str:
    """
    Computes physical MD5 checksum signatures by evaluating binary streams 
    rather than fully caching files to Memory.
    """
    if not file_path.is_file():
        return ""
    hash_md5 = hashlib.md5()
    try:
        with file_path.open("rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except Exception:
        return ""


def get_destination_or_skip(source_item: Path, target_dir: Path, allow_merge: bool = False) -> Path | None:
    """
    Evaluates physical destination endpoints for integrity.
    Validates MD5s against pre-existing files to gracefully block duplicates,
    or returns the direct target path if it should be replaced.
    """
    candidate = target_dir / source_item.name
    if not candidate.exists():
        return candidate

    if allow_merge and source_item.is_dir():
        return candidate

    if source_item.is_file() and candidate.is_file():
        source_md5 = calculate_md5(source_item)
        if source_md5 and source_md5 == calculate_md5(candidate):
            return None  # Represents an exact pre-existing copy; skip action

    return candidate


def complete_task_and_render_progress(total_items: int) -> None:
    """
    Generates a dynamic visual tracking line directly on the console. 
    Thread-locked to prevent visual UI collision.
    """
    global completed_tasks
    with print_lock:
        completed_tasks += 1
        if total_items <= 0:
            return
        
        ratio = completed_tasks / total_items
        width = 32
        filled = int(width * ratio)
        bar = f"{Colors.OKGREEN}{'#' * filled}{Colors.ENDC}{'-' * (width - filled)}"
        percent = ratio * 100
        
        sys.stdout.write(f"\r{Colors.OKBLUE}Progress:{Colors.ENDC} [{bar}] {Colors.BOLD}{completed_tasks}/{total_items}{Colors.ENDC} ({percent:5.1f}%)")
        sys.stdout.flush()
        if completed_tasks == total_items:
            sys.stdout.write("\n")


def process_item_task(item: Path, source_dest: Path, args: argparse.Namespace, log_path: Path) -> dict:
    """
    Core executor function. Resolves individual folder metrics, dictates physical actions 
    (Movement, Merge Copy, or Skip), flags OS errors, and compiles diagnostic arrays across threads.
    """
    result = {
        "moved_files": 0, "moved_folders": 0,
        "copied_files": 0, "copied_folders": 0,
        "skipped_files": 0, "skipped_folders": 0,
        "failures": []
    }

    # Evaluate against explicit merger exemptions
    allow_merge_dir = any(item.name.lower() == merge_name.lower() for merge_name in args.merge_dirs)
    
    target = get_destination_or_skip(item, source_dest, allow_merge=allow_merge_dir)

    # Hard-skip confirmed system duplicate
    if target is None:
        if item.is_dir(): result["skipped_folders"] += 1
        else: result["skipped_files"] += 1
        append_log(log_path, f"SKIPPED (MD5 matched existing): {item}")
        return result

    # Check if target already exists to determine if we are replacing it
    target_existed = target.exists()

    # Intercept Execution (Dry Run Evaluation)
    if args.dry_run:
        if allow_merge_dir:
            action = "DRY-RUN COPIED (REPLACE)" if target_existed else "DRY-RUN COPIED"
            append_log(log_path, f"{action}: {item} -> {target}")
            if item.is_dir(): result["copied_folders"] += 1
            else: result["copied_files"] += 1
        else:
            action = "DRY-RUN MOVED (REPLACE)" if target_existed else "DRY-RUN MOVED"
            append_log(log_path, f"{action}: {item} -> {target}")
            if item.is_dir(): result["moved_folders"] += 1
            else: result["moved_files"] += 1
        return result

    # Hard Disk Data Transfer Sequence
    try:
        if allow_merge_dir:
            any_copied = False
            if item.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                for child in item.rglob("*"):
                    if not child.is_file():
                        continue
                    rel_path = child.relative_to(item)
                    child_target = target / rel_path
                    child_target.parent.mkdir(parents=True, exist_ok=True)

                    if child_target.exists():
                        if calculate_md5(child) == calculate_md5(child_target):
                            continue
                        child_target.unlink()
                    shutil.copy2(child, child_target)
                    any_copied = True
            else:
                if target.exists() and calculate_md5(item) == calculate_md5(target):
                    pass
                else:
                    if target.exists():
                        if target.is_dir():
                            shutil.rmtree(target)
                        else:
                            target.unlink()
                    shutil.copy2(item, target)
                    any_copied = True

            if any_copied:
                action = "COPIED (REPLACED)" if target_existed else "COPIED"
                append_log(log_path, f"{action}: {item} -> {target}")
                if item.is_dir(): result["copied_folders"] += 1
                else: result["copied_files"] += 1
            else:
                append_log(log_path, f"SKIPPED (no new files): {item}")
                if item.is_dir(): result["skipped_folders"] += 1
                else: result["skipped_files"] += 1
        else:
            if target.exists():
                if target.is_dir():
                    shutil.rmtree(target)
                else:
                    target.unlink()
            shutil.move(str(item), str(target))
            action = "MOVED (REPLACED)" if target_existed else "MOVED"
            append_log(log_path, f"{action}: {item} -> {target}")
            if item.is_dir(): result["moved_folders"] += 1
            else: result["moved_files"] += 1
            
    except Exception as exc:
        # Gracefully handle OS/Filesystem limits entirely
        if item.is_dir(): result["skipped_folders"] += 1
        else: result["skipped_files"] += 1
        fail_msg = f"FAILED: {item.name} | Error: {exc}"
        append_log(log_path, fail_msg)
        result["failures"].append(fail_msg)

    return result


def main() -> int:
    """Script entry point."""
    start_time = dt.datetime.now()
    args = parse_args()
    
    global completed_tasks
    completed_tasks = 0

    sources = [s.expanduser().resolve() for s in args.sources]
    dest_root = args.dest_root.expanduser().resolve()
    run_stamp = dt.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_path = (
        args.log_file.expanduser().resolve()
        if args.log_file is not None
        else dest_root / "Logs" / f"backup_move_log_{run_stamp}.txt"
    )

    if log_path.parent and not log_path.parent.exists():
        log_path.parent.mkdir(parents=True, exist_ok=True)

    append_log(log_path, "=== Backup Runtime Execution Initiated ===")
    append_log(log_path, f"Sources: {[str(s) for s in sources]}")
    append_log(log_path, f"Destination Node: {dest_root}")
    append_log(log_path, f"Operational Core: {'DRY-RUN' if args.dry_run else 'LIVE'}")
    append_log(log_path, f"Active Threads: {args.threads}")

    date_folder = dt.datetime.now().strftime(args.date_format)
    date_destination = dest_root / date_folder

    date_destination.mkdir(parents=True, exist_ok=True)
    destination_resolved = date_destination.resolve()
    append_log(log_path, f"Designated Local Archive: {destination_resolved}")

    script_path = Path(__file__).resolve()
    run_bat_path = script_path.with_name("run.bat")

    moved_files = 0
    moved_folders = 0
    copied_files = 0
    copied_folders = 0
    skipped_files = 0
    skipped_folders = 0

    items_to_move: list[tuple[Path, Path]] = []
    
    # Filter constraints parameterized universally
    skip_names = set(args.skip_folders)

    for source in sources:
        if not source.exists() or not source.is_dir():
            print(f"{Colors.FAIL}Source repository missing bounds: {source}{Colors.ENDC}")
            append_log(log_path, f"ERROR: Source repository inaccessible / invalid root: {source}")
            continue

        source_dest = date_destination / source.name
        source_dest.mkdir(parents=True, exist_ok=True)
        source_dest_resolved = source_dest.resolve()

        for item in source.iterdir():
            # Check protected folder boundaries locally
            if item.name in skip_names:
                if item.is_dir(): skipped_folders += 1
                else: skipped_files += 1
                append_log(log_path, f"SKIPPED (system protected list): {item}")
                continue

            try:
                item_resolved = item.resolve()
            except OSError:
                item_resolved = item

            # Verify destination recursion anomalies
            if item_resolved == destination_resolved or item_resolved == source_dest_resolved:
                if item.is_dir(): skipped_folders += 1
                else: skipped_files += 1
                append_log(log_path, f"SKIPPED (destination overlap validation): {item}")
                continue

            if item_resolved == script_path or item_resolved == run_bat_path:
                if item.is_dir(): skipped_folders += 1
                else: skipped_files += 1
                append_log(log_path, f"SKIPPED (local script environment core): {item}")
                continue

            try:
                # Intercept logic for moving nested parental architectures into direct children
                if str(destination_resolved).startswith(str(item_resolved)):
                    if item.is_dir(): skipped_folders += 1
                    else: skipped_files += 1
                    append_log(log_path, f"SKIPPED (Blocked illegal parent-to-child recursion move): {item}")
                    continue
            except Exception:
                pass

            items_to_move.append((item, source_dest))

    total_items = len(items_to_move)

    if total_items == 0:
        print(f"{Colors.WARNING}No valid directories detected for synchronization.{Colors.ENDC}")
        if log_path.exists():
            try:
                log_path.unlink() # Purge trace log proactively gracefully
            except OSError:
                pass
        return 0

    print(f"{Colors.OKCYAN}Discovered {total_items} items. Engaging sequence across {args.threads} asynchronous threads...{Colors.ENDC}")
    
    all_failures = []
    
    # Ignite Multi-threading Pool Allocation Protocol
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.threads) as executor:
        future_to_item = {
            executor.submit(process_item_task, item, source_dest, args, log_path): item
            for item, source_dest in items_to_move
        }

        for future in concurrent.futures.as_completed(future_to_item):
            try:
                res = future.result()
                moved_files += res["moved_files"]
                moved_folders += res["moved_folders"]
                copied_files += res["copied_files"]
                copied_folders += res["copied_folders"]
                skipped_files += res["skipped_files"]
                skipped_folders += res["skipped_folders"]
                all_failures.extend(res.get("failures", []))
            except Exception as exc:
                append_log(log_path, f"Unhandled thread executor exception mapping array: {exc}")
            finally:
                complete_task_and_render_progress(total_items)

    total_moved = moved_files + moved_folders
    total_copied = copied_files + copied_folders

    end_time = dt.datetime.now()
    duration = end_time - start_time
    duration_str = str(duration).split('.')[0]

    summary_msg = (
        f"{Colors.OKGREEN}{Colors.BOLD}Done in {duration_str}.{Colors.ENDC}\n"
        f"  {Colors.OKGREEN}Moved:{Colors.ENDC} {total_moved} item(s) [{moved_files} files, {moved_folders} folders]\n"
        f"  {Colors.WARNING}Copied:{Colors.ENDC} {total_copied} item(s) [{copied_files} files, {copied_folders} folders]\n"
        f"  {Colors.FAIL}Skipped:{Colors.ENDC} {skipped_files + skipped_folders} item(s) [{skipped_files} files, {skipped_folders} folders]"
    )

    if all_failures:
        print(f"\n{Colors.FAIL}{Colors.BOLD}The following OS items generated processing failures:{Colors.ENDC}")
        for failure in all_failures:
            print(f"  - {Colors.FAIL}{failure}{Colors.ENDC}")
            
    print(summary_msg)
    print(f"Archive Destination Sequence: {date_destination}")

    if total_moved > 0 or total_copied > 0 or args.dry_run:
        append_log(log_path, "=== Post-Completion Summary Logging ===")
        append_log(log_path, f"Total Duration: {duration_str}")
        append_log(log_path, f"Moved: {total_moved} item(s) [{moved_files} files, {moved_folders} folders]")
        append_log(log_path, f"Copied: {total_copied} item(s) [{copied_files} files, {copied_folders} folders]")
        append_log(log_path, f"Skipped: {skipped_files + skipped_folders} item(s) [{skipped_files} files, {skipped_folders} folders]")
        append_log(log_path, f"Destination Routing Sequence: {date_destination}")
        append_log(log_path, "=== Runtime Engine Complete ===")
        print(f"Telemetry Log Output: {log_path}")
    else:
        if log_path.exists():
            try:
                log_path.unlink()
            except OSError:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
