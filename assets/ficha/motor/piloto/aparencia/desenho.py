"""Desenho unico por peca, preso ao repouso. manchas = poligonos na carta (u,v) da peca; tracos = polilinhas 3D na superficie; decalques = flores."""
from base import *
from PIL import Image, ImageDraw
RES = .0007                                                       # celula da carta, em A (0,2 px da ficha)
class Desenho:
    def __init__(s, cfg, arq): s.cfg = cfg; s.d = json.load(open(arq)) if Path(arq).exists() else dict(manchas=[], tracos=[], decalques=[]); s.gr = {}; s._t = {}
    def grade(s, peca, classe, fonte="manchas"):
        ch_ = (peca, classe, fonte)
        if ch_ in s.gr: return s.gr[ch_]
        c = s.cfg["cartas"][peca]; per = 2 * np.pi * c["r"] if c["tipo"] == "cil" else None; u0, u1, v0, v1 = [-per / 2, per / 2, *c["v"]] if per else c["cx"]; W, H = int(round((u1 - u0) / RES)), int(round((v1 - v0) / RES)); im = Image.new("L", (W, H)); dr = ImageDraw.Draw(im)
        for m in s.d[fonte]:
            if m["peca"] == peca and m["classe"] == classe:
                q = (np.array(m["pol"]) - [u0, v0]) / [(u1 - u0) / W, (v1 - v0) / H] - .5; dr.polygon([tuple(p) for p in q], fill=0 if m.get("furo") else 255)
        g = nd.gaussian_filter(np.asarray(im).astype(np.float32) / 255, 1.2, mode=("nearest", "wrap") if per else "nearest"); s.gr[ch_] = (g, u0, v0, (u1 - u0) / W, (v1 - v0) / H, bool(per)); return s.gr[ch_]
    def repinta(s, T):
        """fronteira desenhada entre pecas coladas (franja no rosto, sapato na meia...): a superficie de p passa a valer como peca q onde o desenho diz."""
        J = T.peca.copy(); T.peca0 = T.peca; [T.afim(p) for p in ("pele_cabeca",) if T.m(p).sum() > 50]
        for p, cl in dict.fromkeys((m["peca"], m["classe"]) for m in s.d.get("repinta", [])):
            y, x = np.where(T.peca == T.id(p))
            if len(y): q = s.dentro(p, cl, T.P[y, x], "repinta"); J[y[q], x[q]] = T.id(cl)
        T.peca = J; T._kd = {}
    def dentro(s, p, cl, P, fonte="manchas"):
        g, u0, v0, du, dv, per = s.grade(p, cl, fonte); uv = carta(s.cfg["cartas"][p], P); a = (uv[:, 0] - u0) / du - .5; b = (uv[:, 1] - v0) / dv - .5
        if per: g = np.pad(g, ((0, 0), (2, 2)), mode="wrap"); a = a + 2
        return nd.map_coordinates(g, [b, a], order=1, mode="nearest") > .5
    def manchas(s, T):
        out = {}
        for p, cl in dict.fromkeys((m["peca"], m["classe"]) for m in s.d["manchas"]):
            y, x = np.where(T.m(p))
            if not len(y): continue
            q = s.dentro(p, cl, T.P[y, x]); out.setdefault(cl, np.zeros(T.fig.shape, bool))[y[q], x[q]] = True
        return out
    def tracos(s, T):
        t = Tinta(); f = s.cfg["linhas"]["fator_desenho"]
        for p in dict.fromkeys(q["peca"] for q in s.d["tracos"]):
            Q = [q for q in s.d["tracos"] if q["peca"] == p]; xy, vis = T.projeta(p, np.concatenate([q["pts"] for q in Q])); i = 0
            for q in Q:
                n = len(q["pts"]); a, v = xy[i:i + n], vis[i:i + n]; i += n
                if v.sum() < 2: continue
                b = np.where(np.diff(np.r_[False, v, False].astype(int)))[0]                        # trechos visiveis
                for l, r in zip(b[::2], b[1::2]):
                    if r - l > 1 and np.hypot(*np.diff(a[l:r], axis=0).T).max() < 12 * T.k: al = np.array(q["alfa"] if isinstance(q["alfa"], list) else [q["alfa"]] * n)[l:r]; t.linha(a[l:r], q["larg"], al * f, None, 2.5, T.k, .6, peca=T.id(p))
        return t
    def decalques(s, T, lin, som, M, nomes, mult):
        D = s.d["decalques"]
        for p in dict.fromkeys(q["peca"] for q in D):
            y, x = np.where(T.m(p) & np.isin(M, [nomes.index(n) for n in s.cfg["estampa"]["sobre"]]))
            if not len(y): continue
            P = T.P[y, x]; t = cKDTree(P)
            for q in D:
                if q["peca"] != p: continue
                c = np.array(q["c"]); R = q["tam"]; i = np.array(t.query_ball_point(c, 2.6 * R), int)
                if len(i) < 3: continue
                n = np.array(q["n"]); ey = np.array([0, 1., 0]); ey = ey - n * (ey @ n); ey /= np.linalg.norm(ey); ex = np.cross(ey, n); d = P[i] - c; a, b = d @ ex, d @ ey; a, b = a * np.cos(q["ang"]) + b * np.sin(q["ang"]), -a * np.sin(q["ang"]) + b * np.cos(q["ang"]); r = np.hypot(a, b) / R; th = np.arctan2(b, a); e = s.cfg["estampa"]
                sh = np.where(som[y[i], x[i]][:, None], mult[y[i], x[i]], 1.)
                def po(m, cor): lin[y[i[m]], x[i[m]]] = s2l(hx(cor)) * sh[m]
                if q.get("folha", 1): po((np.abs(a / R + .10 * (b / R + 1)) < e["haste"]) & (b < 0) & (b > -1.75 * R), e["folha"]); po(np.hypot((b / R + 1.3) / .22, (a / R - .42) / .42) < 1, e["folha"]); po(np.hypot((b / R + 1.1) / .20, (a / R + .42) / .38) < 1, e["folha"])
                pt = r < (.70 + .30 * np.abs(np.cos(2.5 * (th - np.pi / 2)))); po(pt, q["cor"]); po(pt & (np.abs(np.cos(2.5 * (th - np.pi / 2))) < e["vinco"]) & (r > .3), q.get("cor2", q["cor"])); po(r < .22, q.get("miolo", e["miolo"]))
        return lin
