"""Fetch permitted public feeds; never publish AI-generated answers automatically."""
from pathlib import Path
from datetime import datetime,timedelta,timezone
from urllib.request import Request,urlopen
from urllib.parse import urlencode
import json,xml.etree.ElementTree as ET,math
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data';DATA.mkdir(exist_ok=True)
now=datetime.now(timezone(timedelta(hours=5,minutes=45)))
def fetch(url):
    with urlopen(Request(url,headers={'User-Agent':'NepalAnswers/2.0 public information site'}),timeout=25) as r:
        raw=r.read(3_000_001)
        if len(raw)>3_000_000: raise ValueError('response too large')
        return raw
def write(name,obj):
    p=DATA/name;t=p.with_suffix('.tmp');t.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');t.replace(p)
def forex():
    q=urlencode({'page':1,'per_page':10,'from':str(now.date()-timedelta(days=7)),'to':str(now.date())})
    obj=json.loads(fetch('https://www.nrb.org.np/api/forex/v1/rates?'+q)); assert obj['status']['code']==200
    p=max(obj['data']['payload'],key=lambda x:x['date']); rates=[]
    for r in p['rates']:
        c=r['currency']; iso=c.get('iso3') or c.get('ISO3'); assert iso and len(iso)==3 and int(c['unit'])>0
        assert all(math.isfinite(float(r[k])) and float(r[k])>0 for k in ('buy','sell'))
        rates.append({'currency':{'iso3':iso,'unit':int(c['unit'])},'buy':r['buy'],'sell':r['sell']})
    assert rates and str(now.date()-timedelta(days=7))<=p['date']<=str(now.date())
    write('forex.json',{'date':p['date'],'fetched_at':now.isoformat(),'rates':rates,'source':'https://www.nrb.org.np/forex/'})
def trends():
    root=ET.fromstring(fetch('https://trends.google.com/trending/rss?geo=NP'))
    terms=[i.findtext('title','').strip() for i in root.findall('./channel/item')];terms=list(dict.fromkeys(t for t in terms if t and len(t)<=200)); assert terms, 'No trend items returned'
    path=DATA/'trend-candidates.json'; old=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'candidates':{}}
    for t in terms:
        k=t.casefold(); row=old['candidates'].setdefault(k,{'term':t,'first_seen':str(now.date()),'days_seen':[],'status':'needs editorial review'})
        row['days_seen']=sorted(set(row['days_seen']+[str(now.date())]));row['last_seen']=str(now.date())
    old['source']='https://trends.google.com/trending?geo=NP';old['last_success']=now.isoformat();write('trend-candidates.json',old)
for fn in (forex,trends):
    try: fn(); print(fn.__name__,'OK')
    except Exception as e: print(fn.__name__,'FAILED; prior snapshot retained:',e)
