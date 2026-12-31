"""Native local SQLite ORM result type tests, no server or database writes."""
import enum,itertools,hashlib,json
import sqlalchemy as sa
from enum_domain_receipt import review

class OrderStatus(enum.Enum):open=1;closed=2
class TicketStatus(enum.Enum):open=1;closed=2
class InvoiceStatus(enum.Enum):open=1;closed=2
DOMAINS={OrderStatus:'order-status',TicketStatus:'ticket-status',InvoiceStatus:'invoice-status'}

def run():
    rows=[]
    for order in itertools.permutations(DOMAINS):
        for labels in (('open','closed'),('closed','open'),('open','open')):
            for cached in (True,False):
                engine=sa.create_engine('sqlite://')
                plan=[];actual=[]
                try:
                    with engine.connect() as conn:
                        if not cached:conn=conn.execution_options(compiled_cache=None)
                        for i,(cls,label) in enumerate(itertools.product(order,labels)):
                            key=f'q{i}';plan.append(dict(query_id=key,domain=DOMAINS[cls],member=label))
                            # Observe the actual result type, never the requested Enum class.
                            value=conn.scalar(sa.select(sa.type_coerce(sa.literal(label),sa.Enum(cls))))
                            actual.append(dict(query_id=key,domain=DOMAINS.get(type(value),'unregistered') if value is not None else None,member=value.name if isinstance(value,enum.Enum) else str(value) if value is not None else None))
                finally:engine.dispose()
                r=review(plan,actual)
                if not cached:assert r['matched'],r
                rows.append({'order':[DOMAINS[c] for c in order],'labels':labels,'cached':cached,'report':r})
    return {'sqlalchemy':sa.__version__,'cases':len(rows),'queries':len(rows)*6,'cached_wrong_domains':sum(sum(not x['domain_matches'] for x in r['report']['wrong_results']) for r in rows if r['cached']),
            'uncached_wrong_domains':sum(sum(not x['domain_matches'] for x in r['report']['wrong_results']) for r in rows if not r['cached']),
            'wrong_member_labels':sum(sum(not x['member_matches'] for x in r['report']['wrong_results']) for r in rows),
            'rows_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
