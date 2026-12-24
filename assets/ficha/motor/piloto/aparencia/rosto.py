"""Rosto vetorial preso a superficie. Ancoras em repouso (x,y em A; z sai da propria malha); formas em A; correcao continua por guinada.
phi = guinada * lado do olho: negativo = olho de perto, positivo = olho de longe. Tudo e funcao suave de phi, nenhuma vista tem desenho proprio.
exp (rig): abre_e, abre_d (0 fechado, 1 neutro), sobr_int, sobr_ext (A, + sobe), iris_u, iris_v (-1..1), boca_abre, boca_larg, sorriso."""
from base import *
from scipy.interpolate import PchipInterpolator
NEUTRO = dict(abre_e=1., abre_d=1., sobr_int=0., sobr_ext=0., iris_u=0., iris_v=0., boca_abre=0., boca_larg=1., sorriso=1.)
def ch(d, x):
    a = np.array(sorted((float(k), v) for k, v in d.items())); return float(PchipInterpolator(a[:, 0], a[:, 1])(np.clip(x, a[0, 0], a[-1, 0])))
def ancora(T, xy, cfg):
    """z na superficie do rosto em (x,y), pela propria malha (guardado na config do nome, calculado uma vez de frente)."""
    from scipy.interpolate import griddata
    F = T.g["frente_rosto"]; t, z = F; d, i = t.query(np.atleast_2d(xy), k=8); w = 1 / (d + 1e-5); return np.c_[np.atleast_2d(xy), (z[i] * w).sum(1) / w.sum(1)]
def mistura(lin, m, cor, a=1.):
    q = m > .003; w = (m[q] * a)[:, None]; lin[q] = s2l(l2s(lin[q]) * (1 - w) + (hx(cor) if isinstance(cor, str) else cor) * w); return lin
def visivel(T): return T.pecas and "pele_cabeca" in T.pecas and T.m("pele_cabeca").sum() > 50
def pele(T, cfg, lin, s, exp):
    """rubor e sardas: manchas na pele, em coordenadas do repouso."""
    if not visivel(T): return lin
    R = cfg["rosto"]; m = T.m("pele_cabeca"); P = T.P
    for x, y in R["rubor"]["xy"]:
        for sg in (-1, 1):
            c = ancora(T, (sg * x, y), cfg)[0]; d = np.sqrt(((P - c)[..., 0] / R["rubor"]["rx"]) ** 2 + ((P - c)[..., 1] / R["rubor"]["ry"]) ** 2 + ((P - c)[..., 2] / R["rubor"]["rx"]) ** 2)
            mistura(lin, np.where(m, np.exp(-d ** 2 * 1.4), 0), R["rubor"]["cor"], R["rubor"]["f"])
    if R["sardas"]["f"] > 0:
        for x, y in R["sardas"]["xy"]: c = ancora(T, (x, y), cfg)[0]; d = np.linalg.norm(P - c, axis=-1); mistura(lin, np.where(m, np.clip((R["sardas"]["raio"] - d) * 300 * T.k + .5, 0, 1), 0), R["sardas"]["cor"], R["sardas"]["f"])
    return lin
def olho(T, cfg, lin, sg, e):
    R = cfg["rosto"]; O = R["olho"]; phi = T.yaw * sg; wx = ch(O["larg_phi"], phi)
    if wx < .06: return lin
    E = 300 * T.k; c3 = ancora(T, (sg * O["x"], O["y"]), cfg); cx, cy = T.proj_afim("pele_cabeca", c3)[0]; cx += -sg * ch(O["dx_phi"], phi) * E * -1; cy -= ch(O["dy_phi"], phi) * E
    a = O["alt"] * ch(O["alt_phi"], phi); w = O["larg"]; rx, ry = int(w * wx * E * .95 + 4 * T.k), int(a * E * 1.1 + 4 * T.k); x0, x1, y0, y1 = max(0, int(cx - rx)), min(T.w, int(cx + rx)), max(0, int(cy - ry)), min(T.h, int(cy + ry))
    if x1 <= x0 or y1 <= y0: return lin
    sl = np.s_[y0:y1, x0:x1]; X = sg * (T.xx[sl] - cx) / (w * wx * E); Y = -(T.yy[sl] - cy) / (a * E)              # X: -.5 interno, +.5 externo ; Y: +.5 topo do cilio, -.5 base
    pele_ = T.m("pele_cabeca")[sl] | (T.m(*R["olho"].get("sobre", []))[sl] if R["olho"].get("sobre") else False); ab = np.clip(e["abre_d"] if sg > 0 else e["abre_e"], 0, 1.3); sub = lin[sl].copy(); sX = w * wx * E; sY = a * E
    q = np.clip(.5 - X, 0, 1); qs = np.linspace(0, 1, 9)                                                         # curvas medidas: 0 = canto externo, 1 = interno, y para baixo em larguras do cilio
    sup = np.interp(q, np.linspace(0, 1, 65), PchipInterpolator(qs, O["cilio_sup"])(np.linspace(0, 1, 65))) * w / a; inf = np.interp(q, np.linspace(0, 1, 65), PchipInterpolator(qs, O["cilio_inf"])(np.linspace(0, 1, 65))) * w / a
    ybase = -.5 + O["base_canto"] * (np.abs(2 * X + .1) ** 2.6); ys0 = .5 - sup; yi0 = .5 - inf; f = lambda y: ybase + (y - ybase) * ab
    ys, yi = f(ys0), f(yi0) - 0; yi = np.minimum(yi, ys - (ys0 - yi0) * np.clip(ab * 1.4, .55, 1)); AA = lambda d: np.clip(d + .5, 0, 1); dentro_x = AA((.5 - np.abs(X)) * sX)
    abert = AA((yi - Y) * sY) * AA((Y - ybase) * sY) * AA((.5 - np.abs(X) * 1.02) * sX) * pele_; mistura(sub, abert, O["esclera"]); mistura(sub, abert * smooth(.30, .02, yi - Y) if False else abert * (1 - smooth(.0, .26, yi - Y)), O["esclera_sombra"], .75)
    iw, ih = O["iris_larg"] * ch(O["iris_phi"], phi) / wx / w, O["iris_alt"] / O["alt"]; ix = ch(O["iris_u_phi"], phi) + e["iris_u"] * .18 * sg; iy = O["iris_v"] + e["iris_v"] * .12
    u, v = (X - ix) / (iw / 2), (Y - iy) / (ih / 2); r = np.hypot(u, v); esc = np.minimum(sX * iw, sY * ih) / 2; ir = AA((1 - r) * esc) * abert
    vv = np.clip((1 - v) / 2, 0, 1); g = np.array([[a_, *hx(c)] for a_, c in O["degrade"]]); cor = np.stack([np.interp(vv, g[:, 0], g[:, i]) for i in (1, 2, 3)], -1); qq = ir > 0; sub[qq] = s2l(l2s(sub[qq]) * (1 - ir[qq][:, None]) + cor[qq] * ir[qq][:, None])
    mistura(sub, ir * AA((r - O["anel"]) * esc), O["anel_cor"], .8); mistura(sub, ir * AA((1 - np.hypot(u / O["pupila"][0], v / O["pupila"][1])) * esc * .4), O["pupila_cor"])
    for b in O["brilhos"]:                                                                                        # brilho fica do lado direito da TELA
        ub = (X * sg - ix * sg) / (iw / 2) - b["u"]; mistura(sub, ir * AA((1 - np.hypot(ub / b["ru"], (v - b["v"]) / b["rv"])) * esc * b["ru"]), b["cor"], b["f"])
    cil = AA((ys - Y) * sY) * AA((Y - yi) * sY) * dentro_x
    if phi < 0 or True: 
        fl = O["cauda"] * ch(O["cauda_phi"], phi); t = (X - .42) / max(fl, 1e-3); cil = np.maximum(cil, AA((1 - np.abs(t * 2 - 1)) * 4) * AA((.055 * (1 - t) - np.abs(Y - (f(np.array(.5 - O["cilio_sup"][0] * w / a + .16)) - .10 * t))) * sY) if fl > .02 else 0)
    mistura(sub, cil * (pele_ | T.m("cabelo")[sl]), O["cilio_cor"])
    dob = .5 * 0 + ys + O["dobra"][0] / a; mistura(sub, AA((.5 * O["dobra"][1] / a * (1 - (2 * X) ** 2) - np.abs(Y - dob)) * sY) * AA((.42 - np.abs(X)) * sX) * pele_, O["dobra_cor"], O["dobra"][2] * np.clip(ab, 0, 1)); lin[sl] = sub; return lin
def tracos(T, cfg, lin, exp):
    if not visivel(T): return lin
    e = {**NEUTRO, **(exp or {})}; R = cfg["rosto"]; m = T.m("pele_cabeca"); E = 300 * T.k
    for sg in (-1, 1): lin = olho(T, cfg, lin, sg, e)
    C = np.zeros((T.h, T.w), np.float32); t = Tinta(); B = R["sobrancelha"]
    for sg in (-1, 1):
        phi = T.yaw * sg; 
        if ch(R["olho"]["larg_phi"], phi) < .06: continue
        pts = np.array(B["pts"]) * [sg, 1]; pts[:, 1] += np.linspace(e["sobr_int"], e["sobr_ext"], len(pts)); xy = T.proj_afim("pele_cabeca", ancora(T, pts, cfg)); c = xy.mean(0); xy[:, 0] = c[0] + (xy[:, 0] - c[0]) * ch(B["larg_phi"], phi) + sg * ch(B["dx_phi"], phi) * E; xy[:, 1] -= ch(B["dy_phi"], phi) * E
        t.linha(curva_suave(xy), np.array(B["esp_px"]), B["f"], hx(B["cor"]), 2.5, T.k, .4)
    c, cor = t.cobre(T); lin = mistura_cor(lin, c * (m + T.m("cabelo") * B.get("sobre_cabelo", .6)), cor); t = Tinta(); y = abs(T.yaw)
    n = R["nariz"]
    for sg in (-1, 1):
        f = ch(n["ponto_phi"], T.yaw * sg)
        if f > .02: xy = T.proj_afim("pele_cabeca", ancora(T, (sg * n["ponto"][0], n["ponto"][1]), cfg))[0]; t.linha([xy - [.3 * T.k, 0], xy + [.3 * T.k, 0]], n["ponto_px"], f, hx(n["cor"]), 0, T.k, 1)
    f = ch(n["traco_yaw"], y)
    if f > .02: sg = 1 if T.yaw > 0 else -1; q = np.array(n["traco"]) * [sg, 1]; t.linha(curva_suave(T.proj_afim("pele_cabeca", ancora(T, q, cfg))), 1.1, f, hx(n["cor"]), 2., T.k)
    b = R["boca"]; some = float(1 - smooth(*b.get("some_yaw", [95, 115]), y))          # boca some quando o rosto vira de costas
    if some < .02: c, cor = t.cobre(T); return mistura_cor(lin, c * m, cor)
    u = np.linspace(-1, 1, 15); larg = b["larg"] / 2 * e["boca_larg"]; bx = u * larg; by = b["y"] + (b["canto"] * e["sorriso"]) * (np.abs(u) ** b.get("expo", 2.) - .5)
    xy = T.proj_afim("pele_cabeca", ancora(T, np.c_[bx, by], cfg)); 
    if e["boca_abre"] > .02:
        ab = e["boca_abre"] * b["abre_max"]; bot = T.proj_afim("pele_cabeca", ancora(T, np.c_[bx, by - ab * np.sqrt(np.clip(1 - u ** 2, 0, 1)) * 1.], cfg)); pol = np.r_[xy, bot[::-1]]; from_poly = poligono(pol, T); ling = poligono(np.r_[bot * .45 + xy * .55, bot[::-1]], T); den = poligono(np.r_[xy, (xy * .82 + bot * .18)[::-1]], T)
        mistura(lin, from_poly * m, b["dentro"]); mistura(lin, ling * from_poly * m * (np.hypot((T.xx - bot[:, 0].mean()) / (np.ptp(xy[:, 0]) * .42 + 1), 0) < 1), b["lingua"]); mistura(lin, den * m, b["dente"], float(e["boca_abre"] > .25)); t.linha(np.r_[xy, bot[::-1], xy[:1]], b["esp_px"], .9, hx(b["cor"]), 0, T.k, 1)
    t.linha(xy, b["esp_px"] * (.8 + .5 * np.abs(u) ** 6), b["f"] * some, hx(b["cor"]), 1.5, T.k, .6); c, cor = t.cobre(T); return mistura_cor(lin, c * m, cor)
def mistura_cor(lin, a, cor): q = a > .003; w = a[q][:, None]; lin[q] = s2l(l2s(lin[q]) * (1 - w) + cor[q] * w); return lin
def curva_suave(xy, n=24): t = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]; return xy if len(xy) < 3 or t[-1] == 0 or (np.diff(t) <= 0).any() else PchipInterpolator(t, xy)(np.linspace(0, t[-1], n))
def poligono(xy, T):
    from PIL import Image, ImageDraw
    im = Image.new("L", (T.w, T.h)); ImageDraw.Draw(im).polygon([tuple(map(float, p)) for p in xy], fill=255); return np.asarray(im).astype(np.float32) / 255
