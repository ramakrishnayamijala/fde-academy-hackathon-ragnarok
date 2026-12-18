"""Clause index, reviewed media, register and time-aware lookup."""
import hashlib, json, math, os, re
from collections import Counter
from datetime import date, datetime
from pathlib import Path
import docx
import openpyxl
import pymupdf as pdf

HERE = Path(__file__).resolve().parent
DATA = Path(os.getenv('DATA_DIR', HERE.parent/'data')).resolve()
ROOT = DATA/'documents'
TODAY = date(2026,12,18)
FILES = {p.name:p for p in ROOT.rglob('*') if p.is_file() and '_archive' not in p.parts}
chunks = {}
events = {}
media = {}
warnings = []

def path(prefix):
    return next(p for n,p in FILES.items() if n.startswith(prefix))

def add(p,loc,body):
    ref = f'{p.name}, {loc}'
    chunks[ref] = ' '.join(body.split())
    return ref

def get(prefix,loc):
    ref = f'{path(prefix).name}, {loc}'
    return chunks[ref],ref

def when(text,default=TODAY):
    for fmt,pattern in [('%Y-%m-%d',r'\d{4}-\d\d-\d\d'),('%d %B %Y',r'\d{1,2} [A-Za-z]+ \d{4}'),('%d %b %Y',r'\d{1,2} [A-Za-z]+ \d{4}')]:
        for m in re.findall(pattern,text):
            try:
                return datetime.strptime(m,fmt).date()
            except ValueError:
                pass
    return default

for row in json.loads((HERE/'reviewed.json').read_text(encoding='utf8')):
    p = FILES.get(row['file'])
    if not p or hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']:
        warnings.append(row['file'])
        continue
    ref = add(p,row['locator'],row['text'])
    match = re.search(r'CL-\d+-\d+',row['text'])
    media[p.name.split('-')[-1][:2] if p.name.startswith('Circular') else (p.parent.name[:2] if match else p.name[:2]),match[0] if match else '']=(row['text'],ref)

for p in sorted(FILES.values()):
    prefix = p.name[:2]
    try:
        if prefix in ('01','02','03','14','15','16') and p.suffix=='.pdf':
            with pdf.open(p) as f:
                raw='\n'.join(page.get_text().split('LaneSure General Insurance Limited')[0] for page in f)
            raw=raw.replace('E-\n','E-')
            pat=r'(?m)^(\d+\.\d+|E-\d\d)\n' if prefix=='16' else r'(?m)^([A-Z]\d+A?)\n|^(Schedule [ABC]):'
            marks=list(re.finditer(pat,raw))
            for i,m in enumerate(marks):
                loc=m[0].strip(':\n')
                if prefix=='16' and raw[:m.start()].rfind('Annexure C: Register of endorsements')>len(raw)*.6:
                    if not loc.startswith('E-'):
                        continue
                    end=raw.find('\nE-',m.end())
                    loc='Annexure C '+loc
                else:
                    end=marks[i+1].start() if i+1<len(marks) else len(raw)
                add(p,loc,raw[m.end():end])
        elif p.name.startswith('Circular') and 'scanned' not in p.name:
            with pdf.open(p) as f:
                add(p,'page 1',f[0].get_text())
        elif prefix=='04':
            raw='\n'.join(x.text for x in docx.Document(p).paragraphs)
            for n,body in re.findall(r'(?ms)^(\d+)\. (.*?)(?=^\d+\. |\Z)',raw):
                add(p,'section '+n,body)
        elif p.name.startswith('bulletin'):
            for i,line in enumerate(p.read_text(encoding='utf8').splitlines(),1):
                g=re.search(r'garage (G-\d+)',line,re.I)
                if g and 'cashless' in line:
                    series=events.setdefault(g[1],[])
                    if 'Correction' in line and series:
                        series.pop()
                    series.append((when(line),'no' if 'suspended' in line else 'yes',add(p,'line '+str(i),line)))
    except Exception as exc:
        warnings.append(p.name+' '+type(exc).__name__)

network=openpyxl.load_workbook(path('07'))['Network']
for i,row in enumerate(network.values,1):
    if i>2 and str(row[0]).startswith('G-'):
        events.setdefault(row[0],[]).append((date(2026,11,1),row[3].lower(),add(path('07'),f'Network row {i}',' '.join(map(str,row)))))
labour=openpyxl.load_workbook(path('26'))
rates={}
for i,row in enumerate(labour['Rates_2026'].values,1):
    if i>1 and type(row[2])==int:
        for tier in range(1,4):
            formula=row[2+tier]
            if formula!=f'=ROUND(C{i}*Multipliers!$B${tier+1},0)':
                continue
            factor=labour['Multipliers'][f'B{tier+1}'].value
            value=int(row[2]*factor+.5)
            ref=add(path('26'),f'Rates_2026 {chr(67+tier)}{i} and Multipliers B{tier+1}',f'{row[0]} {row[1]} labour tier {tier} ₹{row[2]} × {factor} = ₹{value}')
            rates[row[0].lower(),tier]=(value,ref)

def version(day):
    return max((when(get(p,'A1')[0],date.min),p) for p in ('01','02','15') if when(get(p,'A1')[0],date.min)<=day)[1]

def tokens(text):
    return [w.rstrip('s') for w in re.findall(r'[a-z0-9]+(?:-\d+)*',text.lower()) if w not in 'the that what how can do a to of and on for is in an my from are it at by'.split()]

index={r:Counter(tokens(t)) for r,t in chunks.items()}
df=Counter(w for bag in index.values() for w in bag)
avg=sum(map(lambda b:sum(b.values()),index.values()))/len(index)
aliases={'rc':'registration certificate digilocker','flatbed':'towing','hauled':'towing','spoiler':'fibreglass','notify':'intimate','report':'intimate','mileage':'odometer','windscreen':'windshield','paint':'painting','delay':'complaint','deadline':'within','waiver':'relief','night':'night-time','tyre':'tyres','frequency':'update','tow':'towing','bonus':'ncb','contact':'phone'}
def search(q,enhanced=True,scope=None):
    terms=tokens(q)
    if enhanced:
        terms+=tokens(' '.join(aliases.get(t,'') for t in terms))
    v=version(when(q))
    scores={}
    for r,b in index.items():
        if scope and not r.startswith(scope):
            continue
        if enhanced and r[:2] in ('01','02','15') and r[:2]!=v:
            continue
        norm=.25+.75*sum(b.values())/avg
        score=sum(math.log((len(index)+1)/(df[t]+.5))*b[t]*2.2/(b[t]+1.2*norm) for t in terms if b[t])
        if enhanced:
            if r.endswith('E-09') or r.endswith('E-05'):
                continue
            if r.startswith('20') and when(q)<date(2027,1,1):
                continue
            if 'CL-' in chunks[r] and r.startswith(('SV','Authorisation','helpline','chat')) and re.search('CL-\\d+-\\d+',chunks[r])[0].lower() not in q.lower():
                continue
            if r.startswith('Circular') and 'withdraw' in chunks[r].lower():
                score*=.4
        if score:
            scores[r]=score
    return sorted(scores,key=scores.get,reverse=True)[:5]
