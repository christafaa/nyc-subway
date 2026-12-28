"""Give sw.js a new version name when an app file has changed, so phones pick up the change.
Run it before every commit that touches the app. With --check it only reports."""
import hashlib, re, sys
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent
sw = REPO / 'sw.js'; text = sw.read_text()
files = re.findall(r"'([\w-]+\.\w+)'", text[text.index('const FILES'):text.index('];')])
digest = hashlib.sha256(re.sub(r"const NAME = '[^']*'", '', text).encode())
for f in files: digest.update((REPO / f).read_bytes())
name = 'subway-map-' + digest.hexdigest()[:10]
now = re.search(r"const NAME = '([^']*)'", text)[1]
if '--check' in sys.argv:
    sys.exit(None if now == name else 'sw.js is out of date: run python3 tools/stamp.py')
sw.write_text(text.replace(f"'{now}'", f"'{name}'")); print(name if now != name else name + ' (no change)')
