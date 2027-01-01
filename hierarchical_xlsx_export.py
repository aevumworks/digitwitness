"""Write a new literal hierarchical XLSX and verify actual cells before publication."""
import argparse,csv,hashlib,io,json,os,tempfile,re,zipfile
from pathlib import Path
from hierarchical_csv_receipt import bounded,project
from hierarchical_xlsx_receipt import check


# Only repair freshly generated literal inline cell text. XML readers
# normalize literal CR and CRLF; a character reference preserves each CR.
_INLINE_TEXT=re.compile(rb'(<t(?:\s[^<>]*)?>)([^<]*)(</t>)')


def preserve_generated_cr(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as source:
        name='xl/worksheets/sheet1.xml'
        xml=source.read(name)
        corrected=_INLINE_TEXT.sub(lambda m:m[1]+m[2].replace(b'\r',b'&#13;')+m[3],xml)
        if corrected==xml:return raw
        output=io.BytesIO()
        with zipfile.ZipFile(output,'w') as target:
            for entry in source.infolist():
                target.writestr(entry,corrected if entry.filename==name else source.read(entry))
        return output.getvalue()


def encode(source,depth):
    import openpyxl
    from openpyxl.utils.exceptions import IllegalCharacterError
    data=project(source,depth)
    if not data['rows']:raise ValueError('a nonempty data roster is required for this workbook layout')
    id_header=next(csv.reader(io.StringIO(source.decode('utf-8-sig'),newline=''),strict=True))[0]
    workbook=openpyxl.Workbook();sheet=workbook.active;sheet.title='Data'
    def assign(row,col,value):
        if value is not None:
            if len(value)>32767:raise ValueError('cell text exceeds Excel limit')
            try:
                cell=sheet.cell(row,col,value);cell.data_type='s'
            except IllegalCharacterError:raise ValueError('unsupported XML cell character') from None
    try:
        assign(1,1,id_header)
        for col,labels in enumerate(data['columns'],2):
            for row,label in enumerate(labels,1):assign(row,col,label)
        # Explicit blank spacer before data, no merge or type inference.
        for row,record in enumerate(data['rows'],depth+2):
            for col,value in enumerate([record['id'],*record['values']],1):assign(row,col,value)
        out=io.BytesIO();workbook.save(out)
    finally:workbook.close()
    raw=preserve_generated_cr(out.getvalue());receipt=check(source,depth,raw)
    if not receipt['accepted']:raise ValueError('actual workbook failed independent cell receipt')
    return raw,receipt


def publish(new_path,raw):
    target=Path(new_path);fd,name=tempfile.mkstemp(dir=target.parent,prefix='.hierarchical-xlsx-');staged=Path(name)
    try:
        with os.fdopen(fd,'wb') as stream:stream.write(raw)
        if staged.read_bytes()!=raw:raise OSError('staged workbook bytes changed')
        os.link(staged,target)
    finally:staged.unlink(missing_ok=True)


def deliver(source_path,depth,pin,target):
    source=bounded(source_path)
    if hashlib.sha256(source).hexdigest()!=pin:raise ValueError('approved CSV digest mismatch')
    raw,report=encode(source,depth);publish(target,raw);return report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('--header-depth',type=int,required=True);p.add_argument('--source-sha256',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    try:r=deliver(a.source,a.header_depth,a.source_sha256,a.out)
    except (OSError,ValueError,TypeError,ImportError,KeyError,RecursionError,csv.Error):print(json.dumps({'status':'unavailable'}));return 2
    print(json.dumps(r,sort_keys=True));return 0

if __name__=='__main__':raise SystemExit(main())
