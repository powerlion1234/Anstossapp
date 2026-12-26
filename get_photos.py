import json,time,urllib.request,urllib.parse,os
UA={'User-Agent':'Anstoss-App/1.0 (Fussball-Quiz, privat)'}
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
players=json.load(open('players.json',encoding='utf-8')); out={}
os.makedirs('app/src/main/assets/photos',exist_ok=True)
for i in range(0,len(players),50):
    part=players[i:i+50]
    q=urllib.parse.urlencode({'action':'query','format':'json','redirects':1,'prop':'pageimages','piprop':'thumbnail','pithumbsize':500,'pilimit':50,'titles':'|'.join(t for _,t in part)})
    d=json.loads(get('https://en.wikipedia.org/w/api.php?'+q))['query']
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
    d=json.loads(get('https://en.wikipedia.org/w/api.php?'+q))['query']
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
