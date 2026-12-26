"""Packs the public company list for the Businesses layer into site/data/firms.json.

Usage: python3 tools/business/export.py <firms_public.json> <lots.csv.gz> site/data/firms.json   (needs numpy and scipy)

Two privacy rules on top of the ones already applied to firms_public.json:
- a company whose address is a home (a lot with one or two homes and no business floor area) is left out;
- a small company that carries one person's name is shown without jobs, revenue or value, because those would describe that person.
"""
import csv, gzip, json, re, sys
from collections import Counter, defaultdict

import numpy as np
from scipy.spatial import cKDTree

SRC, LOTS, OUT = sys.argv[1:4]
SMALL = 20      # jobs; a larger firm's figures say little about the person it is named after
DEGREE = re.compile(r"\b(m\.? ?d|d\.? ?d\.? ?s|d\.? ?m\.? ?d|d\.? ?p\.? ?m|d\.? ?v\.? ?m|d\.? ?o|o\.? ?d|d\.? ?c|r\.? ?n|l\.? ?c\.? ?s\.? ?w|p\.? ?t|esq|esquire|ph\.? ?d|psy\.? ?d|c\.? ?p\.? ?a|l\.? ?ac|r\.? ?a|p\.? ?e|dr|attorney|psychologist)\b\.?", re.I)
PRACTICE = re.compile(r"\b(p\.? ?c|p\.? ?l\.? ?l\.? ?c|p\.? ?a)\b\.?\s*$", re.I)
FORMS = re.compile(r"\b(inc|incorporated|llc|l\.l\.c|ltd|limited|corp|corporation|llp|l\.l\.p|lp|l\.p|pllc|p\.l\.l\.c|pc|p\.c|co|dba)\b\.?", re.I)
WORDS = set('''group associates association partners partner company service services medical dental law legal realty management construction consulting consultants systems capital holdings fund funds enterprises enterprise solutions studio studios design designs architect architects architecture restaurant food foods contracting contractors electric electrical plumbing heating insurance agency brokerage trading import imports export industries industrial international global media production productions technology technologies tech lab labs health healthcare care center centre clinic practice advisors advisory wealth financial finance properties property development developers builders building firm brothers bros sons school academy transport transportation trucking express auto motors motor supply supplies products product jewelry jewelers diamond diamonds gems fashion fashions apparel textile textiles market marketing store stores shop cafe bar deli pharmacy home homes security cleaning maintenance engineering engineers physicians physician doctors surgery surgical pediatrics pediatric orthodontics dentistry therapy rehab rehabilitation wellness ny nyc york new brooklyn queens bronx manhattan staten island american national metro city park avenue street east west north south gallery galleries catering events hotel entertainment music films film pictures records publishing press books digital software data cloud network networks communications creative interactive collection beauty salon spa hair fitness yoga travel tours first best united universal general premier elite prime royal star sun blue green red black white gold golden silver family friends kids world the and of for'''.split())
FIRST = set('''james john robert michael william david richard joseph thomas charles christopher daniel matthew anthony mark donald steven paul andrew joshua kenneth kevin brian george edward ronald timothy jason jeffrey ryan jacob gary nicholas eric jonathan stephen larry justin scott brandon benjamin samuel gregory frank alexander raymond patrick jack dennis jerry peter mary patricia jennifer linda elizabeth barbara susan jessica sarah karen nancy lisa betty margaret sandra ashley kimberly emily donna michelle carol amanda dorothy melissa deborah stephanie rebecca laura sharon cynthia kathleen amy angela anna ruth maria jose juan carlos luis miguel mohammed mohammad muhammad ahmed ali moshe yosef chaim shlomo abraham isaac leah esther rachel alan allan allen neil marc howard martin philip phillip victor albert arthur harold henry walter adam aaron bruce barry craig carl douglas ellen evan fred gerald glenn harvey helen ira irene ivan jay jeff jeremy jill joan joel julia julie keith lawrence leon leonard lewis louis lori marcus marilyn mario marvin mitchell monica morris nathan nicole norman oscar pamela ralph randy roberta roger ronnie rosa roy russell seth sean shawn sheldon sidney simon stanley stuart susanna suzanne teresa theodore tina todd tony vincent warren wayne wendy yuri igor boris vladimir dmitry sergey olga svetlana natalia elena wei ming jian hong mei ying jing xiao rajesh sanjay anil sunil priya ravi amit antonio francisco pedro rafael ramon ricardo roberto salvatore giovanni angelo dominic bernard cheryl diane janet jean joyce judith kelly lauren madison megan olivia samantha victoria virginia zachary jonah noah ethan lucas mason logan sophia isabella mendel mordechai menachem yaakov yitzchok shmuel dov avi eli elie ezra hershel israel levi naftali pinchas solomon tzvi yehuda zev'''.split())
KEEP = {k: v for k, v in zip('llc pllc llp lp pc usa ny nyc md dds dmd cpa ii iii iv dba us uk hvac it ai tv'.split(), 'LLC PLLC LLP LP PC USA NY NYC MD DDS DMD CPA II III IV DBA US UK HVAC IT AI TV'.split())}


def personal(name, trade):
    """Does this company carry one person's (or a couple of people's) name?"""
    core = FORMS.sub(' ', name); words = [w.lower().strip("'") for w in re.findall(r"[A-Za-z']+", DEGREE.sub(' ', core))]; words = [w for w in words if w]
    if not words: return False
    plain = [w for w in words if w in WORDS and w not in ('and', 'the', 'of')]
    if DEGREE.search(core) and not plain: return True
    if PRACTICE.search(name.strip()) and trade in PROFESSIONS and (not plain or words[0] in FIRST): return True
    return any(w in FIRST for w in words[:3]) and not plain and 2 <= len(words) <= 5


def tidy(name):
    return re.sub(r"[A-Za-z]+", lambda m: KEEP.get(m.group().lower(), m.group()), ' '.join(name.split())).replace("'S", "'s").strip(' ,&')


raw = json.load(open(SRC)); rows = [dict(zip(raw['fields'], r)) for r in raw['rows']]
PROFESSIONS = {i for i, n in enumerate(raw['industries']) if n in ('Accounting & wealth advice', 'Dentists & orthodontists', 'Doctors & medical practices', 'Engineering & architecture', 'Law firms')}
lots = list(csv.DictReader(gzip.open(LOTS, 'rt'))); num = lambda r, k: float(r[k] or 0)
near, at = cKDTree(np.array([[num(r, 'x'), num(r, 'y')] for r in lots])).query(np.array([[r['x'], r['y']] for r in rows]))
home = [1 <= num(l, 'homes') <= 2 and num(l, 'com_m2') < 20 and l['bldgclass'][:1] in ('A', 'B') for l in (lots[i] for i in at)]

sites, count, seen = defaultdict(list), Counter(), set()
for r, h in zip(rows, home):
    if h: count['left out: home address'] += 1; continue
    key = (r['name'].lower(), r['x'], r['y'], r['industry'])
    if key in seen: count['left out: listed twice'] += 1; continue
    seen.add(key); hide = personal(r['name'], r['industry']) and (r['jobs'] or 0) < SMALL; count['figures hidden: one person’s name'] += hide; count['kept'] += 1
    k = lambda v: None if v is None else round(v / 1000)
    sites[r['x'], r['y']].append([tidy(r['name']), r['industry'], r['basis']] + ([] if hide else [r['jobs'], k(r['revenue']), k(r['valueLow']), k(r['valueHigh'])]))
out = {'industries': raw['industries'], 'basis': raw['basis'], 'sites': [[round(x / 10), round(y / 10), sorted(f, key=lambda v: -((v[3] if len(v) > 3 else 0) or 0))] for (x, y), f in sites.items()]}
json.dump(out, open(OUT, 'w'), separators=(',', ':'), ensure_ascii=False)
print(dict(count), len(out['sites']), 'buildings; distance to lot, metres', np.percentile(near, [50, 95]) / 10)
if '--sample' in sys.argv:
    import random
    random.seed(int(sys.argv[-1])); every = [f for s in out['sites'] for f in s[2]]
    print('HIDDEN', [f[0] for f in random.sample([f for f in every if len(f) == 3], 60)]); print('SHOWN, SMALL', [f[0] for f in random.sample([f for f in every if len(f) > 3 and (f[3] or 0) < 6], 170)])
