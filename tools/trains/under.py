"""Says where trains run underground.   under.py structure.json site/data

structure.json is made of the MTA's list of stations (data.ny.gov 39hk-dx4f), which says of each subway station how it is built. Writes under.json: the stations below the ground, and the mouths of tunnels between stations.
The page takes the track between two of these places as a tunnel, and lets half of the way from a station below the ground to one in the open be tunnel too, unless a mouth lies between them.
Railroads aren't in the MTA's list. Their stations and all mouths are from memory of the lines, to about 200 m.
"""
import json,os,sys
structure,site=sys.argv[1:3]; s=json.load(open(structure)); rail=json.load(open(site+'/rail.json'))['stations']
PATH_OPEN={'Journal Square','Harrison','Newark Penn Station'}
below=lambda k,name: k[:2]=='PA' and name not in PATH_OPEN or k in ('LI237','LI349','LI241','MN1','NJ105','AMNYP')
MOUTHS=[(40.7872,-73.9512),   # Metro-North under Park Avenue, 97th Street
        (40.7720,-74.0420),   # under the Hudson and the Palisades
        (40.7440,-73.9430),   # under the East River to Penn Station
        (40.7515,-73.9290),   # under the East River to Grand Central
        (40.6793,-73.9560),(40.6765,-73.9230),(40.6760,-73.9010),(40.6945,-73.8290),   # LIRR under Atlantic Avenue, in two parts; the second begins east of East New York
        (40.7240,-74.0500),   # PATH east of Journal Square
        (40.8175,-73.9610)]   # Amtrak under Riverside Park
xy=lambda lat,lon:[round((lon+73.95)*84478),round((lat-40.73)*111049)]
out={'stations':[k for k,v in s.items() if v['structure']=='Subway']+[r[0] for r in rail if below(r[0],r[1])],'mouths':[xy(*m) for m in MOUTHS]}
json.dump(out,open(site+'/under.json','w'),separators=(',',':')); print(len(out['stations']),'stations,',len(out['mouths']),'mouths,',os.path.getsize(site+'/under.json'),'bytes')
