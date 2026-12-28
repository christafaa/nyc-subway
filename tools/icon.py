"""Original app icon: three lines meeting at one station."""
from pathlib import Path
from playwright.sync_api import sync_playwright
svg='''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="%d" height="%d"><rect width="512" height="512" fill="#141414"/><rect y="58" width="512" height="12" fill="#fff"/>
<g fill="none" stroke-width="66"><path d="M166 520V130" stroke="#D82233"/><path d="M256 520V130" stroke="#F6BC26"/><path d="M346 520V130" stroke="#0062CF"/></g>
<path d="M166 312h180" stroke="#141414" stroke-width="124" stroke-linecap="round"/><path d="M166 312h180" stroke="#fff" stroke-width="86" stroke-linecap="round"/></svg>'''
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome',args=['--no-sandbox'])
    for n in(180,192,512):
        p=b.new_page(viewport=dict(width=n,height=n)); p.set_content('<!DOCTYPE html><html><head><style>body{margin:0}svg{display:block}</style></head><body>'+svg%(n,n)+'</body></html>'); p.screenshot(path=Path(__file__).parent.parent/f'icon-{n}.png'); p.close()
    b.close()
