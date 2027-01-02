"""Produce and independently accept an exact roster of local Arrow IPC files."""
import argparse
import hashlib
import json
from pathlib import Path
from arrow_exact_chunks import chunk_sizes, partition


def load_source(path, expected):
    import pyarrow as pa
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("approved source SHA256 mismatch")
    return pa.ipc.open_file(pa.BufferReader(data)).read_all()


def names(n):
    return [f"part-{i:04d}.arrow" for i in range(n)]


def produce(source, sha256, directory, n):
    import pyarrow as pa
    table = load_source(source, sha256)
    parts = partition(table, n)
    directory = Path(directory)
    # Exclusive creation: never replace an existing output directory or file.
    directory.mkdir()
    for name, part in zip(names(n), parts):
        with (directory / name).open("xb") as stream:
            with pa.ipc.new_file(stream, part.schema) as writer:
                writer.write_table(part)
    return accept(source, sha256, directory, n)


def accept(source, sha256, directory, n):
    import pyarrow as pa
    table = load_source(source, sha256)
    sizes = chunk_sizes(table.num_rows, n)
    directory = Path(directory)
    expected = names(n)
    observed = sorted(p.name for p in directory.iterdir())
    issues = []
    if observed != expected:
        issues.append("partition roster")
    offset = 0
    for name, count in zip(expected, sizes):
        path = directory / name
        try:
            with path.open("rb") as stream:
                part = pa.ipc.open_file(stream).read_all()
            # Derive each expected range from the approved source, not from the
            # producer's offsets or an untrusted output manifest.
            truth = table.slice(offset, count)
            if part.num_rows != count or not part.schema.equals(table.schema, check_metadata=True):
                issues.append(name + ": shape/schema")
            elif not part.equals(truth, check_metadata=True):
                issues.append(name + ": ordered values")
        except (OSError, ValueError, pa.ArrowException):
            issues.append(name + ": unreadable")
        offset += count
    return {"matched": not issues, "source_sha256": sha256,
            "expected_rows": sizes, "expected_files": expected,
            "observed_files": observed, "issues": issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["produce", "accept"])
    parser.add_argument("source")
    parser.add_argument("sha256")
    parser.add_argument("directory")
    parser.add_argument("n", type=int)
    args = parser.parse_args()
    try:
        receipt = (produce if args.mode == "produce" else accept)(
            args.source, args.sha256, args.directory, args.n)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps(receipt, ensure_ascii=False, sort_keys=True))
    return 0 if receipt["matched"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
