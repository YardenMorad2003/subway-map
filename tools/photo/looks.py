"""Gives every building a wall material and colour.

usage: python3 tools/photo/looks.py RAW_DIR site/data      (needs numpy, pandas and shapely)

RAW_DIR is the working folder fetch.sh fills. In order of trust:
  1. landmark records name the main material of about 36,000 buildings;
  2. facade inspections list the wall types of about 16,000 buildings over six floors;
  3. OpenStreetMap, through Overture Maps, has colours or materials for some others, mainly towers;
  4. for the rest it is our guess from the kind of building, its year, height and borough, varied so that a street does not look uniform.
Writes looks.json: the palette [[r, g, b, kind]...] and, for "tall", "tall_nj", "tall_metro" and "landmarks", one byte per building in base64.
tools/shapes/pack.py asks chooser() for the buildings of the city itself.
"""
import base64,json,os,re,sys
import numpy as np,pandas as pd,shapely
# Kinds of wall, which the map draws differently
BRICK,ROW,STONE,GLASS,SLAB,HOUSE,WORKS,IRON,PANEL,PLAIN=range(10)   # PLAIN has no windows: what stands on roofs
P=[]; N={}
def add(name,rgb,kind): N[name]=len(P); P.append([int(rgb[i:i+2],16) for i in (0,2,4)]+[kind]); return name
RED=[add(f'red{i}',c,BRICK) for i,c in enumerate(['9a5a45','8e4f3e','a4664e','85493b','a87058'])]
DARK=[add(f'dark{i}',c,BRICK) for i,c in enumerate(['6e4438','7a5145','64453c'])]
TAN=[add(f'tan{i}',c,BRICK) for i,c in enumerate(['bfa27e','b8986f','c9b08c','ad8d68'])]
BUFF=[add(f'buff{i}',c,BRICK) for i,c in enumerate(['d3c19c','cdb88f','d9c9a8'])]
WHITE=[add(f'white{i}',c,SLAB) for i,c in enumerate(['d9d6cc','cfcbc0','e0ddd4'])]
GREY=[add(f'grey{i}',c,SLAB) for i,c in enumerate(['a9a59c','b7b2a7','99958d'])]
REDSLAB=[add(f'redslab{i}',c,SLAB) for i,c in enumerate(['9c5f4b','a86f58','8d5545','b08468'])]
BROWN=[add(f'brown{i}',c,ROW) for i,c in enumerate(['7d5441','8a5f4b','714a3a','94694f'])]
ROWRED=[add(f'rowred{i}',c,ROW) for i,c in enumerate(['98563f','8b4a38','a5664c','b07a5c'])]
ROWLIGHT=[add(f'rowlight{i}',c,ROW) for i,c in enumerate(['cdbfa5','c2b294','d8cdb8'])]
ROWPAINT=[add(f'rowpaint{i}',c,ROW) for i,c in enumerate(['d9d5ca','9fa6a4','7e8790','c7a98c'])]
LIME=[add(f'lime{i}',c,STONE) for i,c in enumerate(['cfc3ab','c6b99f','d8cdb7','beb196'])]
GRANITE=[add(f'granite{i}',c,STONE) for i,c in enumerate(['a39c93','8f8983','b3aba0'])]
TERRA=[add(f'terra{i}',c,STONE) for i,c in enumerate(['e2d9c5','d6c8ab'])]
GL=[add(f'glass{i}',c,GLASS) for i,c in enumerate(['6f8c9e','5b7789','87a2b0','4c6472','7b9793'])]
DKGL=[add(f'dkglass{i}',c,GLASS) for i,c in enumerate(['3a434b','2f3439','4a4a48'])]
BRONZE=[add('bronze0','5a4936',GLASS),add('bronze1','6b5842',GLASS)]
GRNGL=[add('green0','5d8580',GLASS),add('green1','6f938b',GLASS)]
SID=[add(f'side{i}',c,HOUSE) for i,c in enumerate(['e6e2d8','d8d3c6','c9cdcc','b9c3c9','d9cba9','a9b4a3','cdb9a0','9aa3a8','e9e6df','b7a58f'])]
HBRICK=[add(f'hbrick{i}',c,HOUSE) for i,c in enumerate(['9d5e49','a86d55','8d5443','b98d6c'])]
WORK=[add(f'work{i}',c,WORKS) for i,c in enumerate(['a89b89','b9b0a2','98786a','8f8a83','c6c0b4','8c5d4c'])]
IRONS=[add(f'iron{i}',c,IRON) for i,c in enumerate(['dcd6c8','c9bfa9','b8b6ae','e4e0d6'])]
PAN=[add(f'panel{i}',c,PANEL) for i,c in enumerate(['8c9092','6f7478','b4b3ae','a48c70','5d5f61'])]
ALUM=[add('alum0','a7aeb2',PANEL),add('alum1','bcc1c3',PANEL)]
COPPER=[add('copper','7fa394',STONE)]; BLACK=[add('black','3d3a37',PANEL)]; PINK=[add('pink0','b89886',STONE),add('pink1','96685a',STONE)]; TEAL=[add('teal','77a096',STONE)]; BLIND=[add('blind','a08c80',PLAIN)]
ALL=np.array([p[:3] for p in P],float)

def lab(rgb):
    v=np.asarray(rgb,float)/255; v=np.where(v>.04045,((v+.055)/1.055)**2.4,v/12.92); m=np.array([[.4124,.3576,.1805],[.2126,.7152,.0722],[.0193,.1192,.9505]]); x=v@m.T/np.array([.9505,1,1.089]); f=np.where(x>.008856,np.cbrt(x),7.787*x+16/116)
    return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
LAB=lab(ALL); KIND=np.array([p[3] for p in P])
def nearest(rgb,kinds): d=((LAB-lab(rgb))**2).sum(-1); d[~np.isin(KIND,kinds)]=1e9; return int(d.argmin())

def landmark(m,cls,h):
    m=(m or '').lower().replace('steel frame',''); small=h<22 and cls[:1] in 'ABCSNRKM'
    for k,v in (('brownstone',BROWN),('blue-green',TEAL),('cast iron',IRONS),('limestone',LIME if h>25 else ROWLIGHT),('terra cotta',TERRA),('granite',GRANITE),('marble',TERRA),('glass',GL),('wood',SID),('clapboard',SID),('vinyl',SID),('shingle',SID),('siding',SID),('formstone',ROWLIGHT),('stoneface',ROWLIGHT),
                ('buff',BUFF),('tan ',TAN),('beige',TAN),('yellow',BUFF),('blonde',BUFF),('roman brick',TAN),('ochre',TAN),('white brick',WHITE),('white glazed',WHITE),('gray brick',GREY),('light brick',BUFF),('brown brick',DARK),('dark brick',DARK),('iron-spot',TAN),('orange',RED[2:]),
                ('stucco',ROWPAINT),('brick',ROWRED if small else RED),('concrete',GREY),('block',GREY),('sandstone',BROWN),('schist',GRANITE),('fieldstone',GRANITE),('stone',ROWLIGHT if small else LIME),('ashlar',LIME),('metal',PAN),('steel',PAN),('iron',IRONS),('masonry',ROWRED if small else TAN)):
        if k in m: return v
def inspected(t,y,h):
    t=(t or '').upper(); g='GLASS' in t or 'CURTAIN' in t or 'WINDOW WALL' in t; brick='BRICK' in t; stone=any(k in t for k in ('LIMESTONE','GRANITE','MARBLE','NATURAL STONE')) 
    if g and not brick and y>1945: return GL+GL+DKGL if y>1985 else DKGL+GL+BRONZE
    if brick or 'MASONRY' in t and not stone:
        if y<1946: return RED+RED+TAN+BUFF+DARK if 'TERRA' not in t else TAN+BUFF+RED+LIME
        return REDSLAB+WHITE+REDSLAB+GREY+BUFF if y<1985 else RED+TAN+BUFF+DARK
    if stone: return LIME+LIME+GRANITE if y<1950 else GRANITE+LIME
    if 'METAL' in t or 'ALUMINUM' in t: return PAN+ALUM+GL
    if 'CONCRETE' in t or 'PRECAST' in t: return GREY+WHITE
    if 'STUCCO' in t or 'EIFS' in t: return WHITE+BUFF
def guess(cls,y,h,area,boro,hist):
    a=cls[:1]; y=y if y>1700 else 1930
    if a in 'AB' or cls in ('C0','S1','S2','C3') and h<14 or a=='R' and h<12:
        if a=='R': return HBRICK+HBRICK+SID[:3]
        if cls=='B1' : return HBRICK
        if cls in('B2',): return SID
        if cls=='A4' or (y<1922 and boro in '123' and cls not in('A1','A2','B2') and h>8): return BROWN+BROWN+ROWRED+ROWRED+ROWLIGHT if (boro=='3' or boro=='1') else ROWRED+ROWLIGHT+HBRICK
        if cls=='A5': return HBRICK+HBRICK+HBRICK+SID[:4]
        if boro=='5' or cls in('A1','A2','A0','A8','A6'): return SID+SID+HBRICK
        return HBRICK+SID if boro=='4' else HBRICK+HBRICK+ROWPAINT+SID[:5]
    if a in 'CS': return (ROWRED+ROWRED+BROWN+ROWLIGHT+ROWPAINT if h<17 else RED*3+TAN+BUFF+DARK) if y<1946 else REDSLAB+RED+TAN+GREY
    if a=='D' or a=='R' or a=='L' and h>20:
        if a=='L': return IRONS+RED+TAN
        if y<1946: return RED*2+TAN*2+BUFF+DARK+LIME[:2]
        if y<1980: return REDSLAB*3+WHITE*2+BUFF+GREY
        if y<2000: return REDSLAB+TAN+DARK+GREY
        return GL*2+PAN+GREY+DARK+TAN if h>40 else PAN+GREY+DARK+TAN+GL
    if a=='O':
        if y<1946: return LIME*2+TAN+BUFF+RED if h>30 else RED+LIME+TAN
        if h>45: return (DKGL*2+GL+BRONZE+GRANITE+LIME[:1]+ALUM) if y<1990 else GL*4+GRNGL+GRANITE
        return RED+PAN+GL+GREY
    if a=='H': return GL+GL+PAN+GREY+TAN if y>1985 else TAN+RED+LIME
    if a=='L': return IRONS+RED+TAN
    if a in 'EFGUTZ': return WORK
    if a=='K' or a=='J' or a=='P': return RED+TAN+BUFF+WORK if y<1960 or h<9 else PAN+GL+WORK
    if a=='M': return GRANITE+LIME+RED+TAN
    if a=='W': return RED+DARK+TAN+BUFF if y<1950 else RED+REDSLAB+GREY+PAN
    if a=='I': return RED+TAN+WHITE+GL if y>1950 else RED+TAN+LIME
    if a in 'QVY': return RED+GREY+WORK
    return RED+TAN+BUFF
OSM={'brick':RED+TAN,'glass':GL,'mirror':GL,'concrete':GREY,'cement_block':GREY,'stone':LIME,'limestone':LIME,'granite':GRANITE,'marble':TERRA,'metal':PAN,'steel':PAN,'aluminium':ALUM,'wood':SID,'plaster':ROWPAINT,'stucco':ROWPAINT,'vinyl':SID,'plastic':SID,'timber_framing':SID,'sandstone':BROWN,'copper':COPPER}
CSS={'white':'eeeeee','brown':'8a5a3c','red':'9a4a3a','grey':'999999','gray':'999999','beige':'d6c7a4','tan':'c4a67e','black':'333333','yellow':'d8c27a','blue':'6f8ca8','green':'6f938b','silver':'b4b8bb','orange':'b8713f','maroon':'703030','burgundy':'703030','cream':'e2d9c0','lightgrey':'c4c4c4','lightgray':'c4c4c4','darkgrey':'666666','darkgray':'666666','darkred':'7a3a30','lightblue':'9fb6c4'}
def colour(c):
    c=(c or '').strip().lower().replace(' ',''); c=CSS.get(c,c.lstrip('#')); c=''.join(x*2 for x in c) if re.fullmatch('[0-9a-f]{3}',c) else c
    return [int(c[i:i+2],16) for i in (0,2,4)] if re.fullmatch('[0-9a-f]{6}',c) else None

# Towers people know, as we know them.
KNOWN={'Central Park Tower':GL[2:3],'111 West 57th Street (Steinway Tower)':TERRA[1:],'One World Trade Center':GL[2:3],'One Vanderbilt':GL[2:3],'432 Park Avenue':WHITE[:1],'432 Park Avenue (base)':WHITE[:1],'30 Hudson Yards':GL[:1],'Empire State Building':LIME[1:2],'3 World Trade Center':GL[:1],'53 West 53':DKGL[:1],'35 Hudson Yards':GL[1:2],
 'The Brooklyn Tower':BLACK,'One57':GL[1:2],'50 Hudson Yards':GL[2:3],'One Manhattan West':GL[:1],'4 World Trade Center':GL[2:3],'220 Central Park South':LIME[2:3],'Chrysler Building':[N['grey1']],'30 Park Place':LIME[:1],'Citigroup Center':ALUM[1:],'15 Hudson Yards':GL[:1],'125 Greenwich Street':GL[:1],'Bank of America Tower':GL[2:3],
 '8 Spruce Street':ALUM[1:],'Trump World Tower':BRONZE[:1],'30 Rockefeller Plaza':LIME[:1],'28 Liberty Street':ALUM[:1],'70 Pine Street':TAN[2:3],'40 Wall Street':LIME[1:2],'Bloomberg Tower':GL[:1],'262 Fifth Avenue':ALUM[:1],'One Manhattan Square':GL[1:2],'Woolworth Building':TERRA[:1],'City Spire':LIME[3:],'New York Times Building':[N['white1']],
 'Carnegie Hall Tower':TAN[3:],'Exxon Building':GRANITE[2:],'AXA Center':GRANITE[:1],'7 World Trade Center':GL[2:3],'200 West Street':GL[2:3],'3 World Financial Center':GRANITE[:1],'2 World Financial Center':GRANITE[:1],'1 World Financial Center':GRANITE[:1],'One Liberty Plaza':BLACK,'One Penn Plaza':DKGL[:1],'383 Madison Avenue':GRANITE[:1],'20 Exchange Place':LIME[:1],
 'Time Warner Center':DKGL[:1],'Salmon Tower Building':LIME[:1],'Metropolitan Tower':DKGL[1:2],'270 Park Avenue':BRONZE[1:],'McGraw Hill Building':PINK[1:],'Mobil Building':ALUM[1:],'Solow Building':DKGL[1:2],'Lincoln Building':LIME[1:2],'Americas Tower Offices':GRANITE[:1],'1 New York Plaza':GREY[:1],'Morgan Stanley Building':DKGL[:1],'One Court Square':GRNGL[:1],'Olympic Towers':BRONZE[:1],
 'Worldwide Plaza':TAN[1:2],'Chanin Building':BUFF[:1],'Waldorf Astoria':LIME[:1],'General Electric Building':DARK[1:2],'Metropolitan Life Tower':TERRA[:1],'Celanese Building':GRANITE[2:],'Time & Life Building':LIME[:1],'New York Marriott Marquis Hotel':GREY[:1],'Hearst Tower':GL[2:3],'Trump International Hotel & Tower':BRONZE[:1],'Flatiron Building':LIME[:1],
 'United Nations Secretariat':GRNGL[:1],'Seagram Building':BRONZE[:1],'Manhattan Municipal Building':LIME[:1],'New York Life Building':LIME[:1],'The San Remo':BUFF[:1],'Grand Central Terminal':LIME[:1],"St. Patrick's Cathedral":TERRA[:1],'Guggenheim Museum':WHITE[2:],'Helmsley Building':LIME[:1],'Williamsburgh Savings Bank Tower':BUFF[:1],'Statue of Liberty':COPPER,'Nelson Tower':TAN[:1]}
# The same for towers that have no name in our files, by the city's building number: 520 5 Av, 430 E 58, 3 Court Sq, 130 William, Brooklyn Point, 55 Water, 767 5 Av (GM), 7 Times Sq, 140 Broadway, 200 Amsterdam Av, 1 Wall, 599 Lexington Av, 1745 Broadway,
# 425 Park Av, 200 Park Av (MetLife), 520 Park Av, 455 Madison Av, 33 Thomas (no windows), 2 E 61 (Pierre), 781 5 Av (Sherry-Netherland), 1345 6 Av, 30 E 29, 345 Park Av, 1114 6 Av (Grace), One Madison, 550 Madison Av, 520 Madison Av, 26 Federal Plaza, 919 3 Av, 55 Church, 299 Park Av, 1166 6 Av, 200 E 69, 19 Dutch.
TOWERS={'1091887':TERRA[1:],'1090365':LIME[1:2],'4005166':GL[:1],'1090562':PAN[4:],'3396962':PAN[2:3],'1083346':GREY[2:],'1036082':TERRA[:1],'1086069':GL[2:3],'1001027':BLACK,'1030358':LIME[:1],'1000815':LIME[2:3],'1036467':GL[4:],'1086135':GL[3:4],
 '1083719':DKGL[1:2],'1091575':BRONZE[:1],'1036460':GREY[1:2],'1034196':TERRA[:1],'1087769':BRONZE[1:],'1035769':PINK[:1],'1035727':PINK[1:],'1001674':PAN[2:3],'1038577':DKGL[1:2],'1075702':BLACK,'1036223':DKGL[1:2],'1071414':DKGL[1:2],'1043902':BUFF[1:2],'1090115':GL[1:2],
 '1036505':GL[2:3],'1085630':GREY[1:2],'1090526':LIME[:1],'1035462':BRONZE[:1],'1085517':BLIND,'1040809':BUFF[:1],'1040751':TAN[2:3],'1001228':TAN[1:2]}
PLACES={(-3147,1704):ALUM[:1]}   # too new for a number: 262 5 Av, in metres on our map
num=lambda v:N[v] if isinstance(v,str) else v

def ring(b,o=2):
    v=np.array(b[o:],float).reshape(-1,2); return np.cumsum(v,0)/10
def chooser(RAW):
    """Reads the records. Returns pick(outline, height, seed, footprint or None if unknown), which gives a palette entry, and a count of where the answers came from."""
    foot=pd.read_pickle(f'{RAW}/foot.pkl'); g=shapely.from_wkb(foot.g.values); tree=shapely.STRtree(g); foot['year']=pd.to_numeric(foot.construction_year,errors='coerce').fillna(0).astype(int)
    pl=pd.read_csv(f'{RAW}/raw/pluto.csv',dtype=str); pl['bbl']=pl.bbl.str.split('.').str[0]; pl=pl.drop_duplicates('bbl').set_index('bbl'); cls=pl.bldgclass.fillna('').to_dict(); yr=pd.to_numeric(pl.yearbuilt,errors='coerce').fillna(0).astype(int).to_dict(); hist=pl.histdist.notna().to_dict()
    lp=pd.read_csv(f'{RAW}/raw/lpc.csv',dtype=str); lp=lp[lp.mat_prim.notna()&~lp.mat_prim.isin(['Not determined','Undetermined'])].drop_duplicates('bin').set_index('bin').mat_prim.to_dict()
    fi=pd.read_csv(f'{RAW}/raw/fisp.csv',dtype=str).sort_values('cycle'); cols=[c for c in fi if c.startswith('exterior')]; fi['t']=fi[cols].fillna('').agg(' '.join,axis=1); fi=fi[fi.t.str.strip()!=''].drop_duplicates('bin',keep='last').set_index('bin').t.to_dict()
    ov=pd.read_pickle(f'{RAW}/ov.pkl'); ox=(ov.x.values+73.95)*84478; oy=(ov.y.values-40.73)*111049; otree=shapely.STRtree(shapely.points(ox,oy)); osm=list(zip(ov.facade_material,ov.facade_color))
    bins,bbl,year=foot.bin.values,foot.base_bbl.str.split('.').str[0].values,foot.year.values; tally={}
    def pick(poly,h,seed,i=None):
        if i is None: c=poly.representative_point(); q=tree.query(c,predicate='within'); q=q if len(q) else tree.query_nearest(c,max_distance=6); i=q[0] if len(q) else None
        B,L=(bins[i],bbl[i]) if i is not None else ('',''); k=cls.get(L,''); y=int(year[i]) if i is not None and year[i] else yr.get(L,0)
        if B in TOWERS: note('known'); return num(TOWERS[B][0])
        how,v='records',landmark(lp.get(B),k or 'O',h)
        if not v: how,v='inspections',inspected(fi.get(B),y,h) if B in fi else None
        if v is None or not v or h>90:
            o=[n for n in otree.query(poly.buffer(1),predicate='contains')]
            for n in o:
                m,col=osm[n]; col=colour(col) if isinstance(col,str) else None; fam=OSM.get(m) if isinstance(m,str) else None
                if col is not None and (h>40 or fam):
                    kinds={num(x):0 for x in fam} if fam else None; ks=[KIND[a] for a in kinds] if kinds else ([GLASS,PANEL,STONE,SLAB] if h>60 and y>1950 else [BRICK,STONE,SLAB,ROW]); note('osm'); return nearest(col,ks)
                if fam and not v: how,v='osm',fam; break
        if not v: how,v='guess',guess(k or ('O' if h>60 else 'C1'),y,h,poly.area,L[:1] or '1',hist.get(L,False))
        note(how); r=np.random.default_rng(seed); return num(v[int(r.integers(len(v)))])
    def note(how): tally[how]=tally.get(how,0)+1
    return pick,tally
def main(RAW,SITE):
    pick,tally=chooser(RAW); out={}
    def do(name,lst):
        a=bytearray()
        for b in lst:
            r=ring(b); p=shapely.Polygon(r) if len(r)>2 else shapely.Point(r[0]).buffer(1); p=p if p.is_valid else shapely.make_valid(p); c=p.centroid; a.append(pick(p,b[0]/10,[abs(int(c.x))//3,abs(int(c.y))//3,int(b[0]//50)]))
        out[name]=base64.b64encode(bytes(a)).decode()
    do('tall',json.load(open(f'{SITE}/tall.json')))
    for n in ('tall_nj','tall_metro'):
        a=bytearray()
        for b in json.load(open(f'{SITE}/{n}.json')): r=np.random.default_rng([abs(b[2]),abs(b[3])]); v=GL*3+REDSLAB+GREY+TAN+PAN; a.append(num(v[int(r.integers(len(v)))]))
        out[n]=base64.b64encode(bytes(a)).decode()
    a=bytearray()
    for i,m in enumerate(json.load(open(f'{SITE}/landmarks.json'))):
        if m['name'] in KNOWN: a.append(num(KNOWN[m['name']][0])); continue
        a.append(pick(shapely.Point(m['x']/10,m['y']/10).buffer(6),m['h'],[i]))
    out['landmarks']=base64.b64encode(bytes(a)).decode()
    json.dump({'palette':P,'by':out},open(f'{SITE}/looks.json','w'),separators=(',',':')); print(len(P),'colours',os.path.getsize(f'{SITE}/looks.json')//1000,'KB',tally)
if __name__=='__main__': main(*sys.argv[1:3])
