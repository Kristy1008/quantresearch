"""Read-only inventory of prior stages and separately versioned additional rows."""
from core import *
import zipfile
from xml.etree import ElementTree as ET
def inventory():
    import pyarrow.parquet as pq
    files=[];fields=[]
    native=pd.read_parquet(P1/'data/processed/events.parquet').groupby('Series').Period.agg(['min','max','size']).to_dict('index')
    meta=pd.read_csv(P1/'output/macro_data_dictionary.csv').set_index('Series')
    g=pd.read_parquet(P1/'data/processed/gdp.parquet')
    native['GDPC1']={'min':g.index.min(),'max':g.index.max(),'size':len(g)}
    for base in (P1/'data',P1/'output',P1/'input',P2/'data',P2/'output',P2/'input',DATA):
        for path in sorted(base.rglob('*')):
            if not path.is_file():continue
            ext=path.suffix.lower();detail='';n=None
            rel=path.relative_to(P1).as_posix()
            if ext=='.xlsx':
                with zipfile.ZipFile(path) as book:
                    names=ET.fromstring(book.read('xl/workbook.xml')).findall('.//{*}sheet')
                    detail=', '.join(r.get('name') for r in names);n=len(names)
            elif ext=='.parquet':
                obj=pq.ParquetFile(path);n=obj.metadata.num_rows
                detail=', '.join(obj.schema.names[:20])
            elif ext=='.csv':
                with path.open('rb') as stream:
                    detail=stream.readline().decode('utf-8-sig',errors='replace').strip()[:400]
                    n=sum(1 for _ in stream)
            files.append(dict(Path=rel,Bytes=path.stat().st_size,SHA256=digest(path),RowsOrSheets=n,Detail=detail))
            if path.name=='manifest.json' and 'alfred' in rel:
                m=json.loads(path.read_text(encoding='utf8'))
                first=native.get(m['Series'],{})
                fields.append(dict(Ticker=m['Series'],Field='Value',Overrides='{}',Source='ALFRED',First=m.get('ArchiveFirstObservation',first.get('min')),Last=m.get('ArchiveLastObservation',first.get('max')),
                    Rows=m.get('ArchiveRows',first.get('size')),Timestamp=m.get('Downloaded',meta.DateRetrieved.get(m['Series'],'Unknown')),Through=str(m.get('RequestedAsOf',m.get('Downloaded')))[:10],ArchiveCreated=meta.ArchiveCreated.get(m['Series']),Status='Archive',Nulls=None,Path=rel,
                    Limitation='Availability proxy, includes dated changes and archive seeds'))
            if ext!='.json' or not (base in [P1/'data',P2/'data',DATA]):continue
            m=json.loads(path.read_text(encoding='utf8'))
            if not isinstance(m,dict) or 'fields' not in m or 'rows' not in m:continue
            par=path.with_suffix('.parquet');name=m.get('ticker')
            if not name and path.stem.endswith('_bydate'):name=json.loads(path.with_name(path.stem.removesuffix('_bydate')+'.json').read_text())['ticker']
            if not name:continue
            x=pd.read_parquet(par) if par.exists() else pd.DataFrame()
            ov=m.get('overrides',{})
            for col in sorted(set(m['fields'])|set(x.columns).difference(['date'])):
                z=x.loc[x[col].notna(),'date'] if col in x else pd.Series(dtype='datetime64[ns]')
                fields.append(dict(Ticker=name,Field=col,Overrides=json.dumps(ov,sort_keys=True),Source='Bloomberg Desktop',
                    First=str(z.min())[:10] if len(z) else None,Last=str(z.max())[:10] if len(z) else None,Rows=len(z),Timestamp=m.get('downloaded',m.get('time')),
                    Through=m.get('through',m.get('end')),Status=('Partial' if len(z)<len(x) else 'Observed') if len(z) else 'Unavailable',
                    Nulls=len(x)-len(z),Path=(par if par.exists() else path).relative_to(P1).as_posix(),
                    Limitation='Reference period, verify release and stage' if 'ACTUAL_RELEASE' in m['fields'] else
                        ('Rolling estimates, composition and backfill risk' if col.startswith('BEST') else 'Retrieved snapshot, historical revisions possible')))
    d=pd.DataFrame(fields).drop_duplicates()
    save(pd.DataFrame(files),'files');save(d,'inventory')
    print('Inventory',len(files),'files,',len(d),'series-field records')
    return d
if __name__=='__main__':inventory()
