import itertools,json,warnings
import pandas as pd
warnings.filterwarnings('ignore',category=FutureWarning)

def oracle(domains,rows):
 out={k:[0,0,None] for k in itertools.product(*domains)}
 for a,b,n in rows:
  v=out[(a,b)];v[0]+=1
  if n is not None:v[1]+=1;v[2]=(v[2] or 0)+n
 return out

def run(domains,rows,mode):
 frame=pd.DataFrame({'region':pd.Categorical([x[0] for x in rows],categories=domains[0]),'period':pd.Categorical([x[1] for x in rows],categories=domains[1]),'amount':pd.array([x[2] for x in rows],dtype='Int64')})
 kw={} if mode=='default' else {'observed':mode!='full'}
 g=frame.groupby(['region','period'],**kw);size=g.size();count=g.amount.count();amount=g.amount.sum(min_count=1)
 if mode=='explicit_roster':
  idx=pd.MultiIndex.from_product(domains,names=['region','period']);size=size.reindex(idx,fill_value=0);count=count.reindex(idx,fill_value=0);amount=amount.reindex(idx)
 result={k:[int(size[k]),int(count[k]),None if pd.isna(amount[k]) else int(amount[k])] for k in size.index}
 return result

def fixtures():
 for domains in ((['North','South'],['Jan','Feb','Mar']),(['North','South','West'],['Jan','Feb','Mar','Apr'])):
  for rows in ([('North','Jan',5),('North','Jan',-5),('South','Feb',None)],[('North','Jan',0),('South','Feb',None),('South','Feb',2)],[]):yield list(domains),rows

def main():
 out=[]
 for domains,rows in fixtures():
  expected=oracle(domains,rows)
  for m in ('default','observed','full','explicit_roster'):
   r=run(domains,rows,m);diff=[k for k,v in expected.items() if k in r and r[k]!=v];out.append({'domains':list(map(len,domains)),'rows':len(rows),'mode':m,'groups':len(r),'expected_groups':len(expected),'missing':len(expected.keys()-r.keys()),'wrong':len(diff),'matched':r==expected,'empty_zero':sum(v[0]==0 and v[2]==0 for v in r.values())})
 print(json.dumps({'pandas':pd.__version__,'cases':out},indent=2))

if __name__=='__main__':main()
