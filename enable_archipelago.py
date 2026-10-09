#!/usr/bin/env python3
"""
Safely enable/disable the Archipelago module in Lighthouse's config file, or just check the file for problems.

WHY THIS EXISTS
Lighthouse reads lighthouse.cfg.json at launch and writes it back right away. Two easy hand-editing mistakes make it
silently throw your settings away (both reproduced against a real build):
  * a JSON syntax error (e.g. a trailing comma): the error is only logged, the config is treated as EMPTY, and the file
    is overwritten with defaults at launch -> every setting is lost;
  * a second "CVars" block: the JSON parser keeps only the LAST duplicate key, so the earlier block disappears.
This tool refuses to touch a file that has either problem, makes a backup first, and edits it as data.

USAGE
  lighthouse_config.py --check   FILE        validate only (exit code 1 if there are problems)
  lighthouse_config.py --enable  FILE        set CVars.gRemote.Archipelago.Enabled = 1 (adds Host/Port if missing)
  lighthouse_config.py --disable FILE
  options: --host HOST  --port PORT   (only with --enable)

Close Lighthouse first: it rewrites the file when it exits.

WHICH FILE?  Lighthouse's "app directory" is the process's CURRENT WORKING DIRECTORY unless it was built NON_PORTABLE.
For the normal portable Windows build that means the folder you *started it from*, which is not always the folder
containing Lighthouse.exe (shortcuts and terminals can start it elsewhere). If edits "don't stick", you are probably
editing a different lighthouse.cfg.json than the one the game uses. Start Lighthouse from its own folder.
"""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path


def parse_strict(text: str):
    """Parse JSON and report every duplicated object key (json would silently keep only the last one)."""
    duplicates = []

    def hook(pairs):
        seen = {}
        for key, value in pairs:
            if key in seen:
                duplicates.append(key)
            seen[key] = value
        return seen

    return json.loads(text, object_pairs_hook=hook), duplicates


def load(path: Path):
    """Returns (data, problems). `data` is None when the file cannot be used safely."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}, []  # a missing file is fine: Lighthouse creates it
    except OSError as e:
        return None, [f"cannot read {path}: {e}"]
    try:
        data, duplicates = parse_strict(text)
    except json.JSONDecodeError as e:
        return None, [f"JSON syntax error at line {e.lineno}, column {e.colno}: {e.msg}. "
                      f"Lighthouse would treat the whole file as empty and overwrite it with defaults."]
    problems = []
    if not isinstance(data, dict):
        return None, ["the top level of the file must be a JSON object"]
    for key in sorted(set(duplicates)):
        problems.append(f'the key "{key}" appears more than once. Only the LAST one is kept, so settings in the earlier '
                        f"block(s) are silently lost. Merge them into one block.")
    return (data if not problems else None), problems


def archipelago_state(data: dict):
    cvars = data.get("CVars", {}) if isinstance(data, dict) else {}
    ap = cvars.get("gRemote", {}).get("Archipelago", {}) if isinstance(cvars, dict) else {}
    return ap if isinstance(ap, dict) else {}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--enable", action="store_true")
    action.add_argument("--disable", action="store_true")
    parser.add_argument("file", type=Path, help="path to lighthouse.cfg.json")
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    args = parser.parse_args()

    data, problems = load(args.file)
    if data is None:
        print(f"NOT TOUCHING {args.file}", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1

    ap = archipelago_state(data)
    if args.check:
        print(f"{args.file}: valid JSON, no duplicate keys.")
        print(f"Archipelago module: {'ENABLED' if ap.get('Enabled') == 1 else 'disabled'} "
              f"(Host {ap.get('Host', '127.0.0.1')}, Port {ap.get('Port', 18701)})")
        return 0

    if args.file.exists():
        backup = args.file.with_name(args.file.name + time.strftime(".bak-%Y%m%d-%H%M%S"))
        shutil.copy2(args.file, backup)
        print(f"Backup written: {backup}")

    cvars = data.setdefault("CVars", {})
    remote = cvars.setdefault("gRemote", {})
    block = remote.setdefault("Archipelago", {})
    if not all(isinstance(x, dict) for x in (cvars, remote, block)):
        print("NOT TOUCHING the file: CVars/gRemote/Archipelago are not JSON objects.", file=sys.stderr)
        return 1
    block["Enabled"] = 1 if args.enable else 0
    if args.enable:
        block["Host"] = args.host or block.get("Host", "127.0.0.1")
        block["Port"] = args.port or block.get("Port", 18701)

    tmp = args.file.with_name(args.file.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=4) + "\n", encoding="utf-8")
    json.loads(tmp.read_text(encoding="utf-8"))  # never replace the real file with something that doesn't parse
    tmp.replace(args.file)
    print(f"Archipelago module {'ENABLED' if args.enable else 'DISABLED'} in {args.file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
