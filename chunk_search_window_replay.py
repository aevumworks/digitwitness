"""Native controls: trim the separately approved valid window without merging chunks."""
import itertools,json
from collections import defaultdict
import pyarrow as pa,pyarrow.compute as pc
from chunk_search_replay import partitions
from chunk_search_receipt import expected,review
from chunk_search_window import approved_window_search

def buffer_refs(a):
    # Local address equality only; no addresses are recorded in the report.
    return {(b.address,b.size) for c in a.chunks for b in c.buffers() if b is not None and b.size}

def run():
    counts=defaultdict(lambda:dict(calls=0,needles=0,native_wrong=0,trimmed_wrong=0,wrong_native_positions=0,wrong_trimmed_positions=0,valid_window_wrong=0,new_buffer_calls=0))
    examples=[]
    nums=[[-2,0,0,4],[-3],[2,2],[-4,-1,7,9],[0,0,0],[1,3,5,7,9]]
    for base,n_null,place in itertools.product(nums,range(1,4),("start","end")):
        values=[None]*n_null+base if place=="start" else base+[None]*n_null
        needles=sorted({min(base)-1,*base,max(base)+1})+[None]
        qa=pa.array(needles,type=pa.int64())
        for raw_parts in partitions(values):
            for empty,encoding,side in itertools.product((False,True),("plain","run-end"),("left","right")):
                parts=raw_parts if not empty else [[]]+list(itertools.chain.from_iterable((p,[]) for p in raw_parts))
                plan={"chunks":parts,"needles":needles,"side":side,"null_placement":place}
                want,total,offset,count=expected(plan)
                chunks=[pa.array(p,type=pa.int64()) for p in parts]
                if encoding=="run-end":chunks=[pc.run_end_encode(a) for a in chunks]
                a=pa.chunked_array(chunks)
                # Do not infer the approved valid window from a potentially
                # incomplete null-count metadata field on encoded arrays.
                trimmed,adapted=approved_window_search(a,plan)
                valid=trimmed.to_pylist()==base and len(trimmed)==count
                native=pc.search_sorted(a,qa,side=side).to_pylist()
                native_receipt=review(plan,native);trimmed_receipt=review(plan,adapted)
                key=encoding+"/"+place+"/"+("with-empty" if empty else "nonempty")
                r=counts[key];r["calls"]+=1;r["needles"]+=len(needles);r["native_wrong"]+=not native_receipt["matched"];r["trimmed_wrong"]+=not trimmed_receipt["matched"];r["valid_window_wrong"]+=not valid
                r["wrong_native_positions"]+=len(native_receipt["changed_needle_indices"])
                r["wrong_trimmed_positions"]+=len(trimmed_receipt["changed_needle_indices"])
                r["new_buffer_calls"]+=bool(buffer_refs(trimmed)-buffer_refs(a))
                if not native_receipt["matched"] and len(examples)<8:
                    examples.append({"plan":plan,"native":native,"trimmed":adapted,"expected":want,"encoding":encoding,"same_buffer_refs":not bool(buffer_refs(trimmed)-buffer_refs(a))})
    return {"pyarrow":pa.__version__,"counts":dict(counts),"examples":examples}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
