import pandas as pd, json
from pandas.api.indexers import VariableOffsetWindowIndexer
from ns_window_receipt import expected_rows,review
L=-9223372036854775807; H=9223372036854775807; D=86400000000000
b=pd.Timestamp('2026-12-29T12:00:00').value
cases={'low_asc':[L,L+1,L+D],'high_desc':[H,H-1,H-D],'high_interior_desc':[H,H-1,H-2,H-1-D],'modern_desc':[b+1,b,b-1,b-D],'isolated_low':[L+D],'modern_asc':[b-1,b,b+1,b+D],'low_two_asc':[L+D-1,L+D],'low_exact_asc':[L,L+D],'high_two_desc':[H-1,H-D],'high_exact_desc':[H,H-D]}
rows=[]
for name,ns in cases.items():
 idx=pd.to_datetime(ns,unit='ns');assert idx.asi8.tolist()==ns
 direction=1 if ns[-1]>=ns[0] else -1
 for offset_name,offset in [('BusinessDay',pd.offsets.BusinessDay(1)),('Day',pd.offsets.Day(1))]:
  try: boundary=(idx[-1]-direction*offset).value; boundary_ok=boundary==ns[-1]-direction*D
  except Exception as e:boundary_ok=False;boundary=None;error=type(e).__name__
  all_offsets=[]
  for i,t in enumerate(idx):
   try:all_offsets.append({'row':i,'ns':str((t-direction*offset).value)})
   except Exception as e:all_offsets.append({'row':i,'error':type(e).__name__})
  for closed in ('right','left','both','neither'):
   row={'case':name,'offset':offset_name,'closed':closed,'expected_nudge_free_boundary':str(ns[-1]-direction*D),'native_boundary':str(boundary) if boundary is not None else None,'boundary_ok':boundary_ok,'all_offsets_representable':all('ns' in x for x in all_offsets),'offset_error_rows':[x['row'] for x in all_offsets if 'error' in x],'loop_offset_error_rows':[x['row'] for x in all_offsets[1:] if 'error' in x]}
   if not boundary_ok:
    row['stage']='calendar_arithmetic';row['error']=error if boundary is None else 'different_boundary';rows.append(row);continue
   lo=min(ns[-1],boundary);hi=max(ns[-1],boundary);expected=[i for i,v in enumerate(ns) if ((v>lo or (v==lo and (closed in ('both','left') if direction==1 else closed in ('both','right')))) and (v<hi or (v==hi and (closed in ('both','right') if direction==1 else closed in ('both','left')))))];row['expected']=expected
   plan={'index_ns':[str(v) for v in ns],'boundary_ns':str(boundary),'direction':direction,'closed':closed}
   if expected_rows(plan)!=expected:raise ValueError('independent oracle disagreement')
   try:
    ix=VariableOffsetWindowIndexer(index=idx,offset=offset);a,z=ix.get_window_bounds(num_values=len(idx),min_periods=1,center=False,closed=closed);row['got']=list(range(int(a[-1]),int(z[-1])));s=pd.Series([2**i for i in range(len(ns))],index=idx).rolling(ix,min_periods=1,closed=closed).sum().iloc[-1];row['last_sum']=None if pd.isna(s) else int(s);row['stage']='comparison'; rr=review(plan,row['got']);assert rr['matches']==(row['got']==expected)
   except Exception as e:row['stage']='window_bounds';row['error']=type(e).__name__
   rows.append(row)
nudge={}
for label,t,n in [('min_minus',pd.Timestamp.min,-1),('max_plus',pd.Timestamp.max,1)]:
 try:r=t+pd.offsets.Nano(n);nudge[label]='NaT' if pd.isna(r) else str(r.value)
 except Exception as e:nudge[label]=type(e).__name__
print(json.dumps({'pandas':pd.__version__,'index_ns':{k:[str(x) for x in v] for k,v in cases.items()},'nudge':nudge,'cases':rows},separators=(',',':'),sort_keys=True))
