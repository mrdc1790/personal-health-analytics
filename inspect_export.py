"""Inventory a local export directory or ZIP before writing a source adapter."""

import argparse
from collections import Counter
import csv
import json
import os
from pathlib import Path, PurePosixPath
import stat
from zipfile import BadZipFile, ZipFile


HEADER_LIMIT = 65536


def describe(name, size, stream=None, header_row=None):
    kind = PurePosixPath(name).suffix.lower().lstrip(".") or "other"
    result = dict(member=name, format=kind, bytes=size)
    if header_row is None or kind not in ("csv", "tsv") or stream is None:
        return result
    for _ in range(header_row):
        line = stream.readline(HEADER_LIMIT + 1)
        if len(line) > HEADER_LIMIT:
            return dict(result, header_status="line_too_large")
        if not line:
            return dict(result, header_status="row_absent")
    try:
        encoding = "utf-8-sig" if header_row == 1 else "utf-8"
        fields = next(csv.reader([line.decode(encoding)], strict=True, delimiter="\t" if kind == "tsv" else ","))
    except (UnicodeDecodeError, csv.Error, StopIteration):
        return dict(result, header_status="invalid_delimited_header")
    return dict(result, header_status="observed", columns=fields)


def is_link(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def inspect_directory(directory, header_row):
    files, errors = [], []

    def blocked(error):
        filename = Path(error.filename).relative_to(directory).as_posix() if error.filename else "."
        errors.append(dict(member=filename, status=type(error).__name__))

    for current, dirs, names in os.walk(directory, followlinks=False, onerror=blocked):
        folder = Path(current)
        retained = []
        for name in sorted(dirs):
            path = folder / name
            try:
                if is_link(path.lstat()):
                    errors.append(dict(member=path.relative_to(directory).as_posix(), status="link_skipped"))
                else:
                    retained.append(name)
            except OSError as error:
                blocked(error)
        dirs[:] = retained
        for name in sorted(names):
            path = folder / name
            relative = path.relative_to(directory).as_posix()
            try:
                info = path.lstat()
                if is_link(info) or not stat.S_ISREG(info.st_mode):
                    errors.append(dict(member=relative, status="nonregular_skipped"))
                elif header_row is not None and path.suffix.lower() in (".csv", ".tsv"):
                    with path.open("rb") as source:
                        files.append(describe(relative, info.st_size, source, header_row))
                else:
                    files.append(describe(relative, info.st_size))
            except OSError as error:
                blocked(error)
    return files, errors


def inspect_zip(path, header_row):
    files, errors = [], []
    with ZipFile(path) as archive:
        for item in archive.infolist():
            if item.is_dir():
                continue
            try:
                if stat.S_ISLNK(item.external_attr >> 16):
                    errors.append(dict(member=item.filename, status="link_skipped"))
                elif header_row is not None and PurePosixPath(item.filename).suffix.lower() in (".csv", ".tsv"):
                    with archive.open(item) as source:
                        files.append(describe(item.filename, item.file_size, source, header_row))
                else:
                    files.append(describe(item.filename, item.file_size))
            except (BadZipFile, RuntimeError, NotImplementedError) as error:
                errors.append(dict(member=item.filename, status=type(error).__name__))
    return files, errors


def inspect(source, header_row=None):
    if header_row is not None and not 1 <= header_row <= 10:
        raise ValueError("Choose a CSV header row from 1 to 10.")
    source = source.resolve(strict=True)
    if source.is_dir():
        kind = "directory"
        files, errors = inspect_directory(source, header_row)
    elif source.suffix.lower() == ".zip":
        kind = "zip"
        files, errors = inspect_zip(source, header_row)
    else:
        raise ValueError("Choose an export directory or a ZIP file.")
    return dict(format_version=1, input_kind=kind, csv_header_row=header_row,
                files=files, issues=errors, formats=dict(Counter(item["format"] for item in files)))


def summarize_inventory(report):
    known_formats = {"csv", "tsv", "json", "xml", "txt", "fit", "gpx", "tcx", "zip", "gz"}
    formats = Counter()
    for kind, count in report["formats"].items():
        formats[kind if kind in known_formats else "other"] += count
    return {
        "format_version": report["format_version"],
        "input_kind": report["input_kind"],
        "csv_header_row": report["csv_header_row"],
        "formats": dict(sorted(formats.items())),
        "header_statuses": dict(Counter(item["header_status"] for item in report["files"]
                                        if "header_status" in item)),
        "issue_count": len(report["issues"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--csv-header-row", type=int, help="Inspect only this line of each CSV/TSV")
    parser.add_argument("--summary-only", action="store_true",
                        help="Omit names, sizes, extensions outside the format list, and header values")
    parser.add_argument("--output", type=Path, required=True, help="New local JSON inventory file")
    args = parser.parse_args()
    try:
        report = inspect(args.source, args.csv_header_row)
        total = len(report["files"])
        if args.summary_only:
            report = summarize_inventory(report)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    except (OSError, ValueError, BadZipFile) as error:
        parser.exit(1, f"Could not inspect export: {error}\n")
    print(f"Inspected {total} files. Inventory saved locally.")


if __name__ == "__main__":
    main()
