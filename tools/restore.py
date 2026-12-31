"""Verify or restore the frozen SpaceQuacks data files from a local ZIP. No network calls."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import sys
import tempfile
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = Path(__file__).with_name("data-v1.json")
RELEASE = "SpaceQuacks-Data-v1.zip"


def validate_path(key):
    relative = PurePosixPath(key)
    if (not key.startswith(("Evidence/Storm/", "runs/flightline/", "Rail-check/results/"))
            or relative.as_posix() != key or ".." in relative.parts
            or ":" in key or "\\" in key
            or relative.suffix not in {".npz", ".npy", ".txt"}):
        raise ValueError(f"Invalid path in local manifest: {key!r}")
    dest = ROOT / relative
    if dest.resolve() != dest or dest.is_symlink():
        raise ValueError(f"Unexpected redirected path: {key}")
    return dest


def verify(stream, record, key, destination=None):
    sha = hashlib.sha256()
    total = 0
    while chunk := stream.read(1024 * 1024):
        total += len(chunk)
        if total > record["bytes"]:
            raise ValueError(f"Unexpected length: {key}")
        sha.update(chunk)
        if destination is not None:
            destination.write(chunk)
    if total != record["bytes"] or sha.hexdigest() != record["sha256"]:
        raise ValueError(f"Changed or incomplete data: {key}")


def verify_local(records):
    absent = []
    for key, record in records.items():
        dest = validate_path(key)
        if not dest.exists():
            absent.append(key)
            continue
        with dest.open("rb") as f:
            verify(f, record, key)
    return absent


def restore(path, records, absent):
    # Choose output names solely from the manifest tracked with the code.
    # Validate all archive entries we use before installing any file.
    with ZipFile(path) as z:
        entries = z.namelist()
        if len(set(entries)) != len(entries):
            raise ValueError("Duplicate ZIP entry")
        missing = set(records).difference(entries)
        if missing:
            raise ValueError(f"ZIP is missing {len(missing)} data files, including {min(missing)}")
        with tempfile.TemporaryDirectory(dir=ROOT, prefix=".restore-") as tmp:
            staged = Path(tmp)
            for key, record in records.items():
                if z.getinfo(key).file_size != record["bytes"]:
                    raise ValueError(f"Unexpected length: {key}")
                with z.open(key) as source:
                    if key in absent:
                        scratch = staged / key
                        scratch.parent.mkdir(parents=True, exist_ok=True)
                        with scratch.open("xb") as output:
                            verify(source, record, key, output)
                    else:
                        verify(source, record, key)
            for key in sorted(absent):
                dest = validate_path(key)
                dest.parent.mkdir(parents=True, exist_ok=True)
                with (staged / key).open("rb") as source, dest.open("xb") as target:
                    shutil.copyfileobj(source, target, length=1024 * 1024)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path, help=f"Local copy of {RELEASE}")
    parser.add_argument("--check", action="store_true", help="Only inspect files currently on disk")
    opts = parser.parse_args()
    if opts.check == bool(opts.archive):
        parser.error("Choose a ZIP path or --check")
    records = json.loads(MANIFEST.read_text(encoding="utf8"))
    absent = verify_local(records)
    if opts.check and absent:
        raise ValueError(f"Missing {len(absent)} data files, including {absent[0]}. "
                         f"Restore {RELEASE} first. See docs/DATA.md.")
    if opts.archive:
        restore(opts.archive, records, set(absent))
        if verify_local(records):
            raise ValueError("Incomplete restore")
        print(f"Restored {len(absent)} missing files without overwriting existing data.")
    total = sum(entry["bytes"] for entry in records.values())
    print(f"Verified {len(records)} files ({total:,} bytes).")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, BadZipFile) as error:
        sys.exit(f"Data check failed. {error}")
