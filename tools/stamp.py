"""Update the fingerprints in sw.js when an app file has changed, so phones pick up the change.
Run it before every commit that touches the app. With --check it only reports."""
import hashlib, re, sys
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent
sw = REPO / 'sw.js'; text = sw.read_text()
code = lambda b: hashlib.sha256(b).hexdigest()[:10]
new = re.sub(r"^  '([^']+)': '[^']*',$", lambda m: f"  '{m[1]}': '{code((REPO / (m[1] if m[1] != './' else 'index.html')).read_bytes())}',", text, flags=re.M)
new = re.sub(r"const NAME = '[^']*'", '', new, count=1), new
name = 'subway-map-' + code(new[0].encode())
new = re.sub(r"const NAME = '[^']*'", f"const NAME = '{name}'", new[1], count=1)
if '--check' in sys.argv:
    sys.exit(None if new == text else 'sw.js is out of date: run python3 tools/stamp.py')
sw.write_text(new); print(name + (' (no change)' if new == text else ''))
