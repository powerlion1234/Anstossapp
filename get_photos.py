#!/usr/bin/env python3
"""Spielerfotos: Adressen gebuendelt suchen, parallel laden, pruefen, zwischenspeichern.
Kein Foto wird geraten: jede Quelle muss den Namen und 'Fussballer' bestaetigen."""
import concurrent.futures as cf,glob,hashlib,json,os,re,shutil,struct,sys,threading,time,unicodedata
import urllib.parse,urllib.request,urllib.error
A='app/src/main/assets/'
BUDGET=float(os.environ.get('PHOTO_MINUTES','90'))*60
MOCK=os.environ.get('PHOTO_MOCK','')  # nur fuer Tests: Basisadresse eines nachgestellten Servers
UA='AnstossApp/2.0 (https://github.com/%s; privates Fussball-Quiz)'%os.environ.get('GITHUB_REPOSITORY','unbekannt/anstoss')
START=time.time()
def left(): return BUDGET-(time.time()-START)

# ---- Netz: Takt je Server, kurze Wartezeiten, Sperre bei Dauerfehlern ----
GAP={'drop-api.ea.com':.5,'upload.wikimedia.org':.25,'www.thesportsdb.com':2.1,'query.wikidata.org':1.0}
nxt={};fails={};off=set();lock=threading.Lock();stats={'anfragen':0,'wiederholt':0}
slowed={}
class Skip(Exception): pass
def fetch(url,tries=6,timeout=12):
    host=urllib.parse.urlsplit(url).netloc
    real=MOCK+'/'+url.split('://',1)[1] if MOCK else url
    for k in range(tries):
        if host in off or left()<=0: raise Skip(host)
        with lock:
            t=max(time.time(),nxt.get(host,0)); nxt[host]=t+GAP.get(host,.2); stats['anfragen']+=1
        time.sleep(max(0,t-time.time()))
        try:
            with urllib.request.urlopen(urllib.request.Request(real,headers={'User-Agent':UA}),timeout=timeout) as r:
                data=r.read(); fails[host]=0; return data
        except urllib.error.HTTPError as e:
            if e.code not in (429,500,502,503,504): raise
            wait=e.headers.get('Retry-After','')
            wait=int(wait) if wait.isdigit() else 3*(k+1)
            with lock:
                # Drosselung: fuer alle Threads pausieren und den Takt verlangsamen
                if e.code==429 and time.time()>slowed.get(host,0):
                    GAP[host]=min(GAP.get(host,.2)*1.5,2.0); slowed[host]=time.time()+10
                    print('Gedrosselt: %s, neuer Abstand %.2f s'%(host,GAP[host]),flush=True)
                wait=min(wait,90); nxt[host]=max(nxt.get(host,0),time.time()+wait)
            if e.code==429:
                stats['wiederholt']+=1
                if k<tries-1: continue
                raise IOError('gedrosselt (429), naechster Build versucht es erneut')
        except Exception:
            wait=2**k
        stats['wiederholt']+=1
        if k>=2: break
        if k<tries-1: time.sleep(min(wait,max(0,left())))
    fails[host]=fails.get(host,0)+1
    if fails[host]>=25: off.add(host); print('Quelle abgeschaltet (nur Fehler):',host)
    raise IOError('nach 3 Versuchen: %s'%url[:90])
def jget(base,**q): return json.loads(fetch(base+'?'+urllib.parse.urlencode(q),timeout=20))

# ---- Pruefen ----
def size_of(d):
    """(Endung,Breite,Hoehe) oder None bei leeren, abgeschnittenen oder fremden Dateien"""
    if len(d)<1500: return None
    try:
        if d[:8]==b'\x89PNG\r\n\x1a\n' and b'IEND' in d[-16:]:
            w,h=struct.unpack('>II',d[16:24]); return ('png',w,h)
        if d[:4]==b'RIFF' and d[8:12]==b'WEBP' and struct.unpack('<I',d[4:8])[0]+8<=len(d): return ('webp',999,999)
        if d[:2]==b'\xff\xd8' and b'\xff\xd9' in d[-64:]:
            i=2
            while i<len(d)-9:
                if d[i]!=0xff: i+=1; continue
                m=d[i+1]
                if m in (0xc0,0xc1,0xc2,0xc3): h,w=struct.unpack('>HH',d[i+5:i+9]); return ('jpg',w,h)
                if m==0xff or m==1 or 0xd0<=m<=0xd9: i+=1 if m==0xff else 2; continue
                i+=2+struct.unpack('>H',d[i+2:i+4])[0]
    except Exception: return None
def valid(path):
    try: s=size_of(open(path,'rb').read())
    except OSError: return False
    return bool(s) and s[1]>=60 and s[2]>=60

# ---- Namen ----
def plain(s):
    s=s.translate(str.maketrans({'ø':'o','Ø':'o','ł':'l','Ł':'l','đ':'d','Đ':'d','ı':'i','ß':'ss','æ':'ae','Æ':'ae','œ':'oe'}))
    s=''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c)).lower()
    return ' '.join(re.sub(r'[^a-z0-9]+',' ',s).split())
def clean(n): return re.sub(r'\s*\(.*\)$','',n)
def same(a,b):
    """gleiche Person laut Name: identisch, andere Reihenfolge oder Bindestriche"""
    a,b=plain(clean(a)),plain(clean(b))
    return bool(a) and (a==b or sorted(a.split())==sorted(b.split()) or a.replace(' ','')==b.replace(' ',''))
FOOT=re.compile(r'^(?!.*(women|female|frauen|femenin|féminin|femminile|vrouw)).*(?:'+r'football|soccer|fu(ß|ss)ball|futbol|fútbol|futebol|calciator|footballeur|calcio|voetbal|futbolcu|piłkar|fodbold|fotbal|fotboll|nogomet|サッカー)',re.I|re.S)

# ---- Quellen: liefern {Name: Bildadresse} ----
def chunks(l,n): return [l[i:i+n] for i in range(0,len(l),n)]
def pages(lang,titles):
    """Wikipedia: {angefragter Titel: (Bild, Beschreibung)}"""
    d=jget('https://%s.wikipedia.org/w/api.php'%lang,action='query',format='json',redirects=1,prop='pageimages|description',piprop='thumbnail',pilicense='any',pithumbsize=330,pilimit=50,titles='|'.join(titles))['query']
    to={x['from']:x['to'] for x in d.get('normalized',[])+d.get('redirects',[])}
    by={p['title']:p for p in d['pages'].values()}; out={}
    for t in titles:
        f=t
        for _ in range(3): f=to.get(f,f)
        p=by.get(f,{}); out[t]=(p.get('thumbnail',{}).get('source'),p.get('description',''))
    return out
def wiki(lang):
    def run(missing):
        def one(part):
            res=pages(lang,[t.replace('_',' ') for _,t in part])
            return {n:res[t.replace('_',' ')][0] for n,t in part if res[t.replace('_',' ')][0] and FOOT.search(res[t.replace('_',' ')][1])}
        return pooled(one,chunks(missing,50))
    return run
def wikidata(missing):
    def one(part):
        names={t.replace('_',' '):n for n,t in part}
        q='SELECT ?pt ?img WHERE { VALUES ?pt {%s} ?a schema:isPartOf <https://en.wikipedia.org/>; schema:name ?pt; schema:about ?p. ?p wdt:P18 ?img; wdt:P106 wd:Q937857. }'%' '.join(json.dumps(t,ensure_ascii=False)+'@en' for t in names)
        rows=jget('https://query.wikidata.org/sparql',query=q,format='json')['results']['bindings']
        return {names[r['pt']['value']]:r['img']['value'].replace('http:','https:')+'?width=330' for r in rows}
    return pooled(one,chunks(missing,60))
def labels(missing):
    """Wikidata nach Name/Alias in mehreren Sprachen; nur wenn genau EIN Fussballer so heisst"""
    def one(part):
        names={clean(n):n for n,_ in part}
        v=' '.join(json.dumps(x,ensure_ascii=False)+'@'+l for x in names for l in ('en','es','de','fr','it','nl','pt','mul'))
        q='SELECT ?l ?p ?img WHERE { VALUES ?l {%s} ?p rdfs:label|skos:altLabel ?l; wdt:P106 wd:Q937857; wdt:P569 ?d. FILTER(YEAR(?d)>1980) OPTIONAL{?p wdt:P18 ?img} }'%v
        found={}
        for r in jget('https://query.wikidata.org/sparql',query=q,format='json')['results']['bindings']:
            found.setdefault(r['l']['value'],{})[r['p']['value']]=r.get('img',{}).get('value')
        out={}
        for x,people in found.items():
            img=next(iter(people.values()))
            if len(people)==1 and img: out[names[x]]=img.replace('http:','https:')+'?width=330'
        return out
    return pooled(one,chunks(missing,25),2)
def byname(lang):
    """weitere Wikipedia-Sprachen: Artikel unter dem reinen Namen, Beschreibung muss Fussball nennen"""
    return lambda m: wiki(lang)([(n,clean(n)) for n,_ in m])
def wikisearch(missing):
    """andere Schreibweise: Suche, aber nur Treffer mit gleichem Namen und Fussball-Beschreibung"""
    def one(item):
        n=item[0]
        d=jget('https://en.wikipedia.org/w/api.php',action='query',format='json',generator='search',gsrsearch=clean(n)+' footballer',gsrlimit=6,prop='pageimages|description',piprop='thumbnail',pilicense='any',pithumbsize=330)
        hits=[p for p in d.get('query',{}).get('pages',{}).values() if same(n,p['title']) and FOOT.search(p.get('description','')) and p.get('thumbnail')]
        return {n:hits[0]['thumbnail']['source']} if len(hits)==1 else {}  # mehrdeutig: lieber keins
    return pooled(one,missing)
def apifootball(missing):
    try: cache=json.load(open('cache/api.json',encoding='utf-8'))
    except Exception: return {}
    club={p['n']:p['club'] for p in read_js('squad.js','window.SQUAD=') or []}
    club.update(read_js('now.js','window.NOW='))
    out={}
    for n,_ in missing:
        base=clean(n); own=club.get(n) or (re.findall(r'\((.*)\)$',n) or [None])[0]
        team=[p for p in cache.get('squad',{}).get(own,{}).get('p',[])]
        a=plain(base).split()
        hit=[p for p in team if same(base,p[0])] or [p for p in team if len(a)>1 and len(plain(p[0]).split())>1 and plain(p[0]).split()[-1]==a[-1] and plain(p[0])[0]==a[0][0]]
        if len(hit)==1 and hit[0][2]: out[n]=hit[0][2]
    return out
def sportsdb(missing):
    end=time.time()+min(1500,left()); out={}
    try: tried=json.load(open('cache/sportsdb.json',encoding='utf-8'))
    except Exception: tried={}
    for n,_ in sorted(missing,key=lambda x:tried.get(x[0],0)):
        if time.time()>end or 'www.thesportsdb.com' in off: break
        try:
            d=jget('https://www.thesportsdb.com/api/v1/json/123/searchplayers.php',p=clean(n))
            tried[n]=int(time.time())
            hit=[p for p in d.get('player') or [] if p.get('strSport')=='Soccer' and p.get('strGender')!='Female' and same(n,p.get('strPlayer',''))]
            if len(hit)==1 and (hit[0].get('strCutout') or hit[0].get('strThumb')): out[n]=hit[0].get('strCutout') or hit[0]['strThumb']
        except Exception as e: errors[n]='TheSportsDB Suche: '+str(e)
    write('cache/sportsdb.json',json.dumps(tried,ensure_ascii=False))
    return out
def commons_prime(missing,prime):
    def one(item):
        n=item[0]; a,b=prime[n]
        d=jget('https://commons.wikimedia.org/w/api.php',action='query',format='json',generator='search',gsrsearch='intitle:"%s" filetype:bitmap'%n,gsrnamespace=6,gsrlimit=50,prop='imageinfo',iiprop='url|size',iiurlwidth=330)
        best=None
        for p in d.get('query',{}).get('pages',{}).values():
            y=[int(v) for v in re.findall(r'\b(?:19|20)\d\d\b',p['title']) if a<=int(v)<=b]
            i=p['imageinfo'][0]
            # ganzer Name im Dateinamen, Jahr in der Prime, Hochformat (keine Gruppenbilder)
            if y and plain(n) in plain(p['title']) and i['height']>=i['width']*1.1:
                score=abs(y[0]-(a+b)/2)
                if best is None or score<best[0]: best=(score,i['thumburl'])
        return {n:best[1]} if best else {}
    return pooled(one,[m for m in missing if m[0] in prime])
def fpl(season):
    """offizielle Spielerbilder der Premier League (Fantasy-Daten)"""
    def run(missing):
        el=json.loads(fetch('https://fantasy.premierleague.com/api/bootstrap-static/',timeout=30))['elements']
        out={}
        for n,_ in missing:
            hit=[e for e in el if same(n,e['first_name']+' '+e['second_name']) or (' ' in clean(n) and same(n,e['web_name']))]
            if len(hit)==1: out[n]='https://resources.premierleague.com/premierleague%s/photos/players/110x140/%s.png'%(season,hit[0]['code'])
        return out
    return run
def commons(missing):
    """freie Bilder: ganzer Name im Dateinamen und Fussball in den Kategorien"""
    def one(item):
        n=item[0]; name=plain(clean(n))
        if ' ' not in name: return {}
        d=jget('https://commons.wikimedia.org/w/api.php',action='query',format='json',generator='search',gsrsearch='intitle:"%s" filetype:bitmap'%clean(n),gsrnamespace=6,gsrlimit=10,prop='imageinfo',iiprop='url|size|extmetadata',iiurlwidth=330)
        hits=[]
        for p in d.get('query',{}).get('pages',{}).values():
            i=p['imageinfo'][0]; cat=i.get('extmetadata',{}).get('Categories',{}).get('value','')
            if name in plain(p['title']) and FOOT.search(cat) and i['height']>=i['width']:
                hits.append((max(re.findall(r'20\d\d',p['title']) or ['0']),i['thumburl']))
        return {n:max(hits)[1]} if hits else {}
    return pooled(one,missing)
def easports(missing):
    """EA-Sports-FC-Datenbank: Portraets (Kopf und Schultern), ohne Schluessel"""
    items=[];offset=0;total=1
    while offset<total and offset<25000 and left()>0:
        try: d=json.loads(fetch('https://drop-api.ea.com/rating/ea-sports-fc?locale=en&limit=100&offset=%d'%offset,timeout=30))
        except Exception as e: print('EA ab',offset,'abgebrochen:',e); break
        part=d.get('items') or []
        if not part: break
        items+=part; total=d.get('totalItems',25000); offset+=100
    index={}
    for p in items:
        if 'women' in str((p.get('gender') or {}).get('label','')).lower() or not p.get('avatarUrl'): continue
        full=((p.get('firstName') or '')+' '+(p.get('lastName') or '')).strip()
        for name in {p.get('commonName') or '',full}:
            words=plain(name).split()
            if words: index.setdefault(words[-1],[]).append((name,p))
    club={x['n']:x['club'] for x in read_js('squad.js','window.SQUAD=') or []}
    club.update(read_js('now.js','window.NOW='))
    def key(c): return {w for w in plain(c or '').split() if len(w)>3 and w not in ('club','united','city','real','sporting')}
    out={}
    for n,_ in missing:
        base=clean(n); words=plain(base).split()
        if not words: continue
        own=club.get(n) or (re.findall(r'\((.*)\)$',n) or [''])[0]
        cand=index.get(words[-1],[])
        hit={p['avatarUrl']:p for name,p in cand if same(base,name)}
        inclub=lambda p:bool(key((p.get('team') or {}).get('label'))&key(own))
        if len(hit)>1: hit={u:p for u,p in hit.items() if inclub(p)}
        if not hit and len(words)>1:  # abweichender Vorname: nur im selben Verein
            hit={p['avatarUrl']:p for name,p in cand if plain(name)[:1]==words[0][0] and inclub(p)}
        if not hit:
            w=set(words)
            for name,p in (x for l in index.values() for x in l):
                e=set(plain(name).split())
                if inclub(p) and e and (w<=e or (len(e)>1 and e<=w)): hit[p['avatarUrl']]=p
        if len(hit)==1: out[n]=next(iter(hit))
    print('EA-Datenbank: %d Spieler gelesen, %d zugeordnet'%(len(items),len(out)),flush=True)
    return out
errors={}
def pooled(fn,items,workers=4):
    out={}
    with cf.ThreadPoolExecutor(workers) as ex:
        fut={ex.submit(fn,i):i for i in items}
        for f in cf.as_completed(fut):
            try: out.update(f.result())
            except Skip: pass
            except Exception as e:
                i=fut[f]; 
                for n,_ in (i if isinstance(i,list) else [i]): errors[n]=str(e)
    return out

# ---- Speicher ----
def read_js(f,pre):
    try: return json.loads(open(A+f,encoding='utf-8').read().strip().rstrip(';')[len(pre):])
    except Exception: return {}
def write(path,text):
    with open(path+'.tmp','w',encoding='utf-8') as f: f.write(text)
    os.replace(path+'.tmp',path)
def download(name,url):
    data=fetch(url); s=size_of(data)
    if not s or s[1]<60 or s[2]<60: raise IOError('ungueltiges oder leeres Bild')
    f='photos/%s.%s'%(hashlib.sha1(name.encode()).hexdigest()[:16],s[0])
    with open(A+f+'.part','wb') as out: out.write(data)
    os.replace(A+f+'.part',A+f); return f

def main():
    os.makedirs(A+'photos',exist_ok=True); os.makedirs('cache',exist_ok=True)
    src='players_resolved.json' if os.path.exists('players_resolved.json') else 'players.json'
    players=list({n:(n,t) for n,t in json.load(open(src,encoding='utf-8'))}.values())
    try: prime=json.load(open('prime.json',encoding='utf-8'))
    except Exception: prime={}
    try: man=json.load(open('cache/photos.json',encoding='utf-8'))
    except Exception: man={}
    # nur gueltige und zum selben Artikel gehoerende Fotos behalten
    man={n:v for n,v in man.items() if valid(A+v['file']) and v.get('title')==dict(players).get(n)}
    # "Name (Verein)" ist doppelt, wenn "Name" schon bei diesem Verein steht
    now=read_js('now.js','window.NOW='); names={n for n,_ in players}
    def double(n):
        m=re.match(r'(.*) \((.*)\)$',n)
        return bool(m) and m.group(1) in names and now.get(m.group(1))==m.group(2)
    dup=[n for n,_ in players if double(n)]; players=[p for p in players if p[0] not in dup]
    if dup: print('Doppelte Eintraege uebersprungen:',len(dup))
    cached=len(man); new={}; pending={}
    print('%d Spieler, %d Fotos schon vorhanden'%(len(players),cached))
    def save(): write('cache/photos.json',json.dumps(man,ensure_ascii=False))
    # eigene Fotos haben Vorrang
    bynorm={plain(n):n for n,_ in players}
    for f in glob.glob('eigene_fotos/*.*'):
        n=bynorm.get(plain(os.path.splitext(os.path.basename(f))[0]))
        if n and valid(f):
            t='photos/own-'+hashlib.sha1(n.encode()).hexdigest()[:16]+os.path.splitext(f)[1].lower()
            shutil.copy(f,A+t); man[n]={'file':t,'quelle':'eigenes','title':dict(players)[n]}
        elif not f.endswith('.txt'): print('Eigenes Foto ignoriert (Name unbekannt oder defekt):',f)
    sources=[('Commons Prime',lambda m:commons_prime(m,prime)),('EA Sports FC',lambda m:easports([x for x in m if x[0] not in prime])),('Wikipedia en',wiki('en')),('Wikidata',wikidata),('API-Football',apifootball),
      ('Wikipedia es',wiki('es')),('Wikipedia de',wiki('de')),('Wikipedia fr',wiki('fr')),('Wikipedia it',wiki('it')),('Premier League',fpl('26')),('Premier League 25',fpl('25')),('Wikipedia Suche',wikisearch),('Wikidata Name',labels),('Wikipedia pt',byname('pt')),('Wikipedia nl',byname('nl')),('Wikipedia ca',byname('ca')),('Wikipedia tr',byname('tr')),('Wikipedia pl',byname('pl')),('Wikipedia da',byname('da')),('Wikipedia sv',byname('sv')),('Wikipedia hr',byname('hr')),('Wikipedia eu',byname('eu')),('Wikipedia ja',byname('ja')),('Commons',commons),('TheSportsDB',sportsdb)]
    for label,source in sources:
        missing=[p for p in players if p[0] not in man]
        if not missing or left()<=0: break
        t=time.time()
        try: urls=source(missing)
        except Exception as e: print(label,'ausgefallen:',e); continue
        # dasselbe Bild fuer mehrere Spieler ist ein Platzhalter oder falsch
        count={}
        for u in urls.values(): count[u]=count.get(u,0)+1
        urls={n:u for n,u in urls.items() if count[u]==1}
        got=0
        with cf.ThreadPoolExecutor(3) as ex:
            fut={ex.submit(download,n,u):(n,u) for n,u in urls.items()}
            for f in cf.as_completed(fut):
                n,u=fut[f]
                try:
                    man[n]={'file':f.result(),'quelle':label,'url':u,'title':dict(players)[n]}; new[n]=label; got+=1; errors.pop(n,None)
                    if got%100==0: save()
                except Skip: errors[n]='uebersprungen (Zeitbudget oder Sperre)'
                except Exception as e:
                    errors[n]='%s (%s): %s'%(label,urllib.parse.urlsplit(u).netloc,e)
                    if '429' in str(e): pending[n]=(u,label)
        save(); print('%-16s %4d neu  (%.0f s)'%(label,got,time.time()-t),flush=True)
    retry={n:u for n,u in pending.items() if n not in man}
    if retry and left()>0:
        print('Zweiter Durchgang:',len(retry),'Downloads',flush=True); time.sleep(min(30,left()))
        for n,(u,label) in retry.items():
            try: man[n]={'file':download(n,u),'quelle':label,'url':u,'title':dict(players)[n]}; new[n]=label; errors.pop(n,None)
            except Skip: break
            except Exception as e: errors[n]=str(e)
        save()
    # identische Dateien bei 3+ Spielern sind Platzhalter
    seen={}
    for n,v in man.items(): seen.setdefault(hashlib.sha1(open(A+v['file'],'rb').read()).hexdigest(),[]).append(n)
    for names in seen.values():
        if len(names)>=3:
            for n in names: man.pop(n); new.pop(n,None); errors[n]='Platzhalterbild verworfen'
    save()
    have={p[0] for p in players}
    write(A+'photos.js','window.PHOTOS='+json.dumps({n:v['file'] for n,v in man.items() if n in have},ensure_ascii=False)+';')
    missing=[n for n,_ in players if n not in man]
    rep=['# Fotobericht','',
      '| | |','|---|---|','| Spieler | %d |'%len(players),'| mit Foto | %d (%.1f %%) |'%(len(players)-len(missing),100*(len(players)-len(missing))/max(1,len(players))),
      '| bereits vorhanden | %d |'%cached,'| neu geladen | %d |'%len(new),'| ohne Foto | %d |'%len(missing),
      '| Laufzeit | %.0f s |'%(time.time()-START),'| Anfragen / Wiederholungen | %d / %d |'%(stats['anfragen'],stats['wiederholt']),
      '| abgeschaltete Quellen | %s |'%(', '.join(sorted(off)) or 'keine'),'','## Neu geladen','']
    rep+=['- %s (%s)'%(n,q) for n,q in sorted(new.items())]+['','## Ohne Foto','']
    rep+=['- %s%s'%(n,': '+errors[n] if n in errors else ': in keiner Quelle eindeutig gefunden') for n in missing]
    write('foto_bericht.md','\n'.join(rep))
    if os.environ.get('GITHUB_STEP_SUMMARY'): open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8').write('\n'.join(rep[:14]))
    print('\n'.join(rep[4:12]))
if __name__=='__main__':
    main(); sys.exit(0)
