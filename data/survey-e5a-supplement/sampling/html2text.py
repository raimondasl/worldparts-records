import sys, re, html
from html.parser import HTMLParser
class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.out=[]; s.skip=0
    def handle_starttag(s,t,a):
        if t in ("script","style","math"): s.skip+=1
        if t in ("p","div","tr","li","h1","h2","h3","h4","h5","h6","br","table","figcaption","caption","section"): s.out.append("\n")
        if t in ("td","th"): s.out.append(" | ")
        if t=="a":
            for k,v in a:
                if k=="href" and v and ("github" in v or "huggingface" in v): s.out.append(f" <{v}> ")
        if t=="math":
            for k,v in a:
                if k=="alttext" and v: s.out.append(" "+v+" ")
    def handle_endtag(s,t):
        if t in ("script","style","math"): s.skip=max(0,s.skip-1)
    def handle_data(s,d):
        if not s.skip: s.out.append(d)
for fn in sys.argv[1:]:
    p=P(); p.feed(open(fn,encoding="utf-8",errors="replace").read())
    txt=re.sub(r"[ \t]+"," ","".join(p.out)); txt=re.sub(r"\n\s*\n+","\n\n",txt)
    open(fn.rsplit(".",1)[0]+".txt","w",encoding="utf-8").write(txt)
    print(fn, len(txt))
