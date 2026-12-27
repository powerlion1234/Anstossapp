import concurrent.futures, json, os, time, urllib.parse, urllib.request
from pathlib import Path
ROOT=Path('app/src/main/assets'); ROOT.mkdir(parents=True,exist_ok=True)
players=json.load(open('players.json',encoding='utf-8'))
UA={'User-Agent':'Anstoss-Fussballquiz/1.0 (portrait asset downloader)'}
def fetch(url,timeout=12):
    req=urllib.request.Request(url,headers=UA)
    with urllib.request.urlopen(req,timeout=timeout) as r: return r.read()
def slug(s): return ''.join(c.lower() if c.isalnum() else '-' for c in s).strip('-')
# Resolve all page thumbnails in batches; missing/failed entries stay gracefully absent.
urls={}
for start in range(0,len(players),50):
    batch=players[start:start+50]
    q=urllib.parse.urlencode({'action':'query','format':'json','redirects':1,'prop':'pageimages','piprop':'thumbnail','pithumbsize':420,'pilimit':50,'titles':'|'.join(t for _,t in batch)})
    try:
        data=json.loads(fetch('https://en.wikipedia.org/w/api.php?'+q,15))['query']
        redirects={x['from']:x['to'] for x in data.get('normalized',[])+data.get('redirects',[])}
        pages={x['title']:x for x in data['pages'].values()}
        for name,title in batch:
            for _ in range(3): title=redirects.get(title,title)
            thumb=pages.get(title,{}).get('thumbnail',{}).get('source')
            if thumb: urls[name]=thumb
    except Exception as e: print('Wikipedia-Batch übersprungen:',e)

def save(item):
    name,url=item; path=ROOT/'photos'/ (slug(name)+'.jpg'); path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and path.stat().st_size>1500: return name,str(path.relative_to(ROOT))
    try:
        data=fetch(url,12)
        if len(data)<1500: return None
        path.write_bytes(data); return name,str(path.relative_to(ROOT))
    except Exception as e:
        print('Foto fehlt:',name,str(e)); return None
out={}
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
    for result in ex.map(save,urls.items()):
        if result: out[result[0]]=result[1]
(ROOT/'photos.js').write_text('window.PHOTOS='+json.dumps(out,ensure_ascii=False)+';',encoding='utf-8')
print('Spielerfotos geladen:',len(out),'von',len(players))
