"""Replay only generated, trusted data. No external pickle is accepted."""
import hashlib
import json
import pickle
import subprocess
import sys
import tempfile
from pathlib import Path
import pyarrow as pa
from arrow_empty_projection_receipt import capture, review

ROOT = Path(__file__).resolve().parent


def replay():
    observations = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for kind in ("table", "batch"):
            constructor = pa.table if kind == "table" else pa.record_batch
            for n in (0, 1, 3, 257, 4097):
                original = constructor({"row": pa.nulls(n)})
                selected = original.select([])
                assert (selected.num_rows, selected.num_columns) == (n, 0)
                for protocol in (4, 5):
                    # Round-trip only bytes created in this process.
                    decoded = pickle.loads(pickle.dumps(selected, protocol=protocol))
                    observations.append({"kind":kind,"rows":n,"format":f"local-pickle-{protocol}",
                                         "observed_rows":decoded.num_rows,"matched":review(n,decoded.num_rows,decoded.num_columns)["matched"]})
                for form in ("file", "stream"):
                    for size in (1, 128):
                        path = root / "synthetic.arrow"
                        with path.open("wb") as out, getattr(pa.ipc,"new_"+form)(out, selected.schema) as writer:
                            if kind == "table":
                                writer.write_table(selected,max_chunksize=size)
                            else:
                                for offset in range(0, n, size):
                                    writer.write_batch(selected.slice(offset,size))
                        before = hashlib.sha256(path.read_bytes()).hexdigest()
                        count, cols = capture(path,form)
                        receipt = review(n,count,cols)
                        assert receipt["matched"] and before == hashlib.sha256(path.read_bytes()).hexdigest()
                        observations.append({"kind":kind,"rows":n,"format":form,"chunk":size,
                                             "observed_rows":count,"matched":receipt["matched"]})
        # Actual CLI: correct projection, lost rows, correct count with wrong width,
        # corrupt IPC, and explicit form mismatch.
        cases = []
        for case, count, width, corrupt, form, want in [
            ("right",3,0,False,"file",0), ("lost",0,0,False,"file",1),
            ("wrong-width",3,1,False,"file",1), ("bad",0,0,True,"file",2),
            ("wrong-form",3,0,False,"stream",2)]:
            path = root / (case+".arrow")
            if corrupt:
                path.write_bytes(b"not IPC")
            else:
                value = pa.record_batch({"row":pa.nulls(count)})
                if not width:
                    value = value.select([])
                with path.open("wb") as f, pa.ipc.new_file(f,value.schema) as w:
                    w.write_batch(value)
            before=hashlib.sha256(path.read_bytes()).hexdigest()
            r=subprocess.run([sys.executable,"-B",str(ROOT/"arrow_empty_projection_receipt.py"),str(path),
                              "--form",form,"--expected-rows","3"],capture_output=True,check=False)
            assert r.returncode==want, (case,r.returncode,r.stdout,r.stderr)
            assert before==hashlib.sha256(path.read_bytes()).hexdigest()
            cases.append({"case":case,"exit":r.returncode})
    return {"pyarrow":pa.__version__,"observations":observations,"cli_cases":cases,
            "ipc_inputs_unchanged":True}

if __name__ == "__main__":
    print(json.dumps(replay(),indent=2,sort_keys=True))
