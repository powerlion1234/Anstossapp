# Aktueller Verein jedes Spielers aus der Infobox seines Wikipedia-Artikels
import json,re,time,urllib.parse
from squad import get
API='https://en.wikipedia.org/w/api.php?'
def query(**p): return get(API+urllib.parse.urlencode(dict(p,action='query',format='json',formatversion=2,redirects=1)))['query']
def resolve(d,t):
    to={x['from']:x['to'] for x in d.get('normalized',[])+d.get('redirects',[])}
    for _ in range(3): t=to.get(t,t)
    return t
def current_club(text):
    m=re.search(r'\|\s*currentclub[ \t]*=([^\n]*)',text)
    if not m: return None
    link=re.search(r'\[\[(?!File:|Image:)([^\]|#]+)',m.group(1))
    if link: return link.group(1).strip()
    return 'Vereinslos' if not re.sub(r'<!--.*?-->','',m.group(1)).strip(' |}') else None
def block(part):
    """holt alle Teilantworten (continue); None bei Fehler"""
    p=dict(prop='revisions',rvprop='content',rvslots='main',rvsection=0,titles='|'.join(t.replace('_',' ') for t in part),action='query',format='json',formatversion=2,redirects=1)
    maps={'normalized':[],'redirects':[]}; pages={}; more={}
    try:
        for _ in range(30):
            r=get(API+urllib.parse.urlencode(dict(p,**more))); q=r['query']
            for k in maps: maps[k]+=q.get(k,[])
            for x in q['pages']: pages.setdefault(x['title'],{}).update(x)
            more=r.get('continue')
            if not more: break
    except Exception as e: print('Block fehlt:',e); return None
    out={}
    for t in part:
        final=resolve(maps,t.replace('_',' ')); x=pages.get(final,{})
        out[t]=(final,x['revisions'][0]['slots']['main']['content'] if 'revisions' in x else '')
    return out
def infoboxes(titles):
    out={}
    for size,pause in ((20,0),(10,30)):  # zweiter Durchgang fuer alles Fehlende
        todo=[t for t in titles if not out.get(t,('',''))[1]]
        if not todo: break
        time.sleep(pause)
        for i in range(0,len(todo),size):
            out.update(block(todo[i:i+size]) or {}); time.sleep(1)
        print('Infoboxen gelesen:',sum(1 for v in out.values() if v[1]),'von',len(titles))
    return out
def main():
    players=json.load(open('players.json',encoding='utf-8'))
    boxes=infoboxes([t for _,t in players])
    # falsche oder mehrdeutige Titel: ueber die Suche finden
    bad=[(n,t) for n,t in players if 'Infobox football' not in boxes.get(t,('',''))[1]]
    print(len(bad),'Titel werden gesucht')
    found={}
    for n,t in bad[:200]:
        try:
            hits=query(list='search',srsearch=re.sub(r'\s*\(.*\)$','',n)+' footballer',srlimit=3)['search']
            for h in hits:
                if re.sub(r'\s*\(.*\)$','',h['title']).split()[-1].lower()==n.split()[-1].lower():
                    found[t]=h['title']; break
        except Exception as e: print('Suche:',n,e)
        time.sleep(0.3)
    for old,(final,text) in infoboxes(list(found.values())).items():
        for t,new in found.items():
            if new==old: boxes[t]=(final,text)
    clubs={}
    for n,t in players:
        c=current_club(boxes.get(t,('',''))[1])
        if c: clubs[n]=c
    listed={p['w'] for p in json.loads(open('app/src/main/assets/squad.js',encoding='utf-8').read().strip().rstrip(';')[len('window.SQUAD='):])}
    clubs={n:c for n,c in clubs.items() if not (c=='Vereinslos' and dict(players)[n] in listed)}
    # Pruefliste: Verein weder durch Kaderliste noch durch Infobox bestaetigt
    open_=[n for n,t in players if n not in clubs and t not in listed]
    open('daten_bericht.md','w',encoding='utf-8').write('# Verein unbestaetigt (%d von %d)\n\nBitte pruefen und in korrekturen.csv eintragen.\n\n'%(len(open_),len(players))+''.join('- %s\n'%n for n in open_))
    print('Unbestaetigte Vereine:',len(open_),'(siehe daten_bericht.md)')
    # Frauen entfernen (laut Wikipedia-Einleitung)
    women={n for n,t in players if re.search(r"women'?s (association )?(foot|soccer)|female (foot|soccer)",boxes.get(t,('',''))[1],re.I)}
    if women: print('Frauen entfernt:',', '.join(sorted(women)))
    gone={t for n,t in players if n in women}; players=[p for p in players if p[0] not in women]
    # Vereinsnamen vereinheitlichen (Weiterleitungen)
    names=sorted(set(clubs.values())); canon={}
    for i in range(0,len(names),50):
        d=query(titles='|'.join(names[i:i+50]))
        for c in names[i:i+50]: canon[c]=resolve(d,c)
    app={v:k for k,v in json.load(open('clubs.json',encoding='utf-8')).items()}
    def nice(c): return app.get(c) or re.sub(r'\s+(F\.C\.|FC|CF|SC)$','',re.sub(r'\s*\(.*\)$','',c))
    now={n:nice(canon.get(c,c)) for n,c in clubs.items()}
    print('Aktueller Verein bekannt fuer',len(now),'von',len(players))
    open('app/src/main/assets/now.js','w',encoding='utf-8').write('window.NOW='+json.dumps(now,ensure_ascii=False)+';')
    # richtige Artikeltitel fuer die Fotosuche und gegen doppelte Eintraege
    final={t:boxes[t][0].replace(' ','_') for _,t in players if boxes.get(t,('',''))[0]}
    json.dump([[n,final.get(t,t)] for n,t in players],open('players_resolved.json','w',encoding='utf-8'),ensure_ascii=False)
    sq='app/src/main/assets/squad.js'
    squad=json.loads(open(sq,encoding='utf-8').read().strip().rstrip(';')[len('window.SQUAD='):])
    back={v:k for k,v in final.items() if v!=k}
    squad=[p for p in squad if p['w'] not in gone]
    for p in squad: p['w']=back.get(p['w'],p['w'])
    open(sq,'w',encoding='utf-8').write('window.SQUAD='+json.dumps(squad,ensure_ascii=False)+';')
if __name__=='__main__': main()
