# Holt alle Kader der Top-5-Ligen 2026/27 von Wikipedia (laeuft vor get_photos.py)
import os,json,re,time,urllib.request,urllib.parse
UA={'User-Agent':'AnstossApp/2.0 (https://github.com/%s; privates Quiz)'%os.environ.get('GITHUB_REPOSITORY','unbekannt/anstoss')}
_last=[0.0]
def get(u):
    """Liefert immer ein Ergebnis oder wirft einen Fehler, nie None. Bei Drosselung wird gewartet."""
    for k in range(6):
        time.sleep(max(0,_last[0]+1.0-time.time())); _last[0]=time.time()
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read())
        except Exception as e:
            code=getattr(e,'code',None)
            if k==5 or code in (400,401,403,404): raise
            h=getattr(e,'headers',None); w=h.get('Retry-After','') if h else ''
            time.sleep(min(int(w),90) if w.isdigit() else 5*(k+1))
LEAGUES={'Premier League':'2026–27 Premier League','La Liga':'2026–27 La Liga','Bundesliga':'2026–27 Bundesliga','Serie A':'2026–27 Serie A','Ligue 1':'2026–27 Ligue 1'}
NAT=dict(x.split(':') for x in 'GER:Deutschland,ENG:England,ESP:Spanien,FRA:Frankreich,ITA:Italien,BRA:Brasilien,ARG:Argentinien,POR:Portugal,NED:Niederlande,BEL:Belgien,CRO:Kroatien,SUI:Schweiz,AUT:Österreich,POL:Polen,DEN:Dänemark,SWE:Schweden,NOR:Norwegen,URU:Uruguay,COL:Kolumbien,MAR:Marokko,SEN:Senegal,NGA:Nigeria,GHA:Ghana,CIV:Elfenbeinküste,CMR:Kamerun,ALG:Algerien,EGY:Ägypten,TUN:Tunesien,MLI:Mali,GUI:Guinea,USA:USA,CAN:Kanada,MEX:Mexiko,ECU:Ecuador,PAR:Paraguay,CHI:Chile,PER:Peru,VEN:Venezuela,JPN:Japan,KOR:Südkorea,AUS:Australien,NZL:Neuseeland,SCO:Schottland,WAL:Wales,NIR:Nordirland,IRL:Irland,ISL:Island,FIN:Finnland,CZE:Tschechien,SVK:Slowakei,SVN:Slowenien,SRB:Serbien,BIH:Bosnien und Herzegowina,MNE:Montenegro,MKD:Nordmazedonien,ALB:Albanien,KVX:Kosovo,KOS:Kosovo,GRE:Griechenland,TUR:Türkei,UKR:Ukraine,RUS:Russland,GEO:Georgien,ARM:Armenien,HUN:Ungarn,ROU:Rumänien,BUL:Bulgarien,ISR:Israel,IRN:Iran,UZB:Usbekistan,COD:DR Kongo,CGO:Kongo,GAB:Gabun,BFA:Burkina Faso,ZIM:Simbabwe,RSA:Südafrika,ANG:Angola,MOZ:Mosambik,CPV:Kap Verde,GAM:Gambia,GNB:Guinea-Bissau,JAM:Jamaika,CUW:Curaçao,SUR:Suriname,HAI:Haiti,DOM:Dominikanische Republik,CRC:Costa Rica,PAN:Panama,HON:Honduras,LUX:Luxemburg,EST:Estland,LVA:Lettland,LTU:Litauen,BLR:Belarus,CYP:Zypern,KSA:Saudi-Arabien,CHN:China,IDN:Indonesien,PHI:Philippinen,ZAM:Sambia,TOG:Togo,BEN:Benin,EQG:Äquatorialguinea,MTN:Mauretanien,COM:Komoren,MAD:Madagaskar,LBY:Libyen,SLE:Sierra Leone,CTA:Zentralafrikanische Republik'.split(','))
# Laenderschreibweisen in Vorlagen (Name statt Kuerzel)
FULL={'Germany':'GER','England':'ENG','Spain':'ESP','France':'FRA','Italy':'ITA','Brazil':'BRA','Argentina':'ARG','Portugal':'POR','Netherlands':'NED','Belgium':'BEL','United States':'USA','Ivory Coast':'CIV','South Korea':'KOR','Japan':'JPN','Austria':'AUT','Switzerland':'SUI','Poland':'POL','Croatia':'CRO','Morocco':'MAR','Senegal':'SEN','Nigeria':'NGA'}
POS={'GK':'Tor','DF':'Abwehr','MF':'Mittelfeld','FW':'Sturm'}
def clubs_of(season):
    q='SELECT ?t WHERE { ?a schema:about ?s; schema:isPartOf <https://en.wikipedia.org/>; schema:name "%s"@en. ?s wdt:P1923 ?c. ?b schema:about ?c; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?t. }'%season
    return sorted({r['t']['value'] for r in get('https://query.wikidata.org/sparql?'+urllib.parse.urlencode({'query':q,'format':'json'}))['results']['bindings']})
def parse(text):
    # nur der aktuelle Kader: alles vor "Out on loan"
    start=re.search(r'\{\{\s*(?:fs|football squad)\s+(?:start|player)',text,re.I)
    if not start: return []
    part=text[start.start():]
    stop=re.search(r'\n=+[^=\n]*(out on loan|reserve|youth|academy|former|retired|women)[^=\n]*=+',part,re.I)
    if stop: part=part[:stop.start()]
    out=[]
    for m in re.finditer(r'\{\{\s*(?:fs player|football squad player)\s*\|((?:[^{}]|\{\{[^{}]*\}\})*)\}\}',part,re.I):
        body=m.group(1)
        nm=re.search(r'\bname\s*=\s*(?:\{\{sortname\|([^|}]+)\|([^|}]+)[^}]*\}\}|\[\[([^\]|]+)(?:\|([^\]]+))?\]\])',body)
        pos=re.search(r'\bpos\s*=\s*(GK|DF|MF|FW)',body); nat=re.search(r'\bnat\s*=\s*([^|\n}]+)',body)
        if not (nm and pos and nat): continue
        if nm.group(1): title=label=nm.group(1).strip()+' '+nm.group(2).strip()
        else: title=nm.group(3).strip(); label=(nm.group(4) or title).strip()
        code=nat.group(1).strip(); code=FULL.get(code,code)
        out.append({'n':re.sub(r'\s*\(.*\)$','',label),'w':title.replace(' ','_'),'pos':POS[pos.group(1)],'c':NAT.get(code.upper(),code)})
    return out
def main():
    app={v:k for k,v in json.load(open('clubs.json',encoding='utf-8')).items()}
    squad=[]
    for league,season in LEAGUES.items():
        try: clubs=clubs_of(season)
        except Exception as e: print('Fehler',league,e); continue
        print(league,len(clubs),'Vereine')
        for i in range(0,len(clubs),8):
            q=urllib.parse.urlencode({'action':'query','format':'json','formatversion':2,'redirects':1,'prop':'revisions','rvprop':'content','rvslots':'main','titles':'|'.join(clubs[i:i+8])})
            for page in get('https://en.wikipedia.org/w/api.php?'+q)['query']['pages']:
                if 'revisions' not in page: continue
                title=page['title']
                name=app.get(title) or re.sub(r'\s+(F\.C\.|FC|CF|SC)$','',re.sub(r'\s*\(.*\)$','',title))
                players=parse(page['revisions'][0]['slots']['main']['content'])
                if len(players)<15: print('  wenig Spieler:',title,len(players))
                for p in players: p.update(club=name,league=league); squad.append(p)
            time.sleep(1)
    seen=set(); squad=[p for p in squad if not (p['w'] in seen or seen.add(p['w']))]
    print(len(squad),'Spieler aus den Top-5-Ligen')
    if len(squad)<1500: print('WARNUNG: Kader unvollstaendig')
    open('app/src/main/assets/squad.js','w',encoding='utf-8').write('window.SQUAD='+json.dumps(squad,ensure_ascii=False)+';')
    base=json.load(open('players.json',encoding='utf-8')); have={t for _,t in base}; names={n for n,_ in base}
    for p in squad:
        if p['w'] in have: continue
        n=p['n'] if p['n'] not in names else '%s (%s)'%(p['n'],p['club'])
        names.add(n); base.append([n,p['w']])
    json.dump(base,open('players.json','w',encoding='utf-8'),ensure_ascii=False)
if __name__=='__main__': main()
