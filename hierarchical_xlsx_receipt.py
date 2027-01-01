"""Review a literal multi-header CSV delivery after an actual XLSX export."""
import argparse,hashlib,io,json
from zipfile import BadZipFile
from hierarchical_csv_receipt import bounded,project,review,MAX_BYTES,MAX_ROWS,MAX_COLUMNS,MAX_CELLS


def observed_excel(raw,depth,width):
    import openpyxl
    if type(raw) is not bytes or len(raw)>MAX_BYTES:raise ValueError('bounded XLSX file required')
    with io.BytesIO(raw) as stream:
        workbook=openpyxl.load_workbook(stream,read_only=True,data_only=False)
        try:
            if len(workbook.worksheets)!=1:raise ValueError('one explicit worksheet required')
            sheet=workbook.active
            if (sheet.max_column!=width+1 or not depth+1<=sheet.max_row<=MAX_ROWS+depth+1
                    or (sheet.max_row-depth-1)*width>MAX_CELLS):raise ValueError('worksheet roster unavailable')
            records=[]
            for row in sheet.iter_rows():
                if any(c.data_type=='f' or (c.value is not None and type(c.value) is not str) for c in row):raise ValueError('formula or nontext cell outside literal contract')
                records.append([c.value for c in row])
        finally:workbook.close()
    head=records[:depth]
    if not head[0][0] or any(row[0] is not None for row in head[1:]) or any(x is not None for x in records[depth]):raise ValueError('explicit header/spacer structure required')
    columns=[list(c) for c in zip(*(r[1:] for r in head))]
    rows=[{'id':row[0],'values':row[1:]} for row in records[depth+1:]]
    return {'columns':columns,'rows':rows}


def check(source,depth,xlsx):
    approved=project(source,depth)
    result=review(source,depth,observed_excel(xlsx,depth,len(approved['columns'])))
    return {**result,'source_sha256':hashlib.sha256(source).hexdigest(),'workbook_sha256':hashlib.sha256(xlsx).hexdigest()}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('xlsx');p.add_argument('--header-depth',type=int,required=True);p.add_argument('--source-sha256',required=True);a=p.parse_args()
    try:
        source=bounded(a.source)
        if hashlib.sha256(source).hexdigest()!=a.source_sha256:raise ValueError('source digest mismatch')
        r=check(source,a.header_depth,bounded(a.xlsx))
    except (OSError,ValueError,TypeError,ImportError,KeyError,RecursionError,BadZipFile):
        print(json.dumps({'status':'unavailable'}));return 2
    print(json.dumps(r,sort_keys=True));return 0 if r['accepted'] else 1

if __name__=='__main__':raise SystemExit(main())
