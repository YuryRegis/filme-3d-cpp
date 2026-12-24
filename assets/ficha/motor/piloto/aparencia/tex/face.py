"""Rosto vetorial articulavel sobre a textura da pele. Cada traco e um conjunto de numeros (curvas, elipses, cores), em px da ficha, preso a um vertice do rosto.
Chaves em phi (guinada vezes lado do olho): -87 perfil, -26 olho de perto, 0 frente, +26 olho de longe; entre elas os numeros interpolam: nada dissolve, nada e bitmap.
Expressao: abre_e/abre_d (0 fechado), sobr_int/sobr_ext (A), iris_u/iris_v, boca_abre, boca_larg, sorriso."""
from tex.camadas import *
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.optimize import least_squares
NEUTRO = dict(abre_e=1., abre_d=1., sobr_int=0., sobr_ext=0., iris_u=0., iris_v=0., boca_abre=0., boca_larg=1., sorriso=1.)
def cfg_rosto(nome): return config(nome)["tex"]["rosto"]
def ref(nome): return Gb.cameras(nome)["frente"]["escala_px"]              # px da ficha por altura de figura: unidade dos vetores do rosto
@functools.lru_cache(4)
def pele_v(nome): return np.where(modelo(nome)[6] == modelo(nome)[0].index(cfg_rosto(nome)["pele"]))[0]
@functools.lru_cache(4)
def ancoras(nome):
    """lugar de cada traco no corpo em repouso (x, y): da configuracao, ou calculado do palpite na vista de frente (media dos dois lados)."""
    R = cfg_rosto(nome)
    if "ancoras" in R: return {k: tuple(v) for k, v in R["ancoras"].items()}
    G = R["palpite"]; q = quadro(nome, "frente", 1); vi = pele_v(nome); V_ = modelo(nome)[1]; U = Nu.projeta(vertices(nome, 0.), 0., q["pitch"], q["escala"], q["cx"], q["cy"])[vi]; fr = U[:, 2] > np.median(U[:, 2])
    def rep(xy): d = np.linalg.norm(U[:, :2] - xy, axis=1) + ~fr * 1e3; o = np.argsort(d)[:8]; w = 1 / (d[o] + .3); return (w / w.sum()) @ V_[vi[o]]
    par = lambda D, f: [rep(f(v)) for k, v in D.items() if k.startswith("frente_")]; lado = lambda L: (float(np.mean([abs(p[0]) for p in L])), float(np.mean([p[1] for p in L])))
    return dict(olho=lado(par(G["olho"], lambda v: ((v[2] + v[3]) / 2, (v[4] + v[5]) / 2))), sobr=lado(par(G["sobr"], lambda v: np.mean(v[2], 0))), nariz=(0., float(np.mean([rep(G[n]["frente"])[1] for n in ("nariz1", "nariz2")]))), boca=(0., float(rep(np.mean(G["boca"]["frente"], 0))[1])))
import torch; torch.set_num_threads(4)
NC, NE = 6, 9                                                            # pontos do cilio e do contorno da abertura
N_OLHO = NC * 3 + NE * 2 + 8 + 6 + 3 + 3 + 3 + 12 + 5                      # cilio(x,y,larg) abertura(x,y) iris+pupila brilho2 cor-cilio esclera sombra-esclera degrade extras
def base_aberta(n, m):
    t = np.linspace(0, 1, n); return torch.tensor(np.stack([CubicSpline(t, e, bc_type="natural")(np.linspace(0, 1, m)) for e in np.eye(n)], 1), dtype=torch.float32)
def base_fechada(n, m):
    t = np.linspace(0, 1, n + 1); return torch.tensor(np.stack([CubicSpline(t, np.r_[e, e[0]], bc_type="periodic")(np.linspace(0, 1, m + 1)[:-1]) for e in np.eye(n)], 1), dtype=torch.float32)
BC, BE, BF = base_aberta(NC, 22), base_fechada(NE, 36), base_aberta(5, 20)
st = lambda d, m: torch.clamp(d / m + .5, 0, 1)
def pin(sub, a, c): return sub * (1 - a[..., None]) + c * a[..., None]
def seg(X, Y, A, B):
    d = B - A; l2 = (d ** 2).sum(-1) + 1e-6; px, py = X[..., None] - A[:, 0], Y[..., None] - A[:, 1]; t = torch.clamp((px * d[:, 0] + py * d[:, 1]) / l2, 0, 1); return torch.sqrt((px - t * d[:, 0]) ** 2 + (py - t * d[:, 1]) ** 2 + 1e-6), t
def traco_sd(X, Y, F_): r = F_[:, 2]; d, t = seg(X, Y, F_[:-1, :2], F_[1:, :2]); return (r[:-1] / 2 + t * (r[1:] - r[:-1]) / 2 - d).amax(-1)
def poli_sd(X, Y, Q):
    B = torch.roll(Q, -1, 0); d, _ = seg(X, Y, Q, B); y0, y1 = Q[:, 1], B[:, 1]; c = ((y0 <= Y[..., None]) != (y1 <= Y[..., None])) & (X[..., None] < (B[:, 0] - Q[:, 0]) * (Y[..., None] - y0) / (y1 - y0 + 1e-9) + Q[:, 0]); return torch.where(c.sum(-1) % 2 == 1, 1., -1.) * d.amin(-1)
def olho_t(p, X, Y, sub, m, ab=1., iu=0., iv=0., masc=1.):
    """tudo em px da ficha, X para fora do rosto, Y para baixo. Ordem: abertura (esclera), iris, pupila, brilhos, cilio."""
    i = 0
    def pega(n):
        nonlocal i; i += n; return p[i - n:i]
    ci, E = pega(NC * 3).reshape(NC, 3), pega(NE * 2).reshape(NE, 2); ix, iy, rx, ry, pux, puy, prx, pry = pega(8); h = pega(6); cl, es, so = pega(3), pega(3), pega(3); gr = pega(12).reshape(4, 3); anel, pa, ha, sh, ls = pega(5); C = BC @ ci; C = torch.cat([C[:, :2], torch.clamp(C[:, 2:], min=.05)], 1); Q = BE @ E
    if ab != 1:                                                           # palpebra: desce para a linha de baixo da abertura
        x0, x1 = Q[:, 0].min(), Q[:, 0].max(); yb = Q[:, 1].max(); f = lambda x: yb - .9 - 1.6 * (2 * (x - x0) / (x1 - x0) - 1) ** 2; g = lambda x, y: f(x) + (y - f(x)) * ab; Q = torch.stack([Q[:, 0], g(Q[:, 0], Q[:, 1])], 1); C = torch.stack([C[:, 0], g(C[:, 0], C[:, 1]), C[:, 2] * (.62 + .38 * min(ab, 1.))], 1)
    sdq = poli_sd(X, Y, Q); dentro = st(sdq, m) * masc * float(np.clip(ab * 6, 0, 1)); topo = Q[:, 1].min(); f = torch.clamp(1 - (Y - topo) / torch.clamp(sh, min=.4), 0, 1); sub = pin(sub, dentro, es * (1 - f[..., None]) + so * f[..., None])
    cx, cy = ix + iu * 1.6, iy + iv * 1.1; rx, ry = torch.clamp(rx, min=.3), torch.clamp(ry, min=.5); dx, dy = X - cx, Y - cy; r = torch.sqrt((dx / rx) ** 2 + (dy / ry) ** 2 + 1e-6); ir = st((1 - r) * torch.minimum(rx, ry), m) * dentro; v = torch.clamp((dy / ry * .5 + .5 - .08) / .86 * 3, 0, 2.999); k = v.long().clamp(0, 2); w = (v - k)[..., None]; col = gr[k] * (1 - w) + gr[k + 1] * w; a = st((r - .72) * torch.minimum(rx, ry), m * 1.6) * torch.clamp(anel, 0, 1); sub = pin(sub, ir, col * (1 - .8 * a[..., None]))
    el = lambda ax, ay, bx, by, s_: st((1 - torch.sqrt(((dx - ax) / torch.clamp(bx, min=.2)) ** 2 + ((dy - ay) / torch.clamp(by, min=.2)) ** 2 + 1e-6)) * torch.minimum(torch.clamp(bx, min=.2), torch.clamp(by, min=.2)), m); esc = torch.tensor([.03, .05, .045]); sub = pin(sub, ir * el(pux, puy, prx, pry, 0) * torch.clamp(pa, 0, 1), esc); sub = pin(sub, dentro * el(h[0], h[1], h[2], h[3], 0) * torch.clamp(ha, 0, 1), torch.tensor([.97, .96, .90]))
    sub = pin(sub, st(.38 - sdq.abs(), m) * torch.clamp(ls, 0, 1) * masc * (Y > cy), torch.tensor([.45, .27, .17])); return pin(sub, st(traco_sd(X, Y, C), m) * masc, cl)
def risco_t(p, X, Y, sub, m, masc=1.):
    F_ = BF @ p[:15].reshape(5, 3); F_ = torch.cat([F_[:, :2], torch.clamp(F_[:, 2:], min=.05)], 1); return pin(sub, st(traco_sd(X, Y, F_), m) * torch.clamp(p[15], 0, 1) * masc, torch.clamp(p[16:19], 0, 1))
_t = lambda a: torch.tensor(np.asarray(a, np.float32))
def _np(f):
    def g(p, X, Y, sub, m, *a, masc=None, **k):
        with torch.no_grad(): return f(_t(p), _t(X), _t(Y), _t(sub), float(m), *a, masc=_t(masc) if masc is not None else 1., **k).numpy()
    return g
olho, risco = _np(olho_t), _np(risco_t)
def fio(p, n=20): F_ = base_aberta(5, n).numpy() @ np.asarray(p[:15]).reshape(5, 3); F_[:, 2] = np.maximum(F_[:, 2], .05); return F_
# ---------- chaves e interpolacao
def ancora_xy(nome, yaw, esc, cx, cy, pitch, chave, sg=1):
    """ponto do rosto na tela: media ponderada de vertices da pele (anda com a cabeca e com a deformacao)."""
    P, V_, Fc, pf, D, K, pv = modelo(nome); vi = pele_v(nome); x, y = ancoras(nome)[chave]; q = V_[vi]; d = np.hypot(q[:, 0] - x * sg, q[:, 1] - y) + (q[:, 2] < np.median(q[:, 2])) * 9; o = np.argsort(d)[:12]; w = np.exp(-(d[o] / .004) ** 2); w /= w.sum()
    return (w @ Nu.projeta(vertices(nome, yaw)[vi[o]], yaw, Gb.cameras(nome)["frente"]["pitch"] if pitch is None else pitch, esc, cx, cy))[:2]
def interpola(K, phi):
    """K: {phi: vetor}; interpolacao monotona por componente."""
    x = np.array(sorted(K)); return PchipInterpolator(x, np.array([K[a] for a in x]))(np.clip(phi, x[0], x[-1])) if len(x) > 1 else np.asarray(K[x[0]])
def espelha_fio(p): q = np.array(p, float); r = q[:15].reshape(5, 3)[::-1].copy(); r[:, 0] *= -1; q[:15] = r.ravel(); return q
def pinta_rosto(nome, c, peca, yaw, E, exp=None, partes=("olho", "sobr", "nariz", "boca")):
    """c: imagem sRGB (H,W,3) a k px por px da ficha; E = enquadramento usado no raster."""
    R = dados_rosto(nome)
    if R is None: return c
    P = modelo(nome)[0]; e = {**NEUTRO, **(exp or {})}; y = norm180(yaw); RC = cfg_rosto(nome); k = E["escala"] / ref(nome); H, W = peca.shape; pele = P.index(RC["pele"]); onde = [pele] + [P.index(p) for p in RC["cobre"] if p in P]; m = max(1.15 / k, .28)
    def area(xy, rx, ry):
        x0, x1, y0, y1 = max(0, int(xy[0] - rx * k)), min(W, int(xy[0] + rx * k) + 1), max(0, int(xy[1] - ry * k)), min(H, int(xy[1] + ry * k) + 1)
        if x1 <= x0 or y1 <= y0: return None
        s = np.s_[y0:y1, x0:x1]; Y, X = np.mgrid[y0:y1, x0:x1]; return s, (X + .5 - xy[0]) / k, (Y + .5 - xy[1]) / k, np.isin(peca[s], onde)
    an = lambda ch, sg=1: ancora_xy(nome, yaw, E["escala"], E["cx"], E["cy"], E["pitch"], ch, sg)
    if abs(y) > 125: return c
    cm = Gb.cameras(nome); vira = np.array(RC["olho_vira"]) - max(0, abs(norm180(cm["perfil"]["yaw"])) + RC["olho_vira"][2]); longe = np.array(RC["olho_longe"]) + max(0, abs(norm180(cm["34frente"]["yaw"])) - RC["olho_longe"][0])          # o olho so comeca a estreitar DEPOIS da guinada que a ficha mostra
    for sg, l in ((-1, "e"), (1, "d")):
        phi = y * sg; esc = float(np.interp(phi, vira, [0, .5, 1])) if phi < 0 else float(np.interp(phi, longe, [1, .62, 0]))
        if esc < .05: continue
        if "olho" in partes and (A := area(an("olho", sg), 13, 11)): s, X, Y, M = A; c[s] = olho(interpola(R["olho_" + l], phi), X * sg / esc, Y, c[s], m, e["abre_" + l], float(e["iris_u"] * sg), float(-e["iris_v"]), masc=M)
        if "sobr" in partes and (A := area(an("sobr", sg), 19, 11)):
            s, X, Y, M = A; p = np.array(interpola(R["sobr_" + l], phi)); q = p[:15].reshape(5, 3); q[:, 1] -= np.linspace(e["sobr_int"], e["sobr_ext"], 5) * ref(nome); p[:15] = q.ravel(); c[s] = risco(p, X * sg / esc, Y, c[s], m, masc=M)
    f = float(1 - smooth(*RC["some"], abs(y)))
    if "nariz" in partes and (A := area(an("nariz"), 9, 8)):
        s, X, Y, M = A
        for n in ("nariz1", "nariz2"): p = np.array(interpola(R[n], y)); p[15] *= f; c[s] = risco(p, X, Y, c[s], m, masc=M & (peca[s] == pele))
    if "boca" in partes and f > .02 and (A := area(an("boca"), 19, 14)):
        st = lambda d, m: np.clip(d / m + .5, 0, 1); s, X, Y, M = A; M = peca[s] == pele; p = np.array(interpola(R["boca"], y)); q = p[:15].reshape(5, 3); mx, my = q[:, 0].mean(), q[:, 1].mean(); q[:, 0] = mx + (q[:, 0] - mx) * e["boca_larg"]; q[:, 1] = my + (q[:, 1] - my) * e["sorriso"]; p[:15] = q.ravel(); p[15] *= f; ab = e["boca_abre"]
        if ab > .02:
            F_ = fio(p, 32); t = np.linspace(-1, 1, 32); bx = F_[:, 0]; o = np.argsort(bx); u = np.clip((X - bx.min()) / max(np.ptp(bx), .3), 0, 1); top = np.interp(X, bx[o], F_[o, 1]); prof = 8.5 * ab * np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1)); lado = st(np.minimum(X - bx.min(), bx.max() - X), m); a = st(np.minimum(Y - top, top + prof - Y), m) * lado * M * f; pin = lambda a, cor: c[s] * (1 - a[..., None]) + np.array(cor) * a[..., None]
            c[s] = pin(a, [.50, .13, .11]); lr = np.hypot((X - mx) / (np.ptp(bx) * .36 + .1), (Y - my - 8.5 * ab) / (4.2 * ab + .1)); c[s] = pin(a * st((1 - lr) * 3, m), [.86, .43, .37]); c[s] = pin(a * st(top + min(1.5, 2.4 * ab) - Y, m) * (ab > .2), [.97, .93, .87]); c[s] = pin(st(.42 - np.abs(Y - top - prof), m) * lado * M * f * p[15], np.clip(p[16:19], 0, 1))
        c[s] = risco(p, X, Y, c[s], m, masc=M)
    return c
@functools.lru_cache(2)
def dados_rosto(nome):
    f = AQ / "tex" / "dados" / f"rosto_{nome}{TAG}.json"
    if not f.exists(): return None
    J = json.load(open(f)); conv = lambda d: {float(k): np.array(v) for k, v in d.items()}; R = {}; Y = J["yaw"]; a, b = norm180(Y["34frente"]), norm180(Y["perfil"]); O = J["olho"]; S = J["sobr"]
    # phi = guinada x lado do olho: serve para ficha com o 3/4 virado para qualquer lado
    for l in "ed": R["olho_" + l] = {-abs(b): np.array(O["perfil"]), -a: np.array(O["34frente_e"]), 0.: np.array(O["frente_" + l]), a: np.array(O["34frente_d"])}; R["sobr_" + l] = {-abs(b): np.array(S["perfil"]), -a: np.array(S["34frente_e"]), 0.: np.array(S["frente_" + l]), a: np.array(S["34frente_d"])}
    for n in ("nariz1", "nariz2", "boca"):
        q = {0.: np.array(J[n]["frente"]), a: np.array(J[n]["34frente"]), b: np.array(J[n]["perfil"])}; q[-a], q[-b] = espelha_fio(q[a]), espelha_fio(q[b]); R[n] = q
    if J.get("nariz_troca", True):                                    # no lado espelhado os dois pontos do nariz trocam de papel
        for s_ in (-a, -b): R["nariz1"][s_], R["nariz2"][s_] = R["nariz2"][s_], R["nariz1"][s_]
    ex = {"frente": (0.,), "34frente": (a, -a), "perfil": (b, -b)}.get(os.environ.get("FORA", ""), ())
    for q in R.values():
        for f_ in ex: q.pop(f_, None)
    return R
def mascara_tracos(nome, v, forma, Z=4, folga=1.):
    """onde a ficha tem traco movel do rosto (mais uma folga, em px da ficha)."""
    J = json.load(open(AQ / "tex" / "dados" / f"rosto_{nome}{TAG}.json")); m = np.zeros(forma, bool); q = quadro(nome, v, Z); k = q["escala"] / ref(nome); yaw = Gb.cameras(nome)[v]["yaw"]
    def em(chave, sg, sdf, rx, ry):
        a = ancora_xy(nome, yaw, q["escala"], q["cx"], q["cy"], q["pitch"], chave, sg); x0, x1, y0, y1 = max(0, int(a[0] - rx * k)), min(forma[1], int(a[0] + rx * k)), max(0, int(a[1] - ry * k)), min(forma[0], int(a[1] + ry * k)); Y, X = np.mgrid[y0:y1, x0:x1]
        with torch.no_grad(): m[y0:y1, x0:x1] |= sdf(_t((X + .5 - a[0]) / k * sg), _t((Y + .5 - a[1]) / k)).numpy() > -folga
    if v not in ("frente", "34frente", "perfil"): return m
    jan = lambda p, a: max(a, float(np.abs(np.array(p[:15]).reshape(5, 3)[:, 0]).max()) + 3)          # janela do tamanho do traco
    for n, p in J["olho"].items():
        if n.startswith("perfil" if v == "perfil" else v + "_"): p = _t(p); C = BC @ p[:18].reshape(NC, 3); Q = BE @ p[18:36].reshape(NE, 2); em("olho", 1 if n.endswith("_d") else -1, lambda X, Y: torch.maximum(poli_sd(X, Y, Q), traco_sd(X, Y, C)), 13, 11)
    fi = lambda p: (lambda X, Y: traco_sd(X, Y, BF @ _t(p)[:15].reshape(5, 3)))
    for n, p in J["sobr"].items():
        if n.startswith("perfil" if v == "perfil" else v + "_"): em("sobr", 1 if n.endswith("_d") else -1, fi(p), jan(p, 15), 10)
    for c, a in (("boca", "boca"), ("nariz1", "nariz"), ("nariz2", "nariz")):
        if J[c][v][15] > .02: em(a, 1, fi(J[c][v]), jan(J[c][v], 13), 9)
    return m
