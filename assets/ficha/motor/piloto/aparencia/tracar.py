"""Extrai da prancha UM desenho vetorial por peca (poligonos de tom, tracos internos, flores), guardado na posicao de repouso do corpo.
Nada de pixel vai para o arquivo: so contornos simplificados, eixos de linha e centros/tamanho/cor de flor. Cada lugar da superficie vem de UMA vista,
a que o ve mais de frente (dona); o resultado vale para todos os angulos. uso: tracar.py girl"""
from base import *
from PIL import Image
from skimage.color import rgb2lab
from skimage.morphology import skeletonize
from skimage.measure import find_contours, approximate_polygon
import renderizar as Rz
sys.path.insert(0, str(GEO))
Z = 4; PAN = RAIZ / "fundacao/pranchas"
def ficha4(nome, v, F=14):
    """recorte da prancha com folga F, ampliado Z vezes (bicubico), e alfa."""
    im = Image.open(PAN / f"{nome}RefAnime.png").convert("RGB"); b = json.load(open(RAIZ / "fundacao/vistas" / nome / "info.json"))["vistas"][v]["bbox"]; c = im.crop((b[0] - F, b[1] - F, b[2] + F, b[3] + F)); a = Image.open(RAIZ / "fundacao/vistas" / nome / f"{v}.png").split()[3]; A = Image.new("L", c.size); A.paste(a, (F, F))
    return np.asarray(c.resize((c.width * Z, c.height * Z), Image.BICUBIC)) / 255., np.asarray(A.resize((A.width * Z, A.height * Z), Image.BICUBIC)) > 127
def borda_fina(T, rgb, nome):
    """fronteira rosto/cabelo da ficha refeita por luminosidade em 4x (o mapa de rotulos e de 1 px); a sobrancelha solta volta para o rosto."""
    cfg = config(nome)
    for p, q, lim in cfg["tracado"].get("borda_fina", []):
        a, b = T.ficha == T.id(p), T.ficha == T.id(q); u = a | b; L = rgb2lab(rgb)[..., 0]; perto = u & (nd.distance_transform_edt(~a) < 3 * Z) & (nd.distance_transform_edt(~b) < 3 * Z); f = np.where(L > lim, T.id(p), T.id(q)); T.ficha[perto] = f[perto]
        if abs(T.yaw) < 100 and p == "pele_cabeca" and T.m(p).sum() > 50:
            import rosto as Ro; T.g["frente_rosto"] = Rz.frente_rosto(nome, False); t = Tinta()
            for sg in (-1, 1):
                B = cfg["rosto"]["sobrancelha"]; xy = T.proj_afim(p, Ro.ancora(T, np.array(B["pts"]) * [sg, 1], cfg)); t.linha(Ro.curva_suave(xy), 4.2, 1., None, 0, Z, 1)
            c, _ = t.cobre(T); hair = T.ficha == T.id(q); fino = hair & ~nd.binary_opening(hair, structure=np.ones((3, 3)), iterations=int(1.4 * Z)); T.ficha[(c > .5) & fino] = T.id(p)
def alinha(nome, v, F=14, deformado=True):
    """G-buffer da vista, no quadro da ficha ampliada."""
    c = camera(nome, v); g = Rz.gbuffer(nome, c["yaw"], c.get("pitch", 0), c["escala_px"] * Z, deformado); rgb, A = ficha4(nome, v, F); H, W = A.shape; ox, oy = g["cx"], g["cy"]; dx, dy = int(round((c["cx"] + F) * Z - ox)), int(round((c["cy"] + F) * Z - oy)); o = {}
    for k in ("peca", "profundidade", "normal", "pos"):
        a = np.asarray(g[k]); r = np.full((H, W) + a.shape[2:], -1 if k == "peca" else -9. if k == "profundidade" else 0., a.dtype); y0, y1, x0, x1 = max(0, dy), min(H, dy + a.shape[0]), max(0, dx), min(W, dx + a.shape[1]); r[y0:y1, x0:x1] = a[y0 - dy:y1 - dy, x0 - dx:x1 - dx]; o[k] = r
    o["pecas"] = g["pecas"]; o = limpa(o, config(nome)["limpa_px"] * Z); Lr, nr = rotulo4(nome, v, F); T = Tela(o, c["escala_px"] / 300 * Z, c["yaw"]); mapa = np.array([T.id(p) for p in nr] + [-1]); same = mapa[Lr] == T.peca
    for b in nome and config(nome)["tracado"].get("mesma_ficha", []): same |= T.m(b[0]) & (mapa[Lr] == T.id(b[1]))
    T.ficha = np.where(A, mapa[Lr], -1); borda_fina(T, rgb, nome); T.lido = (T.ficha == T.peca) & A; return T, rgb, A
def tons(cfg, p): return cfg["tracado"].get("tons_peca", {}).get(p) or cfg["tracado"]["tons"].get(cfg["pecas"].get(p, cfg["pecas"]["_"]), {})
def rotulo4(nome, v, F=14):
    """mapa de pecas da ficha (feito pela geometria), ampliado: so se le a ficha onde ela mostra a mesma peca que o modelo."""
    import rotulos as Rot; cg = Rot.config(nome); L, M = Rot.alvo(cg, v); L = np.pad(L, F, constant_values=-1); n = cg["pecas_lista"]; best = np.full((L.shape[0] * Z, L.shape[1] * Z), -1., np.float32); out = np.full(best.shape, -1)
    for i in np.unique(L): u = nd.gaussian_filter(np.kron((L == i).astype(np.float32), np.ones((Z, Z), np.float32)), .5 * Z); w = u > best; best[w] = u[w]; out[w] = i
    return out, n
def classes(T, rgb, A, cfg):
    """rotulo de tom por pixel e crista de linha."""
    lab = rgb2lab(rgb); L = lab[..., 0]; yy, xx = np.ogrid[-9:10, -9:10]; bh = nd.grey_closing(nd.gaussian_filter(L, 1.2), footprint=xx ** 2 + yy ** 2 <= 81) - nd.gaussian_filter(L, 1.2); mats = cfg["materiais"]; mp = cfg["pecas"]; out = np.full(A.shape, "", "U16"); lin = bh > 7
    for i, p in enumerate(T.pecas):
        m = (T.peca == i) & T.lido
        if m.sum() < 60: continue
        mt = mp.get(p, mp["_"]); T_ = tons(cfg, p)
        if not T_: continue
        nm = list(T_); d = np.stack([np.min([np.sqrt((((lab[m] - rgb2lab(hx(c)[None, None])[0, 0]) ** 2) * [.7, 1.2, 1.2]).sum(-1)) for c in T_[n]], 0) for n in nm]); k = np.full(A.shape, -1); k[m] = d.argmin(0); 
        dn = nd.distance_transform_edt(T.ficha == T.id(p)); mt_ = nd.maximum_filter(dn, 13); m1 = m & ((dn > 3.5) | (mt_ <= 3.5))            # a borda da peca na ficha mistura duas cores: vale o tom de dentro
        ok = m1 & ~(lin & ~np.isin(k, [nm.index(n) for n in nm if n in cfg["tracado"]["sem_linha_em"]])); 
        if not ok.any(): continue
        ix = nd.distance_transform_edt(~ok, return_indices=True)[1]; k = k[ix[0], ix[1]]; pr = np.stack([nd.gaussian_filter(((k == j) & m).astype(np.float32), 1.3) for j in range(len(nm))]); k = pr.argmax(0); out[m] = np.array(nm)[k[m]]
    return out, bh, lab
def aplica(q, D0, cfg):
    import desenho as De; T = q[0]; d = De.Desenho(cfg, "/nao/existe"); d.d["repinta"] = D0; d.repinta(T); T.lido = (T.ficha == T.peca) & (T.peca >= 0) & q[2]; return q
def fronteiras(nome, cfg):
    """poligonos 'esta superficie de p mostra a peca q', um so conjunto, com a mesma regra de dona."""
    W = {v: alinha(nome, v)[0] for v in V}; R = .0011; out = []; por = {}
    for p, q in cfg["tracado"].get("repinta", []): por.setdefault(p, []).append(q)
    for p, qs in por.items():
        if p not in W["frente"].pecas: continue
        c = cfg["cartas"][p]; per = 2 * np.pi * c["r"] if c["tipo"] == "cil" else None; u0, u1, v0, v1 = [-per / 2, per / 2, *c["v"]] if per else c["cx"]; NW, NH = int((u1 - u0) / R), int((v1 - v0) / R); md = ("nearest", "wrap") if per else "nearest"; S = []; K = []
        for v in V:
            T = W[v]; m = T.m(p) & np.isin(T.ficha, [T.id(p)] + [T.id(q) for q in qs]); a = nd.binary_erosion(T.fig & (T.ficha >= 0), iterations=3); m &= a & (T.N[..., 2] > cfg["tracado"].get("repinta_nz", .5)); w0 = np.zeros((NH, NW)); h = np.zeros((len(qs) + 1, NH, NW), np.float32)
            if m.sum() > 40:
                uv = carta(c, T.P[m]); a = np.clip(((uv[:, 0] - u0) / R).astype(int), 0, NW - 1); b = np.clip(((uv[:, 1] - v0) / R).astype(int), 0, NH - 1); np.maximum.at(w0, (b, a), np.clip(T.N[m][:, 2], .02, 1) ** 2 * cfg["tracado"].get("repinta_peso", {}).get(p, {}).get(v, 1.)); ci = np.select([T.ficha[m] == T.id(q) for q in qs], range(1, len(qs) + 1), 0); np.add.at(h, (ci, b, a), 1.); n = nd.gaussian_filter((w0 > 0).astype(float), 1.5, mode=md); w0 = np.where(n > .15, nd.maximum_filter(w0, 5, mode=md), 0); h = np.stack([nd.gaussian_filter(x, 1., mode=md) for x in h])
            S.append(nd.gaussian_filter(w0, 4, mode=md) * (w0 > 0)); K.append(h)
        S = np.array(S); dono = np.where(S.max(0) > .004, S.argmax(0), -1); cl = sum(np.where(dono[None] == i, K[i] / (K[i].sum(0) + 1e-6), 0) for i in range(5)).argmax(0)
        for j, q in enumerate(qs, 1): out += contornos(cl == j, p, q, R, u0, v0, cfg["tracado"]["repinta_area_px"], md)
    return out
def contornos(m, p, classe, R, u0, v0, amin, md):
    f = nd.gaussian_filter(m.astype(float), .8, mode=md); l, n = nd.label(f > .5); sz = nd.sum(f > .5, l, range(n + 1)); f = np.where(np.isin(l, np.where(sz * R * R * 90000 < amin)[0]) & (l > 0), 0, f); o = []
    for q in sorted(find_contours(np.pad(f, 1), .5), key=lambda q: -abs(area(q))):
        q = approximate_polygon(q, .45) - 1
        if len(q) > 3: o.append(dict(peca=p, classe=classe, furo=bool(area(q) * SENT < 0), pol=np.round(np.c_[(q[:, 1] + .5) * R + u0, (q[:, 0] + .5) * R + v0], 5).tolist()))
    return o
def tracar(nome, cfg=None, grava=True):
    cfg = cfg or config(nome); D0 = fronteiras(nome, cfg); tr = cfg["tracado"]; R = .0011; D = dict(manchas=[], tracos=[], decalques=[]); W_ = {v: (*(q := aplica(alinha(nome, v), D0, cfg)), *classes(*q, cfg)) for v in V}; D["repinta"] = D0
    import pintar as Pt
    for v in V: T, cl = W_[v][0], W_[v][3]; cl[nd.binary_dilation(Pt.projetada(T, cfg), iterations=4) & (cl == "sombra")] = "base"      # sombra que a regra ja projeta nao entra no desenho
    for v in V:                                                     # folha so existe junto de flor; longe dela e dobra
        cl = W_[v][3]; fl = np.char.startswith(cl.astype(str), "flor_"); fo = cl == "folha"
        if fl.any() and fo.any(): l, n = nd.label(nd.binary_opening(fl, iterations=2)); g = nd.sum(fl, l, range(n + 1)) >= 3 * Z * Z; g[0] = False; perto = nd.distance_transform_edt(~g[l]) < tr["folha_perto_px"] * Z; cl[fo & ~perto] = "sombra"; pecas = next(iter(W_.values()))[0].pecas; donos = {}
    for p in pecas:
        if p not in cfg["cartas"]: continue
        c = cfg["cartas"][p]; per = 2 * np.pi * c["r"] if c["tipo"] == "cil" else None; u0, u1, v0, v1 = [-per / 2, per / 2, *c["v"]] if per else c["cx"]; NW, NH = int((u1 - u0) / R), int((v1 - v0) / R); S = []; K = []; nomes = [""] + list(tons(cfg, p)); md = ("nearest", "wrap") if per else "nearest"
        for v in V:
            T, rgb, A, cl, bh, lab = W_[v]; m = T.m(p) & T.lido; dentro = nd.distance_transform_edt(np.pad(T.m(p), 1))[1:-1, 1:-1]; m &= dentro > 1
            q = np.zeros((NH, NW)); h = np.zeros((len(nomes), NH, NW), np.float32)
            if m.sum() > 60:
                uv = carta(c, T.P[m]); a = np.clip(((uv[:, 0] - u0) / R).astype(int), 0, NW - 1); b = np.clip(((uv[:, 1] - v0) / R).astype(int), 0, NH - 1); w = np.clip(T.N[m][:, 2], .02, 1) ** 2 * np.clip(dentro[m] / 10, .1, 1) * tr["peso_vista"].get(v, 1.); np.maximum.at(q, (b, a), w); ci = np.array([nomes.index(x) if x in nomes else 0 for x in cl[m]]); np.add.at(h, (ci, b, a), 1.)
                n = nd.gaussian_filter((q > 0).astype(float), 1.5, mode=md); q = np.where(n > .15, nd.maximum_filter(q, 5, mode=md), 0); h = np.stack([nd.gaussian_filter(x, 1.0, mode=md) for x in h])
            S.append(nd.gaussian_filter(q, 4, mode=md) * (q > 0)); K.append(h)
        S = np.array(S); dono = np.where(S.max(0) > .004, S.argmax(0), -1); donos[p] = (dono, u0, v0, R, c, per)
        tot = sum(np.where(dono[None] == i, K[i] / (K[i].sum(0) + 1e-6), 0) for i in range(5)); cl = tot.argmax(0)
        for j, n in enumerate(nomes):
            if n in ("", "base") or n in tr["so_flor"]: continue
            f = nd.gaussian_filter((cl == j).astype(float), .7, mode=md); l, nn = nd.label(f > .5); sz = nd.sum(f > .5, l, range(nn + 1)); f = np.where(np.isin(l, np.where(sz * R * R * 90000 < tr["area_min_px"].get(n, 6))[0]) & (l > 0), 0, f)
            cs = [q for q in find_contours(np.pad(f, 1), .5)]
            for q in sorted(cs, key=lambda q: -abs(area(q))):
                q = approximate_polygon(q, .45) - 1
                if len(q) > 3: D["manchas"].append(dict(peca=p, classe=n, furo=bool(area(q) * SENT < 0), pol=np.round(np.c_[(q[:, 1] + .5) * R + u0, (q[:, 0] + .5) * R + v0], 5).tolist()))
    for v in V:                                                     # tracos internos: crista escura longe das fronteiras de peca (essas sao por regra)
        T, rgb, A, cl, bh, lab = W_[v]; I = T.peca; bor = np.zeros(I.shape, bool); bor[:-1] |= I[:-1] != I[1:]; bor[:, :-1] |= I[:, :-1] != I[:, 1:]; dist = nd.distance_transform_edt(~bor)
        for p in pecas:
            if p not in donos or p in tr.get("sem_traco_em", []): continue
            m = T.m(p) & nd.binary_erosion(T.lido, iterations=int(tr["folga_borda_px"] * Z)) & (dist > tr["folga_borda_px"] * Z)
            if m.sum() < 60: continue
            r = (bh > tr["crista_min"]) & m & ~np.isin(cl, tr["sem_linha_em"]); l, n = nd.label(r, np.ones((3, 3))); mx = nd.maximum(bh * r, l, range(n + 1)); r &= np.isin(l, np.where(mx > tr["crista_forte"])[0]); sk = skeletonize(r)
            for q in caminhos(sk):
                if len(q) < tr["comp_min_px"] * Z: continue
                if np.hypot(*np.ptp(q, 0)) < .45 * len(q) and np.hypot(*(q[0] - q[-1])) < 6: continue
                y, x = q[:, 0], q[:, 1]; dono, u0, v0, R_, c, per = donos[p]; uv = carta(c, T.P[y, x]); a = np.clip(((uv[:, 0] - u0) / R_).astype(int), 0, dono.shape[1] - 1); b = np.clip(((uv[:, 1] - v0) / R_).astype(int), 0, dono.shape[0] - 1); meu = dono[b, a] == V.index(v); L = lab[..., 0]; al = np.clip(bh[y, x] / np.maximum(nd.maximum_filter1d(L[y, x] + bh[y, x], 9) - 8, 10), .05, 1.)
                e = np.where(np.diff(np.r_[False, nd.binary_closing(meu, iterations=6) | meu, False].astype(int)))[0]
                for i0, i1 in zip(e[::2], e[1::2]):
                    if i1 - i0 < tr["comp_min_px"] * Z: continue
                    P = nd.gaussian_filter1d(T.P[y[i0:i1], x[i0:i1]].astype(float), 3, axis=0, mode="nearest"); aa = nd.gaussian_filter1d(al[i0:i1], 4, mode="nearest"); s = np.unique(np.r_[np.arange(0, i1 - i0, 4), i1 - i0 - 1]); D["tracos"].append(dict(peca=p, larg=tr["larg_traco_px"], pts=np.round(P[s], 5).tolist(), alfa=np.round(aa[s] * tr["ganho_alfa"], 2).clip(0, 1).tolist()))
        for p in tr["flor_em"]:                                     # flores: centro, tamanho, cor
            if p not in donos: continue
            m = T.m(p) & T.lido; f = m & np.isin(cl, tr["so_flor"]) & (dist > 1.0 * Z); l, n = nd.label(nd.binary_dilation(f, iterations=2)); 
            for i in range(1, n + 1):
                q = f & (l == i); s = q.sum() / Z / Z
                if s < tr["flor_min_px2"]: continue
                y, x = np.where(q); cy, cx = int(round(y.mean())), int(round(x.mean())); 
                if not T.m(p)[cy, cx]: continue
                dono, u0, v0, R_, c, per = donos[p]; uv = carta(c, T.P[cy, cx]); b, a = np.clip(int((uv[1] - v0) / R_), 0, dono.shape[0] - 1), np.clip(int((uv[0] - u0) / R_), 0, dono.shape[1] - 1)
                if dono[b, a] != V.index(v): continue
                nc = T.N[cy, cx]; th, ph = np.radians([T.yaw, 0]); nr = np.array([[np.cos(th), 0, -np.sin(th)], [0, 1, 0], [np.sin(th), 0, np.cos(th)]]) @ nc; px = rgb[y, x]; hu = px[:, 1] - px[:, 2] * .5; o = np.argsort(hu); cor = np.median(px[o[:len(o) // 2 + 1]], 0); cor2 = np.median(px[o[len(o) // 2:]], 0); esc = T.k / Z * 300
                D["decalques"].append(dict(peca=p, c=np.round(T.P[cy, cx].astype(float), 5).tolist(), n=np.round(nr / np.linalg.norm(nr), 4).tolist(), tam=round(float(np.sqrt(s / np.pi) * tr["flor_ganho"] / esc), 5), ang=0., cor=hexa(cor), cor2=hexa(cor2), folha=int(p == "saia")))
    
    if grava: json.dump(D, open(AQ / "desenho" / f"{nome}.json", "w")); print({k: len(x) for k, x in D.items()})
    return D, W_, donos
hexa = lambda c: "#%02X%02X%02X" % tuple(int(round(x * 255)) for x in np.clip(c, 0, 1))
SENT = 1
def area(q): return float(np.sum(q[:-1, 1] * q[1:, 0] - q[1:, 1] * q[:-1, 0]) / 2)
SENT = np.sign(area(max(find_contours(np.pad(np.ones((3, 3)), 1), .5), key=len))) or 1
def caminhos(sk):
    """esqueleto -> polilinhas entre pontas e cruzamentos."""
    viz = nd.convolve(sk.astype(int), np.ones((3, 3)), mode="constant") - 1; no = sk & (viz > 2); r = sk & ~no; l, n = nd.label(r, np.ones((3, 3))); out = []
    for i, sl in enumerate(nd.find_objects(l), 1):
        y, x = np.where(l[sl] == i); y = y + sl[0].start; x = x + sl[1].start; pts = set(zip(y.tolist(), x.tolist())); g = lambda p: [(p[0] + a, p[1] + b) for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)) if (p[0] + a, p[1] + b) in pts]
        ini = min(pts, key=lambda p: (len(g(p)), p)); q = [ini]; pts.discard(ini)
        while (nx := g(q[-1])): q.append(nx[0]); pts.discard(nx[0])
        out.append(np.array(q))
    return out
if __name__ == "__main__": tracar(sys.argv[1])
