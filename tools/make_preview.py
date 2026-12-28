"""Make the copy that opens inside Claude, in tools/work/preview.
Pages in Claude can't reach the MTA, so that copy shows the saved alerts in sample-alerts.js."""
import re,shutil
from pathlib import Path
REPO=Path(__file__).resolve().parent.parent; OUT=REPO/'tools'/'work'/'preview'
ABOUT='<meta name="claude:search" content="A full-screen New York City subway map for a phone, with streets and their names under the lines. Drag, pinch, or double-tap and hold then slide one finger to zoom. Tap a station or line for details, switch between weekday, weekend and late night service, and see which lines have delays or are out of service. Bright line colours on a pale map with black sign-style panels. Also called a transit map, metro map or train status app.">\n'
RELOAD='window.claude?.hot?.snapshot?.(()=>({x:cam.x,y:cam.y,k:cam.k}));const back=d=>{if(d&&isFinite(d.k)){Object.assign(cam,{x:d.x,y:d.y,k:d.k});keepIn();dirty=true}};window.claude?.hot?.ready?window.claude.hot.ready(back):back(window.claude?.hot?.data);\n'
def swap(s,a,b):
    assert s.count(a)==1,('not found once',a[:60]); return s.replace(a,b)
s=(REPO/'index.html').read_text()
s,n=re.subn(r'<link rel="manifest".*?<meta name="theme-color"[^>]*>\n','',s,flags=re.S); assert n==1
s=swap(s,'</title>\n','</title>\n'+ABOUT)
s=swap(s,'<script src="map-data.js"></script>\n','<script src="map-data.js"></script>\n<script src="sample-alerts.js"></script>\n')
s=swap(s,'window.subway={',RELOAD+'window.subway={')
OUT.mkdir(parents=True,exist_ok=True); (OUT/'index.html').write_text(s)
for f in ('map-data.js','streets.js'): shutil.copy(REPO/f,OUT)
shutil.copy(REPO/'tools'/'sample-alerts.js',OUT)
print('preview is in',OUT.relative_to(REPO))
