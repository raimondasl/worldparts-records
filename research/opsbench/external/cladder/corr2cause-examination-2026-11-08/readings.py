import itertools
def children(g,v): return {b for a,b in g if a==v}
def parents(g,v): return {a for a,b in g if b==v}
def reach(g,s,forbid=()):
    "nodes reachable from s by directed paths of length>=1 never entering forbid"
    out,todo=set(),[s]
    while todo:
        u=todo.pop()
        for w in children(g,u):
            if w in forbid or w in out: continue
            out.add(w); todo.append(w)
    return out
def creach(g,s,forbid=()):
    "ancestors via paths avoiding forbid"
    out,todo=set(),[s]
    while todo:
        u=todo.pop()
        for w in parents(g,u):
            if w in forbid or w in out: continue
            out.add(w); todo.append(w)
    return out
def path_len2(g,a,b):
    return any(c!=b and b in reach(g,c) for c in children(g,a))
def anc(g,a,b): return b in reach(g,a)
R={}
R['direct_cause']={'edge':lambda g,a,b:(a,b) in g}
R['indirect_cause']={'anc_not_parent':lambda g,a,b:anc(g,a,b) and (a,b) not in g,
                     'path>=2':lambda g,a,b:path_len2(g,a,b),
                     'ancestor':lambda g,a,b:anc(g,a,b)}
R['cause_through_another']={'path>=2':lambda g,a,b:path_len2(g,a,b),
                     'anc_not_parent':lambda g,a,b:anc(g,a,b) and (a,b) not in g,
                     'ancestor':lambda g,a,b:anc(g,a,b)}
R['common_effect']={'common_child':lambda g,a,b:bool(children(g,a)&children(g,b)),
    'common_desc':lambda g,a,b:bool(reach(g,a)&reach(g,b)),
    'common_desc_avoid':lambda g,a,b:bool(reach(g,a,(b,))&reach(g,b,(a,)))}
R['common_cause']={'common_parent':lambda g,a,b:bool(parents(g,a)&parents(g,b)),
    'common_anc':lambda g,a,b:bool(creach(g,a)&creach(g,b)),
    'common_anc_avoid':lambda g,a,b:bool(creach(g,a,(b,))&creach(g,b,(a,)))}
