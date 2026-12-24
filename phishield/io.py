from __future__ import annotations
import csv, io, json
MAX_BYTES=1_000_000
MAX_ROWS=1000
MAX_COLUMNS=40
MAX_CELL=4000
MAX_CHARS=1_000_000

def validate(rows):
    if not isinstance(rows,list) or not 1 <= len(rows) <= MAX_ROWS:
        raise ValueError('Provide 1–1000 records.')
    if not all(isinstance(r,dict) and r for r in rows):
        raise ValueError('Records must be nonempty flat objects.')
    headers=list(dict.fromkeys(k for row in rows for k in row))
    if not 1 <= len(headers) <= MAX_COLUMNS or any(not isinstance(k,str) or not k.strip() or len(k)>100 for k in headers):
        raise ValueError('Use 1–40 nonempty column names (up to 100 characters).')
    out=[]; total=0
    for row in rows:
        clean={}
        for k in headers:
            v=row.get(k)
            if v is not None and not isinstance(v,(str,int,float,bool)):
                raise ValueError('Nested data is not supported. Use flat records.')
            s='' if v is None else str(v)
            if len(s)>MAX_CELL: raise ValueError('Cell exceeds 4,000 characters.')
            total+=len(s); clean[k]=s
        out.append(clean)
    if total>MAX_CHARS: raise ValueError('Dataset exceeds 1 million characters.')
    return out

def parse(raw, kind):
    if len(raw)>MAX_BYTES: raise ValueError('Input exceeds 1 MB.')
    try: text=raw.decode('utf-8-sig')
    except UnicodeDecodeError as exc: raise ValueError('Use UTF-8 encoded data.') from exc
    if kind=='text': return validate([{'clinical_note':text}])
    if kind=='json':
        try: obj=json.loads(text)
        except (ValueError,RecursionError) as exc: raise ValueError('Invalid JSON.') from exc
        return validate([obj] if isinstance(obj,dict) else obj)
    if kind!='csv': raise ValueError('Unsupported format.')
    try:
        reader=csv.DictReader(io.StringIO(text),strict=True)
        if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames): raise ValueError('CSV needs unique headers.')
        rows=[]
        for row in reader:
            if None in row or any(v is None for v in row.values()): raise ValueError('CSV row has the wrong number of fields.')
            rows.append(row)
            if len(rows)>MAX_ROWS: raise ValueError('Maximum 1,000 rows.')
    except csv.Error as exc: raise ValueError('Invalid CSV.') from exc
    return validate(rows)

def _safe(v):
    s='' if v is None else str(v)
    return "'"+s if s.lstrip().startswith(('=','+','-','@')) or s.startswith(('\t','\r','\n')) else s

def csv_bytes(rows):
    if not rows: return b''
    headers=list(rows[0]); buf=io.StringIO(newline='')
    writer=csv.writer(buf); writer.writerow([_safe(k) for k in headers]); writer.writerows([[_safe(row.get(k,'')) for k in headers] for row in rows]); return buf.getvalue().encode('utf-8-sig')
