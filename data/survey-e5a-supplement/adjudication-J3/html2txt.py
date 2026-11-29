import sys, re, html
from html.parser import HTMLParser
class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.out=[]; s.skip=0
    def handle_starttag(s,t,a):
        if t in ('script','style','math','annotation'): s.skip+=1
        if t in ('p','div','h1','h2','h3','h4','h5','h6','li','tr','br','section','figcaption','table'): s.out.append('\n')
        if t in ('h1','h2','h3','h4','h5','h6'): s.out.append('#### ')
    def handle_endtag(s,t):
        if t in ('script','style','math','annotation'): s.skip=max(0,s.skip-1)
        if t in ('td','th'): s.out.append(' | ')
    def handle_data(s,d):
        if not s.skip: s.out.append(d)
src=open(sys.argv[1],encoding='utf-8',errors='replace').read()
# keep alttext of math
src=re.sub(r'<math[^>]*alttext="([^"]*)"[^>]*>', lambda m:' '+html.unescape(m.group(1))+' <math>', src)
p=P(); p.feed(src)
t=''.join(p.out)
t=re.sub(r'[ \t]+',' ',t); t=re.sub(r'\n\s*\n+','\n\n',t)
sys.stdout.reconfigure(encoding='utf-8')
print(t)
