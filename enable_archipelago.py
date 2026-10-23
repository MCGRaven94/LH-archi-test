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
  lighthouse_config.py --marker  FILE        add gTestMarker = 123 (for the diagnosis above)
  lighthouse_config.py --fix-encoding FILE   convert a UTF-16 file to UTF-8 (backup first)
  options: --host HOST  --port PORT   (only with --enable)

Close Lighthouse first: it rewrites the file when it exits.

WHICH FILE?  On Windows Lighthouse switches to the folder containing Lighthouse.exe at startup (Game.cpp), so the
config is always the lighthouse.cfg.json NEXT TO Lighthouse.exe, however you start it. (An earlier version of these notes
said it depended on the working directory; that was wrong for this version.) --check tells you whether the file you
pointed at sits next to a Lighthouse.exe, so you can confirm you are editing the right one.

ENCODING: Lighthouse only reads UTF-8 (a BOM is fine). UTF-16 (what Notepad's "Unicode" and PowerShell's > / Out-File
produce) is rejected with only a console message, and the file is then overwritten with defaults. This tool detects it
(--check) and can convert it (--fix-encoding).

DIAGNOSING "my edits vanish":  run  --marker  (adds an unrelated harmless setting, gTestMarker = 123), start Lighthouse,
close it, then run  --check.  Marker gone too  -> the whole file was replaced (Lighthouse did not read your edit).
Marker kept but Archipelago gone  -> something drops only that block.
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


def looks_utf16(raw: bytes) -> bool:
    return raw[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\x00" in raw[:64]


def load(path: Path):
    """Returns (data, problems). `data` is None when the file cannot be used safely."""
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return {}, []  # a missing file is fine: Lighthouse creates it
    except OSError as e:
        return None, [f"cannot read {path}: {e}"]
    if looks_utf16(raw):
        return None, ["the file is UTF-16 encoded. Lighthouse can only read UTF-8: it logs a parse error on the console, "
                      "treats the file as empty and overwrites it with defaults. Run --fix-encoding to convert it."]
    try:
        text = raw.decode("utf-8-sig")  # a UTF-8 BOM is accepted by Lighthouse, so accept it here too
    except UnicodeDecodeError as e:
        return None, [f"the file is not valid UTF-8 (byte {e.start}). Lighthouse would treat it as empty."]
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


def fix_encoding(path: Path) -> int:
    raw = path.read_bytes()
    if not looks_utf16(raw):
        print(f"{path} is not UTF-16; nothing to convert.")
        return 0
    backup = path.with_name(path.name + time.strftime(".bak-%Y%m%d-%H%M%S"))
    shutil.copy2(path, backup)
    text = raw.decode("utf-16")  # honours the BOM
    json.loads(text)             # refuse to write out something that still isn't JSON
    path.write_bytes(text.encode("utf-8"))
    print(f"Converted {path} to UTF-8. Backup: {backup}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--enable", action="store_true")
    action.add_argument("--disable", action="store_true")
    action.add_argument("--marker", action="store_true")
    action.add_argument("--fix-encoding", dest="fix_encoding", action="store_true")
    parser.add_argument("file", type=Path, help="path to lighthouse.cfg.json")
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    args = parser.parse_args()

    if args.fix_encoding:
        return fix_encoding(args.file)

    data, problems = load(args.file)
    if data is None:
        print(f"NOT TOUCHING {args.file}", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1

    ap = archipelago_state(data)
    if args.check:
        full = args.file.resolve()
        print(f"{full}: valid UTF-8 JSON, no duplicate keys.")
        exe = full.with_name("Lighthouse.exe")
        print(f"Lighthouse.exe next to this file: {'yes' if exe.exists() else 'NO - this may not be the file the game uses'}")
        print(f"Marker gTestMarker: {'present' if data.get('CVars', {}).get('gTestMarker') == 123 else 'absent'}")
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
    if args.marker:
        cvars["gTestMarker"] = 123
    else:
        block["Enabled"] = 1 if args.enable else 0
    if args.enable:
        block["Host"] = args.host or block.get("Host", "127.0.0.1")
        block["Port"] = args.port or block.get("Port", 18701)

    tmp = args.file.with_name(args.file.name + ".tmp")
    tmp.write_bytes((json.dumps(data, indent=4) + "\n").encode("utf-8"))  # bytes: no newline translation
    json.loads(tmp.read_bytes().decode("utf-8"))  # never replace the real file with something that doesn't parse
    tmp.replace(args.file)
    if args.marker:
        print(f"Marker gTestMarker=123 added to {args.file}. Start Lighthouse, close it, then run --check.")
    else:
        print(f"Archipelago module {'ENABLED' if args.enable else 'DISABLED'} in {args.file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
