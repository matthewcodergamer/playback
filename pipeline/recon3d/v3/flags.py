import numpy as np
P=[str(q) for q in np.load('/tmp/g/w/cell.npz',allow_pickle=True)['parts']]; o=[]
for i,n in enumerate(P):
    if n.startswith(('curtain','towel up')) or n=='towel' or 'cord' in n or n=='rope': o.append('t%d'%i)
    if n.startswith(('floor','wall back','wall end','base','table','stool','clog','towel 11','towel 12','b1','b2','ew','door','obs','post','panel','storage','crossword')) and 'cup' not in n and 'book' not in n: o.append('n%d'%i)
o.append('e%d'%P.index('wall end')); o.append('f%d'%P.index('floor')); print(' '.join(o))
