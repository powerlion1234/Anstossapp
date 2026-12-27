# Spielerfotos: mehrere Quellen nacheinander, mit Zwischenspeicher
import concurrent.futures,hashlib,json,os,re,time,unicodedata,urllib.parse
from squad import get as get_json
import urllib.request,urllib.error
UA={'User-Agent':'Anstoss-App/1.0 (privates Fussball-Quiz)'}
def raw(u):
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read()
        except urllib.error.HTTPError as e:
            if e.code==404 or k==5: raise
            time.sleep(int(e.headers.get('Retry-After') or 0) or 3*(k+1))
        except Exception:
            if k==5: raise
            time.sleep(3*(k+1))
def plain(s): return ''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c)).lower()
def wiki(lang,items):
    urls={}
    for i in range(0,len(items),50):
        part=items[i:i+50]
        q=urllib.parse.urlencode({'action':'query','format':'json','redirects':1,'prop':'pageimages','piprop':'thumbnail','pilicense':'any','pithumbsize':330,'pilimit':50,'titles':'|'.join(t.replace('_',' ') for _,t in part)})
        try: d=get_json('https://%s.wikipedia.org/w/api.php?'%lang+q)['query']
        except Exception as e: print(lang,'Block fehlt:',e); continue
        to={x['from']:x['to'] for x in d.get('normalized',[])+d.get('redirects',[])}
        pages={p['title']:p for p in d['pages'].values()}
        for n,t in part:
            t=t.replace('_',' ')
            for _ in range(3): t=to.get(t,t)
            src=pages.get(t,{}).get('thumbnail',{}).get('source')
            if src: urls[n]=src
    return urls
def wikidata(items):
    urls={}
    for i in range(0,len(items),60):
        part=items[i:i+60]; names={t.replace('_',' '):n for n,t in part}
        values=' '.join(json.dumps(t,ensure_ascii=False)+'@en' for t in names)
        sparql='SELECT ?pt ?img WHERE { VALUES ?pt {%s} ?a schema:isPartOf <https://en.wikipedia.org/>; schema:name ?pt; schema:about ?p. ?p wdt:P18 ?img. }'%values
        try:
            for r in get_json('https://query.wikidata.org/sparql?'+urllib.parse.urlencode({'query':sparql,'format':'json'}))['results']['bindings']:
                urls[names[r['pt']['value']]]=r['img']['value'].replace('http:','https:')+'?width=330'
        except Exception as e: print('Wikidata:',e)
        time.sleep(1)
    return urls
def sportsdb(items,minutes=20):
    urls={}; end=time.time()+minutes*60
    for n,_ in items:
        if time.time()>end: print('TheSportsDB: Zeitlimit, Rest beim naechsten Build'); break
        name=re.sub(r'\s*\(.*\)$','',n)
        try:
            d=get_json('https://www.thesportsdb.com/api/v1/json/123/searchplayers.php?p='+urllib.parse.quote(name))
            for p in d.get('player') or []:
                if p.get('strSport')=='Soccer' and plain(p.get('strPlayer',''))==plain(name):
                    u=p.get('strCutout') or p.get('strThumb')
                    if u: urls[n]=u
                    break
        except Exception as e: print('TheSportsDB:',n,e)
        time.sleep(2.2)  # Gratis-Grenze: 30 Anfragen pro Minute
    return urls
def main():
    players=json.load(open('players_resolved.json' if os.path.exists('players_resolved.json') else 'players.json',encoding='utf-8'))
    os.makedirs('app/src/main/assets/photos',exist_ok=True)
    files={n:'photos/'+hashlib.md5(n.encode()).hexdigest()[:12]+'.img' for n,_ in players}
    def have(n): p='app/src/main/assets/'+files[n]; return os.path.exists(p) and os.path.getsize(p)>1500
    def save(item):
        n,u=item
        try:
            data=raw(u)
            if len(data)>1500: open('app/src/main/assets/'+files[n],'wb').write(data)
        except Exception as e: print('Download:',n,e)
    print('Aus dem Zwischenspeicher:',sum(have(n) for n,_ in players))
    for label,source in [('Wikipedia',lambda m:wiki('en',m)),('Wikidata',wikidata),('Wikipedia es',lambda m:wiki('es',m)),('Wikipedia de',lambda m:wiki('de',m)),('Wikipedia fr',lambda m:wiki('fr',m)),('Wikipedia it',lambda m:wiki('it',m)),('TheSportsDB',sportsdb)]:
        missing=[(n,t) for n,t in players if not have(n)]
        if not missing: break
        urls=source(missing)
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex: list(ex.map(save,urls.items()))
        print(label+':',sum(have(n) for n,_ in missing),'neue Fotos')
    out={n:files[n] for n,_ in players if have(n)}
    open('app/src/main/assets/photos.js','w',encoding='utf-8').write('window.PHOTOS='+json.dumps(out,ensure_ascii=False)+';')
    print(len(out),'von',len(players),'Spielern mit Foto')
    for n,_ in players:
        if n not in out: print('ohne Foto:',n)
if __name__=='__main__': main()
