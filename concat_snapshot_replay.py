import itertools,json
from collections import defaultdict
import numpy as np
from concat_snapshot_receipt import expected,review

def run():
    stats=defaultdict(lambda:dict(calls=0,wrong=0,guards_changed=0,wrong_values=0,output_identity_wrong=0))
    examples=[]
    for n,layout,dtype in itertools.product((4,8,12),("contiguous","reversed","strided"),("int32","int64","float64")):
        for k,pattern,mode in itertools.product((1,n//2,n-1),("prepend","append","rotate-left","rotate-right","reverse","disjoint"),("native","staged")):
            backing=np.arange(2*n+6,dtype=dtype)+11
            physical=list(range(2,2+n)) if layout!="strided" else list(range(2,2+2*n,2))
            out=backing[2:2+n] if layout!="strided" else backing[2:2+2*n:2]
            if layout=="reversed":
                out=out[::-1];physical.reverse()
            new=np.arange(k,dtype=dtype)+100
            a,b={
                "prepend":(new,out[:-k]),"append":(out[k:],new),
                "rotate-left":(out[k:],out[:k]),"rotate-right":(out[-k:],out[:-k]),
                "reverse":(out[::-1],out[:0]),"disjoint":(np.arange(k,dtype=dtype)+200,np.arange(n-k,dtype=dtype)+300)}[pattern]
            before=backing.tolist();snapshot=[int(x) for x in a.tolist()+b.tolist()]
            want=before[:]
            for i,v in zip(physical,snapshot):want[i]=v
            segments={
                "prepend":[{"literals":[int(x) for x in new.tolist()]},{"source_indices":physical[:-k]}],
                "append":[{"source_indices":physical[k:]},{"literals":[int(x) for x in new.tolist()]}],
                "rotate-left":[{"source_indices":physical[k:]},{"source_indices":physical[:k]}],
                "rotate-right":[{"source_indices":physical[-k:]},{"source_indices":physical[:-k]}],
                "reverse":[{"source_indices":physical[::-1]},{"source_indices":[]}],
                "disjoint":[{"literals":snapshot}]}[pattern]
            plan={"original":[int(x) for x in before],"write_indices":physical,"segments":segments}
            if expected(plan)[0]!=want:raise ValueError("independent snapshot mismatch")
            received=np.concatenate((a,b) if mode=="native" else (a.copy(),b.copy()),out=out)
            actual=backing.tolist()
            if review(plan,[int(x) for x in actual])["matched"]!=(actual==want):raise ValueError("receipt mismatch")
            c=stats["concatenate/"+pattern+"/"+mode];c["calls"]+=1;c["wrong"]+=actual!=want
            c["wrong_values"]+=sum(x!=y for x,y in zip(actual,want));c["guards_changed"]+=any(actual[i]!=before[i] for i in range(len(before)) if i not in physical);c["output_identity_wrong"]+=received is not out
            if actual!=want and len(examples)<8:
                examples.append({"plan":plan,"layout":layout,"dtype":dtype,"pattern":pattern,"before":[int(x) for x in before],"out_indices":physical,"expected":[int(x) for x in want],"actual":[int(x) for x in actual]})
    for n,dtype,layout,mode in itertools.product((3,7,12),("int32","int64","float64"),("contiguous","reversed","strided"),("native","staged")):
        backing=np.arange(4*n+6,dtype=dtype)+11
        base=backing[2:2+2*n] if layout!="strided" else backing[2:2+4*n:2]
        if layout=="reversed":base=base[::-1]
        out=base.reshape(2,n)
        before=backing.tolist();physical=list(range(2,2+2*n)) if layout!="strided" else list(range(2,2+4*n,2))
        if layout=="reversed":physical.reverse()
        if not np.shares_memory(out,backing):raise ValueError("fixture unexpectedly copied")
        parts=[out[1],out[0]]
        snapshot=parts[0].tolist()+parts[1].tolist()
        want=before[:]
        for idx,value in zip(physical,snapshot):want[idx]=value
        plan={"original":[int(x) for x in before],"write_indices":physical,"segments":[{"source_indices":physical[n:]},{"source_indices":physical[:n]}]}
        if expected(plan)[0]!=want:raise ValueError("independent stack snapshot mismatch")
        received=np.stack(parts if mode=="native" else [p.copy() for p in parts],out=out)
        actual=backing.tolist();
        if review(plan,[int(x) for x in actual])["matched"]!=(actual==want):raise ValueError("stack receipt mismatch")
        c=stats["stack/swap/"+mode];c["calls"]+=1;c["wrong"]+=actual!=want
        c["wrong_values"]+=sum(x!=y for x,y in zip(actual,want));c["guards_changed"]+=any(actual[i]!=before[i] for i in range(len(before)) if i not in physical);c["output_identity_wrong"]+=received is not out
        if actual!=want and len(examples)<9:
            examples.append({"plan":plan,"layout":layout,"dtype":dtype,"pattern":"stack-swap","before":[int(x) for x in before],"out_indices":physical,"expected":[int(x) for x in want],"actual":[int(x) for x in actual]})
    for n in (4,8,12):
        source=np.arange(n)+11;indices=[(i+1)%n for i in range(n)]
        want=[source.tolist()[i] for i in indices];np.take(source,indices,out=source)
        c=stats["take/nonaliased-index/native"];c["calls"]+=1;c["wrong"]+=source.tolist()!=want;c["wrong_values"]+=sum(a!=b for a,b in zip(source.tolist(),want))
    return {"numpy":np.__version__,"counts":dict(stats),"examples":examples}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
