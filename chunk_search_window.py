"""Search a verified, approved non-null window using Arrow's native kernel."""
from chunk_search_receipt import expected

def approved_window_search(values,plan):
    # The contract is bounded and independent. Verifying Python values may
    # allocate; this adapter does not claim an allocation-free full workflow.
    import pyarrow as pa
    import pyarrow.compute as pc
    want,total,offset,count=expected(plan)
    if not isinstance(values,(pa.Array,pa.ChunkedArray)) or len(values)!=total:
        raise ValueError("actual Arrow array length")
    typ=values.type
    if (typ!=pa.int64() and not (pa.types.is_run_end_encoded(typ) and typ.value_type==pa.int64())):
        raise ValueError("verified signed int64 or run-end int64 only")
    if values.to_pylist()!=[x for chunk in plan["chunks"] for x in chunk]:
        raise ValueError("actual source differs from approved logical values")
    trimmed=values.slice(offset,count)
    if len(trimmed)!=count:
        raise ValueError("approved valid window extent")
    qa=pa.array(plan["needles"],type=pa.int64())
    local=pc.search_sorted(trimmed,qa,side=plan["side"]).to_pylist()
    adapted=[None if x is None else x+offset for x in local]
    if adapted!=want:
        raise ValueError("native trimmed search differs from approved insertion indices")
    return trimmed,adapted
