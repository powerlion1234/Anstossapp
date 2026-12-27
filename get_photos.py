import json,time,urllib.request,urllib.parse,urllib.error,os
UA={'User-Agent':'Anstoss-App/1.0 (Fussball-Quiz, privat)'}
def get(u):
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read()
        except urllib.error.HTTPError as e:
            if e.code==404 or k==5: raise
            time.sleep(int(e.headers.get('Retry-After') or 0) or 3*(k+1))
        except Exception:
            if k==5: raise
            time.sleep(3*(k+1))
players=json.load(open('players.json',encoding='utf-8')); out={}
os.makedirs('app/src/main/assets/photos',exist_ok=True)
for i in range(0,len(players),50):
    part=players[i:i+50]
    q=urllib.parse.urlencode({'action':'query','format':'json','redirects':1,'prop':'pageimages','piprop':'thumbnail','pilicense':'any','pithumbsize':330,'pilimit':50,'titles':'|'.join(t for _,t in part)})
    try: d=json.loads(get('https://en.wikipedia.org/w/api.php?'+q))['query']
    except Exception as e: print('Block fehlt:',e); continue
    to={x['from']:x['to'] for x in d.get('normalized',[])+d.get('redirects',[])}
    pages={p['title']:p for p in d['pages'].values()}
    for n,(name,title) in enumerate(part):
        for _ in range(3): title=to.get(title,title)
        src=pages.get(title,{}).get('thumbnail',{}).get('source')
        if not src: print('kein Foto:',name); continue
        try:
            f='photos/%d.jpg'%(i+n); open('app/src/main/assets/'+f,'wb').write(get(src)); out[name]=f; time.sleep(0.3)
        except Exception as e: print('Fehler:',name,e)
print(len(out),'Fotos')
if len(out)<50: raise SystemExit('Zu wenige Fotos geladen')
open('app/src/main/assets/photos.js','w',encoding='utf-8').write('window.PHOTOS='+json.dumps(out,ensure_ascii=False)+';')

# Vereinswappen von Wikipedia (nur fuer private Nutzung); eigene Dateien in crests/ haben Vorrang
import glob, re, unicodedata
def slug(c):
    c=c.replace('ü','ue').replace('ö','oe').replace('ä','ae').replace('ß','ss')
    c=''.join(x for x in unicodedata.normalize('NFD',c) if not unicodedata.combining(x)).lower()
    return re.sub(r'[^a-z0-9]+','-',c).strip('-')
os.makedirs('app/src/main/assets/crests',exist_ok=True)
clubs=list(json.load(open('clubs.json',encoding='utf-8')).items()); crests={}
for i in range(0,len(clubs),50):
    part=clubs[i:i+50]
    q=urllib.parse.urlencode({'action':'query','format':'json','redirects':1,'prop':'pageimages','piprop':'thumbnail','pilicense':'any','pithumbsize':120,'pilimit':50,'titles':'|'.join(t for _,t in part)})
    try: d=json.loads(get('https://en.wikipedia.org/w/api.php?'+q))['query']
    except Exception as e: print('Block fehlt:',e); continue
    to={x['from']:x['to'] for x in d.get('normalized',[])+d.get('redirects',[])}
    pages={p['title']:p for p in d['pages'].values()}
    for name,title in part:
        for _ in range(3): title=to.get(title,title)
        src=pages.get(title,{}).get('thumbnail',{}).get('source')
        if not src: print('kein Wappen:',name); continue
        try:
            f='crests/'+slug(name)+'.png'; open('app/src/main/assets/'+f,'wb').write(get(src)); crests[slug(name)]=f; time.sleep(0.3)
        except Exception as e: print('Fehler:',name,e)
for f in glob.glob('app/src/main/assets/crests/*.*'):
    n,e=os.path.splitext(os.path.basename(f))
    if e.lower() in ('.png','.jpg','.webp','.svg') and n not in crests: crests[n]='crests/'+os.path.basename(f)
print(len(crests),'Wappen')
open('app/src/main/assets/crests.js','w').write('window.CRESTS='+json.dumps(crests)+';')

# Legenden: Foto aus der Prime (Wikimedia Commons). Eigene Bilder in assets/legends/ haben Vorrang.
html=open('app/src/main/assets/index.html',encoding='utf-8').read()
photos=json.loads(open('app/src/main/assets/photos.js',encoding='utf-8').read()[len('window.PHOTOS='):-1])
prime=json.load(open('prime.json',encoding='utf-8'))
os.makedirs('app/src/main/assets/legends',exist_ok=True)
own={os.path.splitext(os.path.basename(f))[0]:'legends/'+os.path.basename(f) for f in glob.glob('app/src/main/assets/legends/*.*')}
for name,(a,b) in prime.items():
    if slug(name) in own: photos[name]=own[slug(name)]; continue
    last=slug(name.split()[-1]); found=None
    for year in sorted(range(a,b+1),key=lambda y:abs(y-(a+b)/2)):
        q=urllib.parse.urlencode({'action':'query','format':'json','generator':'search','gsrsearch':'intitle:"%s" intitle:%d filetype:bitmap'%(name,year),'gsrnamespace':6,'gsrlimit':5,'prop':'imageinfo','iiprop':'url|size','iiurlwidth':500})
        try:
            res=json.loads(get('https://commons.wikimedia.org/w/api.php?'+q)).get('query',{}).get('pages',{}).values()
            for r in sorted(res,key=lambda r:r.get('index',99)):
                i=r['imageinfo'][0]
                if last in slug(r['title']) and str(year) in r['title'] and i['height']>=i['width']*0.9: found=(i['thumburl'],r['title']); break
        except Exception as e: print('Fehler:',name,e)
        time.sleep(0.3)
        if found: break
    if not found: print('kein Prime-Foto, nehme Standard:',name); continue
    try:
        f='legends/auto-'+slug(name)+'.jpg'; open('app/src/main/assets/'+f,'wb').write(get(found[0])); photos[name]=f; print('Prime:',name,'->',found[1])
    except Exception as e: print('Fehler:',name,e)
open('app/src/main/assets/photos.js','w',encoding='utf-8').write('window.PHOTOS='+json.dumps(photos,ensure_ascii=False)+';')

# Karrierestationen und Leihen aus Wikidata ergaenzen
def key(c):
    c=slug(c)
    return '-'.join(w for w in c.split('-') if w not in ('fc','f','c','cf','sc','afc','ac','as','ss','ssc','rb','s','l','r'))
titles=dict(json.load(open('clubs.json',encoding='utf-8')))
known={}
for n in json.load(open('clubnames.json',encoding='utf-8')):
    known[key(n)]=n
    if n in titles: known[key(titles[n])]=n
careers={}
for i in range(0,len(players),40):
    values=' '.join(json.dumps(t.replace('_',' '),ensure_ascii=False)+'@en' for _,t in players[i:i+40])
    query='SELECT ?pt ?ct WHERE { VALUES ?pt {%s} ?a schema:isPartOf <https://en.wikipedia.org/>; schema:name ?pt; schema:about ?p. ?p wdt:P54 ?c. ?b schema:about ?c; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?ct. }'%values
    try:
        rows=json.loads(get('https://query.wikidata.org/sparql?'+urllib.parse.urlencode({'query':query,'format':'json'})))['results']['bindings']
    except Exception as e: print('Wikidata-Fehler:',e); continue
    names={t.replace('_',' '):n for n,t in players[i:i+40]}
    for r in rows:
        club=known.get(key(r['ct']['value'])); name=names.get(r['pt']['value'])
        if club and name: careers.setdefault(name,set()).add(club)
    time.sleep(1)
print('Karrieren ergaenzt fuer',len(careers),'Spieler')
open('app/src/main/assets/careers.js','w',encoding='utf-8').write('window.CAREERS='+json.dumps({n:sorted(c) for n,c in careers.items()},ensure_ascii=False)+';')

# Geburtsjahre fuer die neuen Spieler
birth={}
for i in range(0,len(players),60):
    values=' '.join(json.dumps(t.replace('_',' '),ensure_ascii=False)+'@en' for _,t in players[i:i+60])
    query='SELECT ?pt ?d WHERE { VALUES ?pt {%s} ?a schema:isPartOf <https://en.wikipedia.org/>; schema:name ?pt; schema:about ?p. ?p wdt:P569 ?d. }'%values
    try:
        names={t.replace('_',' '):n for n,t in players[i:i+60]}
        for r in json.loads(get('https://query.wikidata.org/sparql?'+urllib.parse.urlencode({'query':query,'format':'json'})))['results']['bindings']:
            if r['pt']['value'] in names: birth[names[r['pt']['value']]]=int(r['d']['value'][:4])
    except Exception as e: print('Wikidata-Fehler:',e)
    time.sleep(1)
print(len(birth),'Geburtsjahre')
open('app/src/main/assets/birth.js','w',encoding='utf-8').write('window.BIRTH='+json.dumps(birth,ensure_ascii=False)+';')

# Fehlende Vereinslogos aus der Infobox des Vereinsartikels
crests=json.loads(open('app/src/main/assets/crests.js',encoding='utf-8').read()[len('window.CRESTS='):-1])
def api(p): return json.loads(get('https://en.wikipedia.org/w/api.php?'+urllib.parse.urlencode(dict(p,format='json',formatversion=2,redirects=1,action='query'))))['query']
titles=dict(json.load(open('clubs.json',encoding='utf-8')))
for name in json.load(open('clubnames.json',encoding='utf-8'))+[x['club'] for x in json.loads(open('app/src/main/assets/squad.js',encoding='utf-8').read()[len('window.SQUAD='):-1])]:
    if slug(name) in crests: continue
    try:
        page=api({'prop':'revisions','rvprop':'content','rvslots':'main','rvsection':0,'titles':titles.get(name,name)})['pages'][0]
        m=re.search(r'\|\s*(?:image|logo)\s*=\s*(?:\[\[)?(?:File:|Image:)?\s*([^|\n\]}]+\.(?:svg|png|jpg))',page['revisions'][0]['slots']['main']['content'],re.I)
        if not m: continue
        src=api({'prop':'imageinfo','iiprop':'url','iiurlwidth':120,'titles':'File:'+m.group(1).strip()})['pages'][0]['imageinfo'][0]['thumburl']
        f='crests/'+slug(name)+'.png'; open('app/src/main/assets/'+f,'wb').write(get(src)); crests[slug(name)]=f; time.sleep(0.3)
    except Exception as e: print('kein Logo:',name,e)
print(len(crests),'Logos insgesamt')
open('app/src/main/assets/crests.js','w',encoding='utf-8').write('window.CRESTS='+json.dumps(crests)+';')
