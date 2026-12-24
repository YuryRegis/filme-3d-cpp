"""Malha + cartas. A carta (UV) de cada chave e a projecao da superficie DEFORMADA na camera daquela chave: cada peca tem uma camada de textura por chave.
Chaves do lado nunca desenhado (guinada negativa) = as mesmas camadas espelhadas, com as pecas _e/_d trocadas."""
import os, sys, functools; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); from base import *
sys.path.insert(0, str(GEO)); import gbuffer as Gb, nucleo as Nu
MALHA = os.environ.get("MALHA", "")                                   # pasta congelada (congelado/v2308); vazio = publicacao atual
TAG = "_" + Path(MALHA).name if MALHA else ""                       # dados ajustados pertencem a uma malha
class _Base:
    def __init__(s, p): s.p = Path(p)
    def __truediv__(s, x): return s.p / x
if MALHA: Gb.AQ = Path(MALHA).resolve()
if MALHA and (Path(MALHA) / "config").exists():                        # rotulos da ficha congelados junto com a malha (a geometria edita os vivos em paralelo)
    import rotulos as _R; _R.AQ = Path(MALHA).resolve()
FORA = os.environ.get("FORA", "")                                     # prova deixa-uma-fora: vista escondida do metodo
RV = [v for v in ("frente", "34frente", "perfil", "34costas", "costas") if v != FORA]; F = 14
troca = lambda p: p[:-2] + ("_d" if p.endswith("_e") else "_e") if p[-2:] in ("_e", "_d") else p
@functools.lru_cache(8)
def rotulos_id(nome):
    """bytes dos rotulos da ficha: entram na chave do cache e do registro (mudou o rotulo, refaz)."""
    import hashlib, rotulos as R; d = R.AQ / "config"; c = json.loads((d / f"{nome}.json").read_text()); return hashlib.md5(b"".join((d / x).read_bytes() for x in [f"{nome}.json"] + [c[k] for k in ("mapa", "regioes_arquivo") if k in c])).hexdigest()
TETO, FOLGA, LIVRE = 8e9, 6e9, 25e9
def poda(d):
    """teto do cache: passou de TETO apaga os mais antigos ate FOLGA. Devolve False se o disco tem menos de LIVRE bytes (entao nao grava)."""
    import shutil, time
    A = []
    for e in os.scandir(d):
        try: s = e.stat(); A.append((s.st_mtime, s.st_size, e.path))
        except FileNotFoundError: pass
    t = sum(a[1] for a in A); livre = shutil.disk_usage(d).free; alvo = 0 if livre < LIVRE else FOLGA
    if t > TETO or livre < LIVRE:
        for m, s, p in sorted(A):
            if t <= alvo: break
            if not p.endswith(".pkl") and time.time() - m < 600: continue
            try: os.remove(p); t -= s
            except FileNotFoundError: pass
    return shutil.disk_usage(d).free >= LIVRE
def id_oculos(nome):
    """codigo e mascara dos oculos, so para quem usa a opcao."""
    oc = config(nome).get("tex", {}).get("oculos")
    if not oc: return b""
    from tex.oculos import arq_mascara; return (AQ / "tex" / "oculos.py").read_bytes() + arq_mascara(nome).read_bytes()
def disco(f):
    """guarda o resultado em tmp/cache; a chave inclui malha, configuracao, rosto ajustado e o proprio codigo."""
    import hashlib, pickle
    @functools.wraps(f)
    def g(nome, *a, **k):
        d = Gb.AQ / "saida" / nome / "malhas.npz"; r = AQ / "tex" / "dados" / f"rosto_{nome}{TAG}.json"; cod = b"".join((AQ / "tex" / f"{x}.py").read_bytes() for x in ("malha", "ficha", "camadas", "flores", "contorno", "face")) + id_oculos(nome); m = hashlib.md5(cod + repr((f.__name__, nome, a, sorted(k.items()), FORA, str(d), d.stat().st_size, d.stat().st_mtime_ns)).encode() + json.dumps(config(nome), sort_keys=True).encode() + rotulos_id(nome).encode() + (r.read_bytes() if r.exists() else b"")).hexdigest()[:16]; c = AQ / "tmp" / "cache" / f"{f.__name__}_{nome}_{m}.pkl"
        try:
            with open(c, "rb") as h: return pickle.load(h)
        except FileNotFoundError: pass
        o = f(nome, *a, **k); c.parent.mkdir(parents=True, exist_ok=True)
        if poda(c.parent):
            t = c.with_suffix(f".{os.getpid()}")
            with open(t, "wb") as h: pickle.dump(o, h, protocol=5)
            os.replace(t, c)
        return o
    return g
@functools.lru_cache(2)
def modelo(nome):
    P, V_, Fc, pf, D, K = Gb.modelo(nome); pv = np.zeros(len(V_), int); pv[Fc.ravel()] = np.repeat(pf, 3); oc = config(nome).get("tex", {}).get("oculos")
    if oc and oc["peca"] in P:                                             # armacao: desenhada a parte (tex/oculos.py); para todo o resto ela nao existe
        i = P.index(oc["peca"]); assert i == len(P) - 1, "a peca dos oculos tem de ser a ultima"; Fc = Fc[pf != i]; pf = pf[pf != i]; pv[pv == i] = -1; P = P[:-1]
    return P, V_, Fc, pf, D, K, pv
def norm180(y): return (y + 180) % 360 - 180
@functools.lru_cache(2)
def chaves(nome):
    """[(rotulo, guinada, vista da ficha, espelhada)] em ordem de guinada."""
    c = Gb.cameras(nome); K = [(v, c[v]["yaw"], v, False) for v in RV] + [("-" + v, -c[v]["yaw"], v, True) for v in ("34frente", "perfil", "34costas") if v in RV]
    return sorted(K, key=lambda k: norm180(k[1]) if k[0] != "costas" else 180)
def vertices(nome, yaw, deformado=True): return Gb.vertices(nome, yaw, deformado)
def normais(nome, X):
    P, V_, Fc, pf, *_ = modelo(nome); N = np.zeros_like(X)
    for i in range(len(P)): N += Nu.normais(X, Fc[pf == i])
    return N
def bruto(nome, yaw, escala, W, H, cx, cy, pitch=None, deformado=True, limpa_px=0.):
    """raster com triangulo+baricentricas por pixel; limpa_px tira lascas entre pecas."""
    P, V_, Fc, pf, *_ = modelo(nome); pitch = Gb.cameras(nome)["frente"]["pitch"] if pitch is None else pitch; X = vertices(nome, yaw, deformado); t, b, d = Nu.raster(Nu.projeta(X, yaw, pitch, escala, cx, cy), Fc, W, H); ok = t >= 0; peca = np.where(ok, pf[t], -1)
    yy, xx = np.mgrid[:H, :W]; bu = config(nome).get("tex", {}).get("buraco_px2")
    if bu and limpa_px > 0:                                                # furo minusculo cercado de figura (entre mao e casaco): herda a superficie vizinha
        fe = nd.binary_closing(np.pad(ok, 9), structure=nd.generate_binary_structure(2, 1), iterations=max(1, int(1.6 * limpa_px)))[9:-9, 9:-9]; l, n = nd.label(~fe & ~ok); s = np.bincount(l.ravel()); z = (s[l] < bu * (escala / 300) ** 2) & (l > 0)
        if z.any(): ix = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True); t, b, d, peca = t.copy(), b.copy(), d.copy(), peca.copy(); a = (ix[0][z], ix[1][z]); t[z], b[z], d[z], peca[z] = t[a], b[a], d[a], peca[a]; ok = t >= 0
    if limpa_px > 0:
        g = limpa(dict(peca=peca, profundidade=np.where(ok, d / escala, -9.).astype(np.float32), normal=np.zeros((H, W, 1), np.float32), pos=np.dstack([yy, xx]).astype(np.float32)), limpa_px); peca = g["peca"]; q = g["pos"].astype(int); ok = peca >= 0; t = t[q[..., 0], q[..., 1]]; b = b[q[..., 0], q[..., 1]]; prof = g["profundidade"]
    else: prof = np.where(ok, d / escala, -9.)
    return dict(peca=peca, tri=np.where(ok, t, 0), bar=b, Z=prof, ok=ok, X=X, pitch=pitch)
def interp(nome, g, A, m=None):
    """atributo por vertice -> por pixel (na mascara m)."""
    Fc = modelo(nome)[2]; m = g["ok"] if m is None else m; f = Fc[g["tri"][m]]; return np.einsum("nk,nkc->nc", g["bar"][m], A[f].reshape(len(f), 3, -1))
def quadro(nome, v, Z):
    c = Gb.cameras(nome)[v]; return dict(escala=c["escala_px"] * Z, W=(c["largura"] + 2 * F) * Z, H=(c["altura"] + 2 * F) * Z, cx=(c["cx"] + F) * Z, cy=(c["cy"] + F) * Z, pitch=c["pitch"])
@functools.lru_cache(2)
@disco
def cartas(nome, Z=4):
    """por vertice: xy na carta de cada chave (px da ficha ampliada Z) e frontalidade visivel (0 = escondido)."""
    P, V_, Fc, pf, D, K, pv = modelo(nome); XY, W = [], []
    for r, y, v, esp in chaves(nome):
        q = quadro(nome, v, Z); X = vertices(nome, y); U = Nu.projeta(X, y, q["pitch"], q["escala"], q["cx"], q["cy"]); t, b, d = Nu.raster(U, Fc, q["W"] if not esp else int(2 * q["cx"] + 8), q["H"]); n = normais(nome, X); n = n / (np.linalg.norm(n, axis=1)[:, None] + 1e-9) @ np.asarray(Nu.base_camera(y, q["pitch"])).T[:, 2]
        x, yy = np.round(U[:, 0]).astype(int), np.round(U[:, 1]).astype(int); H_, W_ = d.shape; vis = np.zeros(len(U), bool); d = np.where(t >= 0, d, -1e9)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1): vis |= U[:, 2] >= d[np.clip(yy + dy, 0, H_ - 1), np.clip(x + dx, 0, W_ - 1)] - .006 * q["escala"]
        w = np.clip(n, 0, 1) * vis; xy = U[:, :2].copy()
        if esp: xy[:, 0] = 2 * q["cx"] - xy[:, 0]                      # cai sobre a ficha original, camada da peca trocada
        XY.append(xy); W.append(suaviza_vert(Fc, w, len(V_)))
    return np.stack(XY, 1).astype(np.float32), np.stack(W, 1).astype(np.float32)
def suaviza_vert(Fc, w, n, it=3):
    i = np.r_[Fc[:, 0], Fc[:, 1], Fc[:, 2]]; j = np.r_[Fc[:, 1], Fc[:, 2], Fc[:, 0]]; g = np.bincount(i, minlength=n) + np.bincount(j, minlength=n) + 1.
    for _ in range(it): w = (w + np.bincount(i, w[j], n) + np.bincount(j, w[i], n)) / g
    return w

@functools.lru_cache(2)
@disco
def dona(nome, Z=4, it=40):
    """frontalidade alisada em area larga, so onde a chave ve: a divisa entre desenhos vira uma frente limpa, sem ilhas."""
    Fc = modelo(nome)[2]; W = cartas(nome, Z)[1]; return np.stack([suaviza_vert(Fc, W[:, k], len(W), it) * smooth(0, .1, W[:, k]) for k in range(W.shape[1])], 1).astype(np.float32)
