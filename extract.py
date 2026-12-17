"""Rebuild the three compact tables from the Board workbook, H.4.1 archive and 26 PDFs."""
from pathlib import Path
from datetime import date, timedelta
import sys, csv, hashlib, zipfile, re, subprocess
from decimal import Decimal
from xml.etree import ElementTree as ET

BOOK = 'https://www.federalreserve.gov/publications/files/section-11s-btfp-transaction-specific-disclosures-03-12-25.xlsx'
H41 = 'https://www.federalreserve.gov/datadownload/Output.aspx?rel=H41&filetype=zip'
HASH = '15588b715493654fcfce099979b90debbb70303752c9d5499da4028f1554ea82'
ARCHIVE = '0d58de73c7b49f09fd579f9dc37ba98a450ef740f9e9cd8c195e349ce3608510'

def scaled(value,unit):
    raw=Decimal(value)*unit
    assert abs(raw-round(raw))<Decimal('.01')
    return round(raw)

def advances(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==HASH
    with zipfile.ZipFile(path) as z:
        sheet=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
    banks={}
    key={3380:'1216321',3381:'1216321',3513:'1216321',7740:'276579',7349:'35301',7381:'694904'}
    for row in sheet.findall('.//{*}row'):
        no=int(row.attrib['r'])
        if no<2:continue
        a={v.attrib['r'].rstrip('0123456789'):v.findtext('{*}v') for v in row.findall('{*}c')}
        start,mat,paid=(date(1899,12,30)+timedelta(days=int(a[k])) for k in 'ABD')
        assert (mat-start).days==int(a['C']) and start<paid<=mat
        if no in key:assert a['I']==key.pop(no)
        bank=banks.setdefault(a['I'],len(banks)+1)
        assert (a['I']=='4114567' and paid>date(2023,5,1))==(no in (41,815))
        yield no,start,mat,paid,bank,scaled(a['K'],100),scaled(a['L'],10000)
    assert not key and len(banks)==1806 and no==9813

def levels(path):
    # Later vintages include new dates. Compare extracted rows separately.
    print('H.4.1 archive identical to original',hashlib.sha256(path.read_bytes()).hexdigest()==ARCHIVE)
    names=['H0.RESPPALDK_N.WW','H0.RESPPALDK_XAW_N.WW']
    data={key:{} for key in names}
    start=date(2023,3,15)
    end=date(2025,3,12)
    with zipfile.ZipFile(path) as z,z.open('H41_data.xml') as f:
        key=None
        for row in f:
            if b'SERIES_NAME=' in row:
                key=re.search(rb'SERIES_NAME="([^"]+)"',row)[1].decode()
            if key not in data or b'OBS_STATUS="A"' not in row:continue
            d=date.fromisoformat(re.search(rb'TIME_PERIOD="([^"]+)"',row)[1].decode())
            if start<=d<=end:
                assert d.weekday()==2 and d not in data[key]
                data[key][d]=int(re.search(rb'OBS_VALUE="(\d+)"',row)[1])
    assert set(data[names[0]])==set(data[names[1]])=={start+timedelta(days=7*i) for i in range(105)}
    for d in sorted(data[names[0]]):yield d,*(data[k][d] for k in names)

def reports(folder):
    months='January February March April May June July August September October November December'.split()
    files=sorted(folder.glob('13-3-report-btfp-*.pdf'))
    assert len(files)==26
    for p in files:
        out=subprocess.run(['pdftotext','-layout',str(p),'-'],capture_output=True,check=True)
        doc=' '.join(out.stdout.decode('utf-8').split())
        assert 'nearest thousand' in doc
        m=re.findall(r'As of (\w+) (\d+), (202[345])',doc)[-1]
        d=date(int(m[2]),months.index(m[0])+1,int(m[1]))
        # The first report places Treasury protection BEFORE its table.
        vv=[int(s.replace(',',''))for s in re.findall(r'\$\s?([\d,]+)',doc) if s!='25']
        B,C,Y=vv[-3:]
        assert B%1000==C%1000==Y%1000==0
        yield d,B,C,Y,'https://www.federalreserve.gov/publications/files/'+p.name,hashlib.sha256(p.read_bytes()).hexdigest()

def rebuild(book,archive,folder,target):
    target.mkdir(exist_ok=True,parents=True)
    for file,header,rows in [
        ('loans.csv','row start maturity final bank cents bp',advances(book)),
        ('h41.csv','wednesday close_millions average_millions',levels(archive)),
        ('reports.csv','asof balance_usd pledge_usd accrual_usd url sha256',reports(folder))]:
        with (target/file).open('w',encoding='utf-8',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(header.split())
            w.writerows(rows)
        print(file,hashlib.sha256((target/file).read_bytes()).hexdigest())

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run without -O')
    if len(sys.argv)!=5:raise SystemExit('Usage: python extract.py btfp.xlsx fed.zip periodic new_directory')
    rebuild(*map(Path,sys.argv[1:]))
