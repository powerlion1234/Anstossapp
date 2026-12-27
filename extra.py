# Zweite Quelle (API-Football) und eigene Korrekturen. Laeuft nach get_photos.py
import csv,glob,json,os,re,shutil,time,unicodedata,urllib.parse,urllib.request
A='app/src/main/assets/'
KEY=os.environ.get('API_FOOTBALL_KEY','').strip()
def load(f,pre,default):
    try: return json.loads(open(A+f,encoding='utf-8').read().strip().rstrip(';')[len(pre):])
    except Exception: return default
def plain(s):
    s=''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c)).lower().replace('ø','o').replace('ß','ss')
    return re.sub(r'[^a-z0-9 ]+',' ',s).strip()
def same(app,api):
    a,b=plain(re.sub(r'\s*\(.*\)$','',app)).split(),plain(api).split()
    if not a or not b: return False
    return a==b or (a[-1]==b[-1] and a[0][0]==b[0][0])
used=[0]
def api(path):
    used[0]+=1; time.sleep(6.5)  # Gratis-Grenze: 10 pro Minute, 100 pro Tag
    r=urllib.request.Request('https://v3.football.api-sports.io/'+path,headers={'x-apisports-key':KEY})
    d=json.loads(urllib.request.urlopen(r,timeout=30).read())
    if d.get('errors'): raise RuntimeError(d['errors'])
    return d['response']
def search_name(club,titles):
    s=titles.get(club,club)
    s=re.sub(r'\b(F\.?C\.?|A\.?F\.?C\.?|C\.?F\.?|S\.?C\.?|SSC|AS|AC|S\.L\.)(?=\s|$)','',s)
    return plain(s)
def main():
    players=[n for n,_ in json.load(open('players.json',encoding='utf-8'))]
    now=load('now.js','window.NOW=',{}); photos=load('photos.js','window.PHOTOS=',{}); squad=load('squad.js','window.SQUAD=',[])
    club={p['n']:p['club'] for p in squad}; club.update(now)
    os.makedirs(A+'photos',exist_ok=True); os.makedirs('cache',exist_ok=True)
    if KEY:
        titles=json.load(open('clubs.json',encoding='utf-8'))
        try: cache=json.load(open('cache/api.json',encoding='utf-8'))
        except Exception: cache={'id':{},'squad':{}}
        clubs=sorted({p['club'] for p in squad}|{c for c in club.values() if c in titles})
        try:
            # Kader aelter als 7 Tage werden neu geholt
            for c in sorted(clubs,key=lambda c:cache['squad'].get(c,{}).get('t',0)):
                if used[0]>=95: break
                if time.time()-cache['squad'].get(c,{}).get('t',0)<7*86400: continue
                if c not in cache['id']:
                    hits=api('teams?search='+urllib.parse.quote(search_name(c,titles)))
                    if not hits: print('API: Verein nicht gefunden',c); continue
                    want=search_name(c,titles)
                    best=next((h for h in hits if plain(h['team']['name'])==want),hits[0]); cache['id'][c]=best['team']['id']
                r=api('players/squads?team=%s'%cache['id'][c])
                if r: cache['squad'][c]={'t':time.time(),'p':[[x['name'],x['id'],x.get('photo')] for x in r[0]['players']]}
        except Exception as e: print('API-Football beendet:',e)
        json.dump(cache,open('cache/api.json','w',encoding='utf-8'),ensure_ascii=False)
        print('API-Football:',len(cache['squad']),'von',len(clubs),'Kadern,',used[0],'Anfragen heute')
        entries=[(c,*p) for c,v in cache['squad'].items() for p in v['p']]
        added=0
        for n in players:
            hit=[e for e in entries if e[0]==club.get(n) and same(n,e[1])] or [e for e in entries if plain(n)==plain(e[1])]
            if len(hit)!=1: continue
            c,_,pid,url=hit[0]
            if n not in now and n in club: now[n]=c
            elif n in club and club[n]!=c: print('Quellen uneinig:',n,'Wikipedia',club[n],'| API',c)
            if n not in photos and url:
                f='photos/api-%s.img'%pid
                try:
                    if not os.path.exists(A+f):
                        data=urllib.request.urlopen(url,timeout=30).read()
                        if len(data)<1500: continue
                        open(A+f,'wb').write(data)
                    photos[n]=f; added+=1
                except Exception as e: print('API-Foto:',n,e)
        print('Neue Fotos aus API-Football:',added)
    else: print('Kein API_FOOTBALL_KEY gesetzt, API-Football wird uebersprungen')
    # Eigene Angaben haben immer Vorrang
    by={plain(n):n for n in players}
    if os.path.exists('korrekturen.csv'):
        for row in csv.reader(open('korrekturen.csv',encoding='utf-8-sig')):
            if len(row)>=2 and not row[0].startswith('#'):
                n=by.get(plain(row[0]))
                if n: now[n]=row[1].strip()
                else: print('Korrektur: Spieler unbekannt:',row[0])
    for f in glob.glob('eigene_fotos/*.*'):
        stem,ext=os.path.splitext(os.path.basename(f)); n=by.get(plain(stem.replace('-',' ').replace('_',' ')))
        if ext.lower() in ('.jpg','.jpeg','.png','.webp'):
            if n: t='photos/own-'+os.path.basename(f); shutil.copy(f,A+t); photos[n]=t
            else: print('Eigenes Foto: Spieler unbekannt:',f)
    open(A+'now.js','w',encoding='utf-8').write('window.NOW='+json.dumps(now,ensure_ascii=False)+';')
    open(A+'photos.js','w',encoding='utf-8').write('window.PHOTOS='+json.dumps(photos,ensure_ascii=False)+';')
    print('Gesamt mit Foto:',len(photos),'von',len(players))
if __name__=='__main__': main()
