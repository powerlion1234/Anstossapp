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
