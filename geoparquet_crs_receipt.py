"""Read-only GeoParquet 1.1 WKB metadata and ordered geometry-byte acceptance."""
import argparse
import hashlib
import json
from pathlib import Path

MAX_META = 1024 * 1024
MAX_FILE = 64 * 1024 * 1024
MAX_ROWS = 100000
MAX_PAYLOAD = 32 * 1024 * 1024


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON member")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("invalid JSON constant")


def metadata(raw):
    if raw is None:
        return None
    if type(raw) is not bytes or len(raw) > MAX_META:
        raise ValueError("metadata budget")
    doc = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject_constant)
    if not isinstance(doc, dict) or doc.get("version") != "1.1.0":
        raise ValueError("only GeoParquet 1.1.0 supported")
    columns = doc.get("columns")
    primary = doc.get("primary_column")
    if not isinstance(columns, dict) or not 1 <= len(columns) <= 64 or type(primary) is not str or primary not in columns:
        raise ValueError("explicit geometry column roster")
    result = {}
    for name, value in columns.items():
        if not name or len(name) > 256 or not isinstance(value, dict) or value.get("encoding") != "WKB":
            raise ValueError("WKB geometry columns required")
        if "crs" not in value:
            state = "default_crs84"
        elif value["crs"] is None:
            state = "undefined"
        elif isinstance(value["crs"], dict) and value["crs"]:
            state = "explicit"
        else:
            raise ValueError("unsupported CRS declaration")
        result[name] = {"encoding": "WKB", "crs_state": state,
                        "crs": value.get("crs")}
    result = {"primary_column": primary, "columns": result}
    json.dumps(result, allow_nan=False)
    return result


def sha_file(path):
    if Path(path).stat().st_size > MAX_FILE:
        raise ValueError("file budget")
    h = hashlib.sha256()
    consumed = 0
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            consumed += len(block)
            if consumed > MAX_FILE:
                raise ValueError("file budget")
            h.update(block)
    return h.hexdigest()


def geometry_bytes(pf, roster):
    import pyarrow as pa
    if (pf.metadata.num_rows > MAX_ROWS or pf.metadata.num_row_groups > 1024
            or sum(pf.metadata.row_group(i).total_byte_size
                    for i in range(pf.metadata.num_row_groups)) > MAX_PAYLOAD):
        raise ValueError("file data budget")
    if any(pf.schema_arrow.names.count(name) != 1 or
           not (pa.types.is_binary(pf.schema_arrow.field(name).type)
                or pa.types.is_large_binary(pf.schema_arrow.field(name).type)) for name in roster):
        raise ValueError("literal binary geometry column required")
    hashes = {name: hashlib.sha256() for name in roster}
    consumed = 0
    rows = 0
    for batch in pf.iter_batches(batch_size=256, columns=roster):
        rows += batch.num_rows
        for name in roster:
            for value in batch.column(batch.schema.get_field_index(name)).to_pylist():
                if value is None:
                    hashes[name].update(b"N")
                else:
                    consumed += len(value)
                    if consumed > MAX_PAYLOAD:
                        raise ValueError("geometry payload budget")
                    hashes[name].update(b"B" + len(value).to_bytes(8,"big") + value)
    if rows != pf.metadata.num_rows:
        raise ValueError("geometry row count mismatch")
    return {"rows": rows, "sha256": {name: h.hexdigest() for name,h in hashes.items()}}


def compare(approved, delivered, pin):
    import pyarrow.parquet as pq
    before = sha_file(approved)
    after = sha_file(delivered)
    if before != pin:
        raise ValueError("approved source digest mismatch")
    with pq.ParquetFile(approved) as left, pq.ParquetFile(delivered) as right:
        a = metadata((left.metadata.metadata or {}).get(b"geo"))
        b = metadata((right.metadata.metadata or {}).get(b"geo"))
        if a is None:
            raise ValueError("approved GeoParquet declaration required")
        roster = list(a["columns"])
        x = geometry_bytes(left, roster)
        y = geometry_bytes(right, roster)
    if before != sha_file(approved) or after != sha_file(delivered):
        raise ValueError("source or delivery changed during inspection")
    same_metadata = json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)
    return {"matched": same_metadata and x == y, "metadata_matches": same_metadata,
            "geometry_bytes_match": x == y, "approved_metadata": a, "delivered_metadata": b,
            "approved_geometry": x, "delivered_geometry": y}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("delivered",type=Path)
    p.add_argument("--require-approved-sha256",required=True)
    a=p.parse_args()
    try:
        result=compare(a.approved,a.delivered,a.require_approved_sha256)
    except (OSError,ValueError,TypeError,ImportError,KeyError,RecursionError):
        print(json.dumps({"status":"unavailable"}));return 2
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])


if __name__=="__main__":
    raise SystemExit(main())
