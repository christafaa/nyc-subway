"""Write map-data.js, the one file the app reads."""
import json,datetime
from paths import WORK,GTFS,REPO
from proj import world,P,LON0,LAT0,KX,KY
d=json.load(open(WORK/'raw.json'))
feed=json.load(open(GTFS/'feed_info.json')); feed=feed[0] if isinstance(feed,list) else feed
day=lambda s:datetime.datetime.strptime(s,'%Y%m%d').strftime('%-d %b %Y')
span=f"{day(feed['feed_start_date'])} to {day(feed['feed_end_date'])}"
# days that run a Saturday or Sunday timetable in the middle of the week
hol=sorted({c['date'] for c in json.load(open(GTFS/'calendar_dates.json')) if c['exception_type']=='1' and c['service_id'] in('Saturday','Sunday') and datetime.datetime.strptime(c['date'],'%Y%m%d').weekday()<5})
HOODS='''Inwood,40.8677,-73.9212|Washington Heights,40.8417,-73.9394|Harlem,40.8116,-73.9465|East Harlem,40.7957,-73.9389|Upper West Side,40.7870,-73.9754|Upper East Side,40.7736,-73.9566|Midtown,40.7549,-73.9800|Hell's Kitchen,40.7638,-73.9930|Chelsea,40.7465,-74.0014|Gramercy,40.7368,-73.9830|West Village,40.7345,-74.0050|East Village,40.7265,-73.9815|SoHo,40.7233,-74.0010|Lower East Side,40.7150,-73.9843|Tribeca,40.7175,-74.0090|Chinatown,40.7158,-73.9970|Financial District,40.7070,-74.0100|Roosevelt Island,40.7620,-73.9500
Greenpoint,40.7304,-73.9515|Williamsburg,40.7110,-73.9571|Bushwick,40.6958,-73.9171|Bedford-Stuyvesant,40.6872,-73.9418|Downtown Brooklyn,40.6920,-73.9857|Dumbo,40.7033,-73.9881|Fort Greene,40.6921,-73.9742|Park Slope,40.6710,-73.9800|Prospect Heights,40.6775,-73.9692|Crown Heights,40.6700,-73.9448|Red Hook,40.6754,-74.0083|Carroll Gardens,40.6795,-73.9991|Sunset Park,40.6455,-74.0124|Borough Park,40.6323,-73.9889|Bay Ridge,40.6264,-74.0299|Bensonhurst,40.6139,-73.9922|Flatbush,40.6409,-73.9624|East Flatbush,40.6482,-73.9300|Midwood,40.6204,-73.9603|Sheepshead Bay,40.5903,-73.9445|Coney Island,40.5755,-73.9859|Brownsville,40.6644,-73.9101|East New York,40.6663,-73.8821|Canarsie,40.6402,-73.9061|Flatlands,40.6230,-73.9330
Long Island City,40.7447,-73.9485|Astoria,40.7644,-73.9235|Sunnyside,40.7433,-73.9196|Woodside,40.7454,-73.9055|Jackson Heights,40.7557,-73.8831|Corona,40.7498,-73.8628|Flushing,40.7675,-73.8331|Elmhurst,40.7365,-73.8801|Forest Hills,40.7181,-73.8448|Kew Gardens,40.7090,-73.8300|Jamaica,40.7027,-73.7890|Ridgewood,40.7044,-73.9018|Middle Village,40.7174,-73.8743|Richmond Hill,40.6958,-73.8272|Ozone Park,40.6794,-73.8507|Howard Beach,40.6571,-73.8430|Far Rockaway,40.6030,-73.7550|Rockaway Park,40.5800,-73.8420|Bayside,40.7650,-73.7710
Riverdale,40.9005,-73.9100|Fordham,40.8615,-73.8955|Norwood,40.8780,-73.8790|Tremont,40.8480,-73.8930|Morrisania,40.8290,-73.9065|Mott Haven,40.8091,-73.9229|Hunts Point,40.8094,-73.8830|Soundview,40.8231,-73.8684|Pelham Bay,40.8500,-73.8330|Co-op City,40.8739,-73.8294|Wakefield,40.8960,-73.8521|Throgs Neck,40.8220,-73.8200
St George,40.6400,-74.0850|New Dorp,40.5734,-74.1159|Great Kills,40.5520,-74.1515|Tottenville,40.5080,-74.2400
Hoboken,40.7440,-74.0324|Jersey City,40.7200,-74.0540|Union City,40.7680,-74.0330|Fort Lee,40.8510,-73.9750|Newark,40.7357,-74.1800'''
BORO='Brooklyn,40.6030,-73.9130|Queens,40.7750,-73.7950|The Bronx,40.8230,-73.8180|Staten Island,40.5880,-74.1500|New Jersey,40.7900,-74.0900|Long Island,40.7450,-73.6000|Westchester,41.0000,-73.8200'
WATER='Hudson River,40.7560,-74.0170|East River,40.7180,-73.9715|Upper Bay,40.6700,-74.0420|Jamaica Bay,40.6120,-73.8450|Atlantic Ocean,40.5560,-73.9200|Flushing Bay,40.7690,-73.8580'
def pts(s):
    o=[]
    for t in s.replace('\n','|').split('|'):
        n,a,b=t.rsplit(',',2); x,y=world(float(b),float(a)); o.append([n,round(float(x)),round(float(y))])
    return o
J=lambda v:json.dumps(v,separators=(',',':'),ensure_ascii=False)
L=[]
L.append(f"// Map data for the subway map app, made by tools/build.sh from the MTA schedule for {span}.")
L.append('// Positions are whole metres on a stretched layout that enlarges Manhattan; line and land shapes are stored as steps from the point before.')
L.append('window.MAP={')
L.append(f'feed:"MTA schedule, {span}",')
L.append('holidays:'+json.dumps(hol)+',')
L.append('proj:'+J(dict(lon0=LON0,lat0=LAT0,kx=round(float(KX),3),ky=KY,**P))+',')
L.append('// id: [colour, group, name, when it runs]')
L.append('routes:{\n'+',\n'.join(J(k)+':'+J([v['c'],v['g'],v['n'],v['d']]) for k,v in d['routes'].items())+'},')
L.append('// station groups: [x, y, [stop ids]]')
L.append('groups:[\n'+',\n'.join(J(c) for c in d['cx'])+'],')
L.append('stops:'+J(d['stop'])+',')
L.append('names:'+J(d['names'])+',')
L.append('// for each time of day: c = line bundles [lines left to right, shape]; m = stations [group, bundle, point, lines that stop, names, lines that end here, stop ids]')
L.append('periods:{')
for p in('day','wknd','night'):
    q=d['periods'][p]
    L.append(p+':{c:[\n'+',\n'.join(J([' '.join(c[0]),c[1]]) for c in q['c'])+'],\nm:[\n'+',\n'.join(J([m[0],m[1],m[2],' '.join(m[3]),m[4],' '.join(m[5]),' '.join(m[6])]) for m in q['m'])+']}'+(',' if p!='night' else ''))
L.append('},')
L.append('land:{'+',\n'.join(k+':'+J(v) for k,v in d['geo'].items())+'},')
nm={'9th Street':'9 St','14th Street':'14 St','23rd Street':'23 St','33rd Street':'33 St','Christopher Street':'Christopher St','Grove Street':'Grove St'}
L.append('path:{lines:'+J(d['path']['l'])+',\nstops:'+J([[nm.get(s[0],s[0]),s[1],s[2],s[3]] for s in d['path']['s']])+'},')
L.append('hoods:'+J(pts(HOODS))+',')
L.append('boroughs:'+J(pts(BORO))+',')
L.append('water:'+J(pts(WATER)))
L.append('};')
f=REPO/'map-data.js'; f.write_text('\n'.join(L)+'\n'); print('wrote',f.name,f.stat().st_size,'bytes,',span,'holidays',hol)
