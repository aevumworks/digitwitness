"""Native synthetic Arrow IPC round trips; never operates on user data."""
import hashlib,json,random,struct,subprocess,sys,tempfile
from pathlib import Path
import pyarrow as pa
import pyarrow.compute as pc
from arrow_float_narrowing_receipt import review,rounded
ROOT=Path(__file__).resolve().parent

def replay():
    vals=[None,0.,-0.,1.,1.1,2.**24,2.**24+1,-(2.**24+1),2.**-149,2.**-150,-2.**-150,
          3.4028234663852886e38,3.4028236e38,1e300,-1e300,float("inf"),-float("inf"),float("nan")]
    # Every actual native cast, with both policies.
    observations=[]
    for flag in (False,True):
        a=pa.array(vals,type=pa.float64())
        options=pc.CastOptions(pa.float32(),allow_float_truncate=flag)
        b=pc.cast(a,options=options)
        d=review(vals,b.to_pylist(),flag)
        observations.append({"allow_float_truncate":flag,**d})
        assert not d["wrong_binary32_rows"]
    rng=random.Random(20261231)
    # Random bit patterns across the exponent range, plus exactly widened
    # binary32 controls. Avoid NaN payload assumptions by comparing class.
    stress=[struct.unpack(">d",rng.getrandbits(64).to_bytes(8,"big"))[0] for _ in range(4096)]
    stress += [float(struct.unpack(">f",rng.getrandbits(32).to_bytes(4,"big"))[0]) for _ in range(4096)]
    stress_rows=[]
    for flag in (False,True):
        array=pa.array(stress,type=pa.float64())
        result=pc.cast(array,options=pc.CastOptions(pa.float32(),allow_float_truncate=flag)).to_pylist()
        d=review(stress,result,flag)
        assert not d["wrong_binary32_rows"]
        stress_rows.append({"allow_float_truncate":flag,"rows":len(stress),
                            "loss_count":len(d["precision_loss_rows"]),
                            "wrong_rounding_count":len(d["wrong_binary32_rows"]),
                            "loss_index_sha256":hashlib.sha256(json.dumps(d["precision_loss_rows"],separators=(",",":")).encode()).hexdigest()})
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        def write(name,values,kind,column="value"):
            p=root/(name+".arrow")
            t=pa.table({column:pa.array(values,type=kind)})
            with p.open("wb") as f, pa.ipc.new_file(f,t.schema) as w:w.write_table(t,max_chunksize=3)
            return p
        source=write("source",vals,pa.float64());pin=hashlib.sha256(source.read_bytes()).hexdigest()
        native=pc.cast(pa.array(vals,type=pa.float64()),pa.float32(),safe=True).to_pylist()
        good=write("rounded",native,pa.float32())
        bad=write("wrong",native[:1]+[-0.]+native[2:],pa.float32())
        renamed=write("renamed",native,pa.float32(),"other")
        wrongkind=write("wrongkind",vals,pa.float64())
        exact_source=write("exact",[0.,-0.,None,2.**24,2.**-149,float("inf"),float("nan")],pa.float64())
        exact_dest=write("exact_result",[0.,-0.,None,2.**24,2.**-149,float("inf"),float("nan")],pa.float32())
        epin=hashlib.sha256(exact_source.read_bytes()).hexdigest()
        cases=[]
        paths=[source,good,bad,renamed,wrongkind,exact_source,exact_dest]
        hashes={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        for label,s,pinvalue,d,flag,want in [
            ("lossless_required",source,pin,good,False,1),("rounding_explicit",source,pin,good,True,0),
            ("wrong_zero_sign",source,pin,bad,True,1),("renamed",source,pin,renamed,True,1),
            ("wrong_type",source,pin,wrongkind,True,2),("wrong_pin",source,"0"*64,good,True,2),
            ("exact",exact_source,epin,exact_dest,False,0)]:
            args=[sys.executable,"-B",str(ROOT/"arrow_float_narrowing_receipt.py"),str(s),str(d),"--require-approved-sha256",pinvalue]
            if flag:args.append("--allow-rounding")
            r=subprocess.run(args,capture_output=True,check=False)
            assert r.returncode==want,(label,r.returncode,r.stdout,r.stderr)
            cases.append({"case":label,"exit":r.returncode})
        assert hashes=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    return {"pyarrow":pa.__version__,"native_observations":observations,"stress":stress_rows,"ipc_cases":cases,"inputs_unchanged":True}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
