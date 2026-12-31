"""Read-only acceptance of an explicitly selected file on a PyArrow filesystem."""
import hashlib
import re

LIMIT=64*1024*1024
PIN=re.compile(r"[0-9a-f]{64}\Z")


def verify_file(filesystem, path, *, expected_size, expected_sha256):
    """Compare a single independently approved file; never copy or retry.

    This reports bytes observed at read time, not remote durability;
    the caller supplies a filesystem and an explicitly approved path.
    """
    import pyarrow.fs as fs
    if (type(path) is not str or not path or type(expected_size) is not int
            or not 0<=expected_size<=LIMIT or type(expected_sha256) is not str
            or not PIN.fullmatch(expected_sha256)):
        raise ValueError("explicit bounded file and approved hash required")
    result={"expected_size":expected_size,"expected_sha256":expected_sha256,
            "observed_size":None,"observed_sha256":None}
    try:
        info=filesystem.get_file_info(path)
        if info.type==fs.FileType.NotFound:
            return dict(result,status="missing")
        if info.type!=fs.FileType.File:
            return dict(result,status="unavailable")
        if info.size is not None and info.size!=expected_size:
            return dict(result,status="different",observed_size=info.size)
        sha=hashlib.sha256();size=0
        with filesystem.open_input_file(path) as stream:
            while True:
                # At most one additional byte beyond the approved size.
                chunk=stream.read(min(1024*1024, expected_size-size+1))
                if not chunk:break
                size+=len(chunk)
                if size>expected_size:
                    return dict(result,status="different",observed_size=size)
                sha.update(chunk)
        h=sha.hexdigest()
        return dict(result,status="match" if size==expected_size and h==expected_sha256 else "different",
                    observed_size=size,observed_sha256=h)
    except (OSError,ValueError,KeyError,NotImplementedError):
        return dict(result,status="unavailable")


def verify_roster(filesystem, entries):
    """Check every explicitly approved file; no directory enumeration or retries.

    Validate the entire roster before reading any file. This covers listed
    files only, not unlisted extras, eventual consistency or atomic delivery.
    """
    if type(entries) is not list or not 1<=len(entries)<=128:
        raise ValueError("1..128 approved files required")
    seen=set();total=0
    for entry in entries:
        if type(entry) is not dict or set(entry)!={"path","size","sha256"}:
            raise ValueError("explicit file identity, size and hash required")
        path,size,pin=entry["path"],entry["size"],entry["sha256"]
        if (type(path) is not str or not path or path in seen or type(size) is not int
                or not 0<=size<=LIMIT or type(pin) is not str or not PIN.fullmatch(pin)):
            raise ValueError("invalid or duplicate approved file")
        seen.add(path);total+=size
    if total>128*1024*1024:
        raise ValueError("approved roster exceeds read budget")
    rows=[dict(path=e["path"],**verify_file(filesystem,e["path"],expected_size=e["size"],
                                          expected_sha256=e["sha256"])) for e in entries]
    counts={status:sum(r["status"]==status for r in rows)
            for status in ("match","different","missing","unavailable")}
    return {"all_match":counts["match"]==len(rows),"counts":counts,"files":rows}
