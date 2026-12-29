"""What the landmark commission's reports say about the colour of fronts, written to reports.json for again.py and drawn.py.

usage: python3 tools/walls/reports.py      needs numpy, pandas, curl and pdftotext (poppler-utils); $PHOTO_WORK as for the other tools

Every historic district of New York has a report that describes it house by house (NYC Landmarks Preservation Commission, public; https://s-media.nyc.gov/agencies/lpc/lp/NNNN.pdf). Their list and the database of the same houses (gpmc-yuvp) come from NYC Open Data.
Newer reports name block and lot over each house, older ones street and number. A sentence counts for the front unless it speaks of trim, a side wall, a stoop and so on. The words are searched, nobody read them all: some houses will have got a neighbour's colour.
reports.json, by building number (BIN): front, the brick of the front where the database says no more than "brick"; side, that of the side walls; paint, the colour the front is painted in, or nothing where the report doesn't name it. No names of people.
"""
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

RAW = os.environ.get('PHOTO_WORK', '/tmp/w'); T = RAW + '/raw/lp/'; NYC = 'https://data.cityofnewyork.us/resource/'

BORO={'manhattan':'1','bronx':'2','brooklyn':'3','queens':'4','staten':'5','MN':'1','BX':'2','BK':'3','QN':'4','SI':'5'}
BL=re.compile(r'(?i)(?:tax\s*map\s*)?(?:tax\s*)?b[l1i]ock[jl]?s?\s*(?:(?:&|and|/|[jl]?[il1/]\.?\s*)?\s*[l1i][\.,]?[od]ts?\b|[jl/I\.]*[lDo]ts?)?\s*(?:\(s\))?\s*[:#]?\s*(\d{1,5})\s*(?:,|/|;|\.|\s)\s*(?:\(?[l1]ots?\)?\s*(?:\(s\))?\s*[:#]?)?\s*((?:\d{1,4})(?:\s*(?:,|-|and|&)\s*(?:lot\s*)?\d{1,4})*)')
COL=dict(red='red',reddish='red',orange='orange',brown='brown',brownish='brown',tan='tan',buff='buff',beige='beige',yellow='yellow',cream='cream',ivory='cream',white='white',gray='grey',grey='grey',grayish='grey',black='black',pink='pink',salmon='salmon',ochre='yellow',ocher='yellow',amber='amber',gold='yellow',golden='yellow',purple='dark',maroon='dark',burgundy='dark')
W='|'.join(COL); STUFF='brick\\w*|limestone|stone|terra[ -]?cotta|stucco|sandstone|marble|granite|cast[ -]stone|masonry'
PH=re.compile(r'(?i)\b(light|dark|pale|deep|bright)?[- ]?(%s)(?:ish)?(?:[- ]*(?:and|or|/|to|-)[- ]*(%s)(?:ish)?)?[- ,]*(?:colou?red|toned|hued)?[- ,]*((?:(?:roman|norman|iron-?\s?spot\w*|manganese\w*|glazed|face|faced|pressed|speckled|mottled|philadelphia|textured|tapestry|wire-?cut|rough|smooth|common|hard|flemish\S*|english\S*|machine|machine-pressed|variegated|and|solid|thin|long|laid|patterned|stretcher|enameled)[- ,]*){0,4})(%s)'%(W,W,STUFF))
SIDE=re.compile(r'(?i)\b(secondary|side|rear|party|lot[- ]line|east(?:ern)?|west(?:ern)?|north(?:ern)?|south(?:ern)?|visible|partially visible|courtyard|light court|penthouse|chimney|bulkhead|addition|alley)\b[^.;]{0,30}\b(facade|elevation|wall|bulkhead|addition)s?|\b(rear|roof|chimney|bulkhead|areaway|cheek wall|garden wall|stoop|step|sidewalk|curb|lintel|sill|trim|awning|door|sash|window frame|frame|cornice|foundation|basement|driveway|walkway|path|pav\w+|patio|garage|tile)s?\b')


def clean(t): t=re.sub(r'-\n\s*','',t); return re.sub(r'[ \t]+',' ',t.replace('\n',' '))


def looks(e):
    """What a text says: {(colour, stuff): weight} for the front and for side walls, and the paint, 1 where its colour isn't named."""
    front,side={}, {}; pa=0
    for s in re.split(r'(?<=[.;•])\s|\n\s*\n|(?=\b(?:Facade Notes|Significant Architectural Features|Alterations|Material\(s\)|Building Notes|Site Features|Notable History|Door\(s\)|Windows|Roof|Cornice|Sidewalk|Curb|Areaway|Primary Facade|Special Windows|Decorative Metal Work|Storefront|East Facade|West Facade|North Facade|South Facade|Rear Facade|Facade\(s\)|Stoop|Porch|Paving|HISTORY|REFERENCES|ALTERATION)\b)',e):
        s=clean(s)
        if re.match(r'\s*(Site Features|Notable History|Door|Windows|Roof|Sidewalk|Curb|Areaway|Stoop|Paving|REFERENCES|Special|Decorative|Porch|Storefront|Cornice)',s): continue
        sec=re.match(r'\s*(East|West|North|South|Rear) Facade',s); mat=re.match(r'\s*(Material\(s\)|Facade\(s\)|Significant)',s)
        for m in PH.finditer(s):
            before=s[max(0,m.start()-70):m.start()]; after=s[m.end():m.end()+45]; c=COL.get(m[2].lower().removesuffix('ish'),COL.get(m[2].lower())); st=m[5].lower(); more=(m[4] or '').lower(); brick=st.startswith('brick') or st=='masonry'
            if re.fullmatch(r'(?i)(brown|red|green)stone',m[0].strip()) or re.search(r'(?i)red hook|white (house|star)|yellow pages',m[0]): continue
            off=SIDE.search(before) or re.match(r'(?i)\s*[^.;,]{0,25}\b(trim|lintel|sill|band|quoin|keystone|chimney|cornice|door|window|areaway|foundation|cheek|base\b|basement|panel|spandrel|diaper|arch|course|step|stoop|surround|enframement|detail|ornament|column|pier|wall at|rear|side|garage|addition|retaining|patch|infill|paver|paving|sidewalk|walk|path)',after) or re.search(r'(?i)(trim\w*|contrast\w*|accent\w*|band\w*|patch\w*|infill\w*|replac\w*|laid with|quoins? of|lintels? of|base of|patterns? (of|in)|with|outlined in|set in)\s*(?:a |an |some )?$',before) and not re.search(r'(?i)(faced|clad|sheathed|fronted|facade)\s*(in|with)\s*$',before)
            w=(3. if re.search(r'(?i)(faced|clad|sheathed|constructed|built|fronted|executed|facade|building|house|laid|stor(?:y|ies)|structure|upper)[^.;]{0,25}$',before) else 1.5)*(1.5 if mat else 1)*(1 if brick else .55)
            if (m[1] or '').lower() in ('dark','deep') and c in ('red','brown'): c='dark'
            k=(('iron ' if 'spot' in more else '')+('glazed ' if 'glaz' in more or 'enamel' in more else '')+c, 'brick' if brick else 'terra' if 'terra' in st else 'stucco' if 'stucco' in st else 'stone')
            word=str(off[0]) if hasattr(off,'group') else ''
            if sec and 'Not designed' in s: d=side
            elif not off: d=front
            elif re.search(r'(?i)side|rear|secondary|party|lot|east|west|north|south|visible|elevation|wall',word) and not re.search(r'(?i)retain|garden|cheek|areaway',word): d=side
            else: d=None
            if d is not None: d[k]=d.get(k,0)+w
        if 'aint' in s and (pa in (0,1)):
            for c in re.split(r'[.;]',s):
                if not re.search('(?i)painted',c) or re.search(r'(?i)not painted|unpainted|paint (?:has been )?removed|partial|possibly',c): continue
                m=re.search(r'(?i)Designed \((?:[^)]*?, )?painted(?=[,)])',c)
                f=re.search(r'(?i)\b(?:fa[cç]ades?|fronts?|brick(?:work| fa[cç]ade)?|brownstone|building|house|masonry|upper (?:stories|floors)|exterior|walls?)\b(?: (?:is|are|was|has been|have been|now|currently|and [a-z]+(?:work)?|\())* ?\(?painted\b(?! (?:metal|wood|iron|sign|concrete|at|on|only|trim|lintel|sill|base|stoop|cornice|areaway))',c)
                g=re.search(r'(?i)painted (?:light |dark |pale |bright )?(%s)?(?:-colou?red)? ?(?:brick|fa[cç]ade|masonry|brownstone|stonework)\b(?! (?:base|trim|lintel|sill|stoop|areaway|wall|band|surround|step|cheek|foundation|chimney|parapet|basement|cornice|course|panel|entry|enframement))'%W,c)
                k=m or f or g
                if not k: continue
                if not m and re.search(r'(?i)\b(basement|base|first|ground|stoop|trim|areaway|rear|side|chimney|garage|party|cornice|parapet|garden|retaining|addition|bulkhead|yard|secondary|storefront)\b',c[:k.end()+30]): continue
                q=re.search(r'(?i)painted (?:a )?(?:light |dark |pale |bright )?(%s)\b(?! (?:trim|lintel|sill|metal|wood|iron|cornice|door|window|granite|base))'%W,c[k.start():]) if not m else None
                pa=COL.get(q[1].lower(),pa or 1) if q else pa or 1
    return front,side,pa


def entries(n):
    """A report by block and lot: [(heading, block, lots, text)]."""
    t=open(T + n + '.txt',errors='ignore').read().replace('\f','\n'); M=[m for m in BL.finditer(t) if len(m[0])<70 and '\n' not in m[0].strip()]
    if len(M)<8: return []
    cut=[]
    for m in M:
        s=t.rfind('\n',0,m.start())
        for _ in range(3):   # up to three lines of address above
            q=t.rfind('\n',0,s) if s>0 else 0; line=t[q+1:s].strip()
            if re.search(r'\d',line) and len(line)<110 and re.search(r'(?i)street|avenue|place|road|broadway|square|lane|boulevard|terrace|drive|court|west|slip|\baka\b|a/k|park',line) or not line: s=q
            else: break
        cut.append(s)
    out=[]
    for k,m in enumerate(M):
        e=t[cut[k]:cut[k+1] if k+1<len(M) else m.end()+4000]; lots=set()
        for a in re.split(r',|and|&',m[2]):
            q=[int(x) for x in re.findall(r'\d+',a)]
            if len(q)==2 and 0<q[1]-q[0]<80: lots|=set(range(q[0],q[1]+1))
            else: lots|=set(q)
        out.append((t[cut[k]:m.start()],int(m[1]),lots,e[:14000]))
    return out


ORD=dict(first=1,second=2,third=3,fourth=4,fifth=5,sixth=6,seventh=7,eighth=8,ninth=9,tenth=10,eleventh=11,twelfth=12,thirteenth=13,fourteenth=14,fifteenth=15,sixteenth=16,seventeenth=17,eighteenth=18,nineteenth=19,twentieth=20)
TY=dict(STREET='ST',AVENUE='AVE',PLACE='PL',SQUARE='SQ',ROAD='RD',LANE='LN',ALLEY='ALY',MEWS='MEWS',COURT='CT',TERRACE='TER')


def norm(a):
    """An address in short: 12 WEST NINTH STREET is 12 W 9 ST."""
    a=re.sub(r'[^A-Z0-9 ]',' ',str(a).upper()); a=re.sub(r'\b(\d+)(ST|ND|RD|TH)\b',r'\1',a)
    a=' '.join(TY.get(w,str(ORD[w.lower()]) if w.lower() in ORD else dict(EAST='E',WEST='W',NORTH='N',SOUTH='S',SAINT='ST').get(w,w)) for w in a.split()); return a
HEAD=re.compile(r'^\s*((?:(?:EAST|WEST|NORTH|SOUTH|East|West|North|South|SAINT|ST\.|St\.)\s+)?[A-Z0-9][A-Za-z0-9.\' -]{1,32}?\s(?:STREET|AVENUE|PLACE|SQUARE(?: NORTH| SOUTH| EAST| WEST)?|ROAD|LANE|ALLEY|MEWS|COURT|TERRACE|PARK WEST|Street|Avenue|Place)|BROADWAY|BOWERY|[A-Z]+ SLIP)\b[\s,.]*(.{0,60})$')
NO=re.compile(r"(?:#\s?|\bN[o0]s?\s?\.\s*)(\d{1,4})[A-Za-z]?(?:\s*(?:-|t[o0]|through|&|and|,)\s*(\d{1,4})\b)?((?:\s*,\s*\d{1,4})*(?:\s*,?\s*(?:and|&)\s*\d{1,4})?)")


def nums(m):
    """The house numbers in "Nos. 12-18"."""
    a=int(m[1]); out={a}
    if m[2]:
        b=int(m[2]); 
        if b<a and b<100: b+=a//100*100
        if a<b<=a+80 and (b-a)%2==0: out|=set(range(a,b+1,2))
        elif abs(b-a)<200: out.add(b)
    for x in re.findall(r'\d+',m[3] or ''): out.add(int(x))
    return out


def walk(n):
    """A report by street and number: [(street, numbers, text)]."""
    t=open(T + n + '.txt',errors='ignore').read().replace('\f','\n'); street=None; out=[]; L=t.split('\n'); cur=None
    def flush():
        if cur and cur[2]: out.append((cur[0],cur[1],'\n'.join(cur[2])))
    for l in L:
        h=HEAD.match(l)
        if h and (l.strip().upper()==l.strip() or re.search(r'(?i)between|betw|side|^$',h[2].strip()) or len(h[2].strip())<2) and not re.search(r'[a-z]{3,} [a-z]{3,}',h[1]) and not re.search(r'(?i)^the ',h[1].strip()):
            s=norm(h[1]); 
            if s!=street: flush(); cur=None; street=s
            m=re.search(r'\((?:N[o0]s?\.? ?)?(\d{1,4})\s*-\s*(\d{1,4})\)',l)
            continue
        m=re.match(r'^\s{0,14}'+NO.pattern,l)
        if m and street:
            flush(); cur=(street,nums(m),[l]); continue
        if cur: cur[2].append(l)
    flush(); return out


def fetch(n):
    """The text of one report."""
    if os.path.exists(f'{T}{n}.txt'): return
    f = f'{T}{n}.pdf'; r = subprocess.run(['curl', '-sS', '-f', '-m', '400', '--retry', '2', '-o', f, f'https://s-media.nyc.gov/agencies/lpc/lp/{n}.pdf'])
    if r.returncode == 0: subprocess.run(['pdftotext', '-layout', f, f'{T}{n}.txt'], stderr=subprocess.DEVNULL); os.remove(f)


def ready():
    """Downloads what is missing: list of districts, database, reports."""
    global DISTRICTS, DB
    os.makedirs(T, exist_ok=True); get = lambda name, query: os.path.exists(f'{RAW}/raw/{name}') or subprocess.run(['curl', '-fsS', '--retry', '4', '-o', f'{RAW}/raw/{name}', NYC + query], check=True)
    get('districts.json', 'skyk-mpzq.json?$select=lp_number,area_name,borough&$limit=500'); get('lpc_full.csv', 'gpmc-yuvp.csv?$select=bin,bbl,des_addres,date_low,mat_prim,mat_sec,mat_third,mat_four,mat_other,notes,altered,hist_dist,borough,style_prim,build_type&$limit=60000')
    DISTRICTS = pd.DataFrame(json.load(open(f'{RAW}/raw/districts.json'))); DISTRICTS['n'] = DISTRICTS.lp_number.str.replace(r'\D', '', regex=True).str.lstrip('0').str.zfill(4); DB = pd.read_csv(f'{RAW}/raw/lpc_full.csv', dtype=str).fillna('0')
    with ThreadPoolExecutor(4) as pool: list(pool.map(fetch, sorted(set(DISTRICTS.n))))


def read():
    """All reports: {(lot): what is said there}, {(report, street, number): the same}."""
    lots, doors = {}, {}
    for d in DISTRICTS.itertuples():
        if not os.path.exists(f'{T}{d.n}.txt'): continue
        for head, b, own, text in entries(d.n):
            f, s, p = looks(text)
            if f or s or p:
                for l in own: lots.setdefault((BORO.get(str(d.borough).split()[0].lower()) or BORO.get(d.borough, '?')) + str(b).zfill(5) + str(l).zfill(4), []).append((f, s, p, ' '.join(head.split())))
        if d.n >= '1902': continue   # those that go by street and number are the older ones
        for street, numbers, text in walk(d.n):
            parts = re.split(r'(?=\bN[o0]s?\. ?\d)', text); f, s, p = looks(text if len(parts) < 3 else ''.join(parts[:2]))
            for u in numbers: doors.setdefault((d.n, street, u), []).append((f, s, p, ''))
            for q in parts[2:]:   # a sentence with a number of its own speaks of that house
                m = NO.match(q)
                if not m: continue
                f, s, p = looks(re.split(r'(?<=[.;])\s', q)[0])
                if f or p:
                    for u in nums(m): doors.setdefault((d.n, street, u), []).append(({k: v * 2 for k, v in f.items()}, s, p, ''))
    return lots, doors


NAME = dict(red='Red Brick', orange='Orange Brick', brown='Brown Brick', tan='Tan Brick', buff='Buff Brick', beige='Beige Brick', yellow='Yellow Brick', cream='Buff Brick', white='White Brick', grey='Gray Brick', black='Black Brick', pink='Red Brick', salmon='Red Brick', amber='Yellow Brick', dark='Brown Brick')
TOLD = re.compile(r'(?i)\bred|orange|\btan\b|buff|beige|yellow|white|gr[ae]y|black|brown brick|iron-?spot|roman|ochre|flemish|philadelphia')


if __name__ == '__main__':
    ready(); lots, doors = read(); out = {}; number = dict(zip(DISTRICTS.area_name, DISTRICTS.n)); bare = lambda c: c.replace('iron ', '').replace('glazed ', ''); add = lambda e, i: {k: sum(q[i].get(k, 0) for q in e) / len(e) for k in {k for q in e for k in q[i]}}
    for d in DB[DB.bin.str.match(r'^\d{7}$') & ~DB.bin.str.endswith('000000')].itertuples():
        e = list(lots.get(d.bbl, [])); m = re.match(r'(\d+)(?: \d+)? (.*)', norm(d.des_addres)); n = number.get(d.hist_dist)
        if m and n: e += doors.get((n, m[2], int(m[1])), [])
        if len(e) > 1 and m: e = [q for q in e if q[3] and re.search(r'\b' + m[1] + r'\b', q[3])] or e
        r = {}; front, side = ({k: v for k, v in add(e, i).items() if k[1] == 'brick'} if e else {} for i in (0, 1)); paint = next((q[2] for q in e[::-1] if q[2]), 0)
        if re.search('(?i)brick|masonry|not determined|^0$|steel|concrete$', d.mat_prim) and not TOLD.search(d.mat_prim):
            t = max(front, key=front.get) if front else None
            if t and front[t] >= 1.4 and front[t] > .55 * sum(front.values()): c = bare(t[0]); r['front'] = 'Iron-Spot Brick, ' + c if 'iron' in t[0] and c not in ('red', 'orange', 'brown', 'black') else NAME[c]
            else:
                for w in (d.mat_sec, d.mat_third):
                    if TOLD.search(w) and 'rick' in w and d.mat_prim in ('Brick', 'Masonry', 'Steel Frame', 'Not determined', 'Steel'): r['front'] = w; break
        if side: r['side'] = NAME[bare(max(side, key=side.get)[0])]
        if paint: r['paint'] = paint if isinstance(paint, str) else ''
        if r: out[d.bin] = r
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reports.json'), 'w'), separators=(',', ':'), sort_keys=True); print(len(out), 'houses:', *(f'{sum(k in r for r in out.values())} with {k}' for k in ('front', 'side', 'paint')))
