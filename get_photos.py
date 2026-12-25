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
