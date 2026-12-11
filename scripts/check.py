from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
import json
root=Path(__file__).resolve().parents[1];pub=root/'public';errors=[]
class Links(HTMLParser):
    def __init__(self,path): super().__init__();self.path=path
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k not in ('href','src') or not v: continue
            u=urlsplit(v)
            if u.scheme or u.netloc or not u.path: continue
            p=(pub/u.path.lstrip('/') if u.path.startswith('/') else self.path.parent/u.path)
            if not p.exists():errors.append((str(self.path.relative_to(pub)),v))
r=json.loads((root/'guides.json').read_text());assert len(r)==len({x['slug'] for x in r})
for x in r: assert (pub/'guides'/f"{x['slug']}.html").exists()
for p in pub.rglob('*.html'): Links(p).feed(p.read_text(encoding='utf-8'))
assert not errors,errors
print(f'PASS: {len(r)} guides, {len(list(pub.rglob("*.html")))} HTML pages, internal href/src targets exist')
