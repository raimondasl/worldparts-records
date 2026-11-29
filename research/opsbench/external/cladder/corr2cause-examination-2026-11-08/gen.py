"""Re-implementation of the label computation described in code/data_gen.cpp and
code/data_verbalize.py of causalNLP/corr2cause, with switches for the two suspected faults.
Nodes are 1..n; node 1 = A."""
import itertools, functools

def _mp(n):
    m={}; k=0
    for i in range(1,n):
        for j in range(i+1,n+1):
            m[i,j]=k; k+=1
    return m

def relations(n, edges, fork_bug=True):
    """pair_relations[x][y], the OR of the codes over all simple paths from x to y."""
    E=[[0]*(n+2) for _ in range(n+2)]
    for a,b in edges: E[a][b]=1
    def terminal(st):
        P=len(st)-1            # st[0] unused, st[1]=x, st[P]=y
        x,y=st[1],st[P]; EN=P-1
        if P<=2:
            if E[x][y]: return 1
            if E[y][x]: return 4
        L=0
        for i in range(1,P):
            if E[st[i]][st[i+1]]: L+=1
            else: break
        R=0
        for i in range(P,1,-1):
            if E[st[i]][st[i-1]]: R+=1
            else: break
        if L==EN: return 2
        if R==EN: return 8
        if L+R==EN: return 16
        L=0; R=0
        for i in range(1,P):
            if E[st[i+1]][st[i]]: L+=1
            else: break
        if fork_bug:
            # for(i=P;i>1;i++): the slot after the top of the stack is 0 and edges[.][0]=0,
            # so the loop stops after at most one step
            if E[st[P-1]][st[P]]: R=1
        else:
            for i in range(P,1,-1):
                if E[st[i-1]][st[i]]: R+=1
                else: break
        if L+R==EN: return 32
        return 64
    def dfs(st,occ,end):
        cur=st[-1]
        if cur==end: return terminal(st)
        occ.add(cur); r=0
        for i in range(1,n+1):
            if i not in occ and (E[cur][i] or E[i][cur]):
                r|=dfs(st+[i],occ,end)
        occ.discard(cur)
        return r
    return {(x,y):dfs([0,x],set(),y) for x in range(1,n+1) for y in range(1,n+1) if x!=y}

def rep_of(n,H):
    """Smallest upper-triangular mask isomorphic to H (the unique-DAG representative)."""
    mp=_mp(n); best=None
    for q in itertools.permutations(range(1,n+1)):
        Q=dict(zip(range(1,n+1),q))
        if all(Q[a]<Q[b] for a,b in H):
            m=sum(1<<mp[Q[a],Q[b]] for a,b in H)
            if best is None or m<best: best=m
    return best

def decode(n,mask):
    mp=_mp(n)
    return frozenset((i,j) for (i,j),k in mp.items() if mask>>k&1)

@functools.lru_cache(maxsize=None)
def stored_permutation(n,H):
    """(representative edges, first p in lexicographic order with p(G)=H)."""
    G=decode(n,rep_of(n,H))
    for p in itertools.permutations(range(1,n+1)):
        P=dict(zip(range(1,n+1),p))
        if frozenset((P[a],P[b]) for a,b in G)==H:
            return G,P
    raise AssertionError

@functools.lru_cache(maxsize=None)
def rel_cached(n,G,fork_bug):
    return relations(n,G,fork_bug)

def table(n, mec, wrong_read=True, fork_bug=True):
    """count[i,j][k] over the MEC's labelled graphs."""
    cnt={}
    for H in mec:
        G,P=stored_permutation(n,H)
        rel=rel_cached(n,G,fork_bug)
        inv={v:k for k,v in P.items()}
        for i in range(1,n+1):
            for j in range(1,n+1):
                if i==j: continue
                r=rel[P[i],P[j]] if wrong_read else rel[inv[i],inv[j]]
                for k in range(7):
                    if r>>k&1: cnt[i,j,k]=cnt.get((i,j,k),0)+1
    return cnt

# which (ordered low<high pair, relation bit) a sentence asks about
def asked(hyp,idx):
    kind,a,b=hyp; x,y=idx[a],idx[b]
    lo,hi=min(x,y),max(x,y)
    if kind=='direct_cause':
        return (x,y,0) if x<y else (y,x,2)
    if kind=='cause_through_another' or kind=='indirect_cause':
        return (x,y,1) if x<y else (y,x,3)
    if kind=='common_effect': return (lo,hi,4)
    if kind=='common_cause': return (lo,hi,5)
    raise KeyError(kind)
