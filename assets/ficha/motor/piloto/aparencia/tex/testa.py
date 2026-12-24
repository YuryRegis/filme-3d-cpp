from tex.fluxo import *; import time
t=time.time(); por,M=elementos(sys.argv[1]); print([len(x) for x in por]); print([len(m) for m in M]); R=registro(sys.argv[1]); print(time.time()-t); print([ (round(r['y']), round(float(np.abs(np.concatenate([g[4].reshape(-1) for g in r['G'].values()])).max()),1)) for r in R])
