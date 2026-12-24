"""Regua de similaridade render x ficha.
uso: comparar.py <render.png RGBA> <nome>/<vista> [--saida pasta] [--faixa y0 y1] [--sem-alinhar] [--escala S]
 --faixa     compara so entre estas fracoes da altura da ficha (0 = topo); a nota fica marcada como PARCIAL
 --escala    trava a escala (px da ficha por px do render); use a mesma nas 5 vistas do mesmo modelo
Alinha so com translacao e escala uniforme. Tudo e medido na resolucao da ficha (figura de ~300 px): o render e reduzido, a ficha nunca e ampliada.
Como biblioteca: comparar(render, "girl/frente", ...) -> dict; numero -> ver CURVAS e PESOS."""
import sys, json, argparse, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.optimize import minimize
from scipy.signal import fftconvolve
from skimage.color import rgb2lab, lab2rgb, deltaE_ciede2000
from skimage.morphology import skeletonize
from skimage.segmentation import slic
RAIZ = Path(__file__).resolve().parents[2] / "fundacao"; AQUI = Path(__file__).resolve().parent
MARG = 14                                            # folga em volta da ficha, px
CAB = json.load(open(AQUI / "cabecas.json"))
TOL = 1.0                                            # tolerancia do traco, px da ficha
# valor medido -> nota; interpolacao linear. 95 = o que JPEG 85 / meia amostra de reamostragem produzem (ver calibracao)
CURVAS = {
 "contorno_media": [(0, 100), (.35, 95), (.7, 85), (1.5, 60), (3, 30), (6, 0)],
 "contorno_p95":   [(0, 100), (1.0, 95), (2.0, 85), (4, 60), (8, 30), (16, 0)],
 "iou":            [(1, 100), (.98, 95), (.95, 80), (.90, 55), (.80, 25), (.65, 0)],
 "de_media":       [(0, 100), (2.0, 95), (4, 80), (8, 50), (14, 20), (22, 0)],
 "de_p95":         [(0, 100), (6, 95), (12, 80), (22, 50), (35, 20), (55, 0)],
 "de_menor5":      [(1, 100), (.93, 95), (.80, 80), (.55, 50), (.30, 20), (0, 0)],
 "de_regiao_p95":  [(0, 100), (2.5, 95), (5, 80), (11, 50), (20, 20), (35, 0)],
 "ssim":           [(1, 100), (.93, 95), (.85, 82), (.70, 55), (.50, 25), (.25, 0)],
 "traco_f1":       [(1, 100), (.93, 95), (.80, 80), (.60, 50), (.35, 20), (.10, 0)]}
# mesma ideia para a nota VISUAL: perdoa ate 2 px (0,7% da altura; miolo do rosto 1 px) de deslocamento LOCAL, nao perdoa conteudo errado
CURVAS_V = dict(CURVAS, contorno_media=[(0, 100), (1.0, 95), (2, 80), (3, 60), (5, 30), (8, 0)], contorno_p95=[(0, 100), (2.7, 95), (5, 80), (8, 55), (12, 30), (18, 0)], iou=[(1, 100), (.955, 95), (.91, 80), (.84, 50), (.75, 20), (.65, 0)])
FOLGA = 10                                           # a nota nunca passa do pior componente + FOLGA: media nenhuma esconde uma parte ruim
PESOS = {"silhueta": .20, "cor": .20, "estrutura": .20, "traco": .15, "rosto": .25}
def curva(k, x, C=CURVAS):
    p = sorted(C[k]); return float(np.interp(x, [a for a, _ in p], [b for _, b in p]))

# ---------- entrada e alinhamento ----------
def ler(p):
    im = p if isinstance(p, Image.Image) else Image.open(p)
    if im.mode != "RGBA": raise SystemExit("o render precisa ter alfa (RGBA)")
    a = np.asarray(im).astype(np.float32) / 255; a[..., :3] *= a[..., 3:]; return a
def ficha(nome, vista):
    if vista == "retrato":                               # painel de prova (provas.py extrair): retrato 3/4 a meia resolucao, fora do ajuste do modelo
        c = np.asarray(Image.open(AQUI / "provas" / nome / "retrato.png")).astype(np.float32) / 255; bg = json.load(open(AQUI / "provas" / nome / "info.json"))["fundo_lab"]
        return np.pad(np.dstack([c[..., :3] * c[..., 3:], c[..., 3]]), ((MARG, MARG), (MARG, MARG), (0, 0))), bg
    c = np.asarray(Image.open(RAIZ / "vistas" / nome / f"{vista}.png")).astype(np.float32) / 255
    s = np.asarray(Image.open(RAIZ / "alfa_suave" / nome / f"{vista}.png")).astype(np.float32) / 255
    bg = json.load(open(RAIZ / "vistas" / nome / "info.json"))["fundo_lab"]
    a = np.dstack([c[..., :3] * s[..., None], s]); return np.pad(a, ((MARG, MARG), (MARG, MARG), (0, 0))), bg
def amostra(R, s, tx, ty, forma):
    """ficha(x,y) <- render((x-tx)/s, (y-ty)/s); filtro de reducao do PIL, com subpixel."""
    H, W = forma; h, w = R[0].size[1], R[0].size[0]; x0, y0, x1, y1 = -tx / s, -ty / s, (W - tx) / s, (H - ty) / s
    f = Image.BICUBIC if s < .98 or abs(s - 1) > 1e-6 or tx % 1 or ty % 1 else Image.NEAREST
    p = int(max(0, -x0, -y0, x1 - w, y1 - h)) + 2; out = []
    for c in R:
        g = c if p <= 2 and x0 >= 0 and y0 >= 0 and x1 <= w and y1 <= h else Image.fromarray(np.pad(np.asarray(c), p))
        q = 0 if g is c else p; out.append(np.asarray(g.resize((W, H), f, box=(x0 + q, y0 + q, x1 + q, y1 + q))))
    return np.clip(np.dstack(out), 0, 1)
def planos(a): return [Image.fromarray(a[..., i]) for i in range(4)]
def alinhar(F, a, linhas, escala=None, parcial=False):
    H, W = F.shape[:2]; val = np.zeros((H, W), np.float32); val[linhas] = 1
    ys, xs = np.where(a[..., 3] > .5); bb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1); s0 = (H - 2 * MARG) / (bb[3] - bb[1])
    if escala: S = [escala]
    elif parcial: S = s0 * np.geomspace(.22, 1.15, 45)
    else: S = s0 * np.linspace(.90, 1.10, 11)
    pes = np.array([1, 1, 1, 1.5], np.float32); best = None; R = planos(a)
    red = .34 if parcial else .5; F2 = nd.zoom(F, (red, red, 1), order=1); v2 = nd.zoom(val, red, order=0); red = F2.shape[0] / H      # busca grossa a meia resolucao, por correlacao
    for s in S:
        w, h = max(8, round(a.shape[1] * s * red)), max(8, round(a.shape[0] * s * red))
        if w > 1200 or h > 1200: continue
        r = np.dstack([np.asarray(c.resize((w, h), Image.BOX)) for c in R])
        e = fftconvolve(v2, (r ** 2 @ pes)[::-1, ::-1], mode="full") - 2 * sum(pes[i] * fftconvolve(F2[..., i] * v2, r[::-1, ::-1, i], mode="full") for i in range(4))
        y, x = np.unravel_index(np.argmin(e), e.shape)
        if best is None or e[y, x] < best[0]: best = (e[y, x], s, (x - w + 1) / red, (y - h + 1) / red)
    _, s, tx, ty = best; k = int(min(1 / (2.2 * s), 8))
    if k > 1:                                        # render muito maior que a ficha: reduz por bloco antes do ajuste fino
        h, w = (n // k * k for n in a.shape[:2]); R = planos(a[:h, :w].reshape(h // k, k, w // k, k, 4).mean((1, 3)))
        s *= k; r = alinhar_fino(F, R, val, s, tx, ty, escala and escala * k, pes, Fb_(F)); return r[0] / k, r[1], r[2]
    return alinhar_fino(F, R, val, s, tx, ty, escala, pes, Fb_(F))
def Fb_(F): return {g: nd.gaussian_filter(F, (g, g, 0)) for g in (1.5, .6)}
def alinhar_fino(F, R, val, s, tx, ty, escala, pes, Fb):
    H, W = val.shape; cx, cy = W / 2, H / 2; k0 = s
    def custo(p, sig):
        s = escala or k0 * np.exp(p[2] / 100); X = cx + (tx - cx) * s / k0 + p[0]; Y = cy + (ty - cy) * s / k0 + p[1]
        d = (nd.gaussian_filter(amostra(R, s, X, Y, (H, W)), (sig, sig, 0)) - Fb[sig]) ** 2 @ pes
        return float((d * val).sum()), s, X, Y
    p = np.zeros(2 if escala else 3)
    for g, st in ((1.5, 2.0), (.6, .4)):
        sim = np.vstack([p, p + np.eye(len(p)) * st]); p = minimize(lambda q: custo(q, g)[0], p, method="Nelder-Mead", options=dict(initial_simplex=sim, xatol=.01, fatol=1e-3, maxiter=90)).x
    # a identidade exata tem preferencia quando empata (ficha contra ela mesma nao pode perder por reamostragem)
    c, s, X, Y = custo(p, .6)
    if abs(s - 1) < .004:
        q = float((((nd.gaussian_filter(amostra(R, 1., round(X), round(Y), (H, W)), (.6, .6, 0)) - Fb[.6]) ** 2 @ pes) * val).sum())
        if q <= c * 1.02 and not escala: s, X, Y = 1., float(round(X)), float(round(Y))
    return s, X, Y

# ---------- medidas ----------
def contorno(ma, mb, linhas):
    """distancia entre contornos, simetrica, em px da ficha; contorno na meia-altura do alfa, com 3x de subamostra."""
    z = 3; A, B = (nd.zoom(nd.gaussian_filter(m, .5), z, order=1, grid_mode=True, mode="nearest") > .5 for m in (ma, mb))
    bA, bB = (m & ~nd.binary_erosion(m) for m in (A, B)); L = np.repeat(linhas, z)
    if not bA.any() or not bB.any(): return 99., 99.
    d = np.r_[nd.distance_transform_edt(~bB)[bA & L[:, None]], nd.distance_transform_edt(~bA)[bB & L[:, None]]] / z
    return float(d.mean()), float(np.percentile(d, 95))
def linhas_escuras(L, m):
    """traco = crista escura fina (chapeu preto 5x5 em L*). devolve (fortes, fracas), 1 px de largura."""
    g = nd.gaussian_filter(L, .5); t = nd.grey_closing(g, footprint=np.ones((5, 5))) - g; dentro = nd.binary_erosion(m, iterations=2)
    fraco = (t > 5) & dentro; l, n = nd.label(fraco, np.ones((3, 3))); ok = np.zeros(n + 1, bool); ok[np.unique(l[(t > 10) & dentro])] = True; ok[0] = False
    ta = nd.sum(fraco, l, range(n + 1)); ok &= ta >= 4; return skeletonize(ok[l] & (t > 7)), skeletonize(fraco) | (t > 6) & dentro
def traco(La, Lb, ma, mb, zona, tol=TOL):
    """precisao/revocacao: traco forte de um lado precisa achar traco (mesmo fraco) do outro a ate tol px."""
    fa, wa = linhas_escuras(La, ma); fb, wb = linhas_escuras(Lb, mb); out = {}
    da, db = (nd.distance_transform_edt(~w) if w.any() else np.full(w.shape, 99.) for w in (wa, wb))
    for t in (tol, 2 * tol):
        r = (db[fa & zona] <= t).mean() if (fa & zona).any() else 1.; p = (da[fb & zona] <= t).mean() if (fb & zona).any() else 1.
        out[t] = (0. if p + r == 0 else 2 * p * r / (p + r), p, r)
    q = (fb & zona).sum() / max(1, (fa & zona).sum()); return out, float(q), fa, fb
def ssim_mapa(a, b, sig=1.5):
    g = lambda x: nd.gaussian_filter(x, sig); C1, C2 = 1., 9.; ua, ub = g(a), g(b); va, vb, c = g(a * a) - ua ** 2, g(b * b) - ub ** 2, g(a * b) - ua * ub
    return ((2 * ua * ub + C1) * (2 * c + C2)) / ((ua ** 2 + ub ** 2 + C1) * (va + vb + C2))      # L* de 0 a 100: C1=(.01*100)^2, C2=(.03*100)^2
def tolerante(d, r):
    """para cada ponto escolhe o deslocamento local (ate r px, suave: janela sigma 3) que melhor casa, e devolve SSIM e dE ali."""
    M = d["ma"].astype(float); w = nd.gaussian_filter(M, 3) + 1e-6; best = np.full(M.shape, 9e9); S = np.zeros_like(M); E = np.zeros_like(M)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            Lb = np.roll(d["Lb"], (dy, dx), (0, 1)); s = ssim_mapa(d["La"][..., 0], Lb[..., 0]); e = deltaE_ciede2000(d["La"], Lb)
            c = nd.gaussian_filter((1 - s + np.minimum(e, 30) / 20) * M, 3) / w + .004 * (dx * dx + dy * dy); t = c < best; best[t] = c[t]; S[t] = s[t]; E[t] = e[t]
    return S, E
def nota_visual(r, d, zona, tol, C=CURVAS_V):
    m = d["ma"] & zona; S, E = d["tol"][tol]; s, c = r["silhueta"], r["cor"]; v = r["visual"] = {"ssim": float(S[m].mean()), "de2000_media": float(E[m].mean()), "de2000_p95": float(np.percentile(E[m], 95)), "frac_menor_5": float((E[m] < 5).mean())}
    f2 = [x for k, x in r["traco"].items() if k.startswith("f1_tol")][0]
    v["notas"] = {"silhueta": (curva("iou", s["iou"], C) + curva("contorno_media", s["contorno_media_px"], C) + curva("contorno_p95", s["contorno_p95_px"], C)) / 3,
                  "cor": (curva("de_media", v["de2000_media"]) + curva("de_p95", v["de2000_p95"]) + curva("de_menor5", v["frac_menor_5"]) + curva("de_regiao_p95", c["regiao_p95"])) / 4, "estrutura": curva("ssim", v["ssim"]), "traco": curva("traco_f1", f2)}
def fecha(notas, pesos): return round(min(geo([(pesos[k], notas[k]) for k in notas]), min(notas.values()) + FOLGA), 1)
def medir(d, zona):
    """todas as medidas dentro de uma zona (mascara de linhas x colunas)."""
    ma, mb = d["ma"] & zona, d["mb"] & zona; uni = ma | mb; inter = ma & mb; lin = zona.any(1); col = zona.any(0)
    fa, fb = d["aa"] * zona, d["ab"] * zona; m, p = contorno(fa, fb, lin); r = {}
    r["silhueta"] = {"iou": float(inter.sum() / max(1, uni.sum())), "contorno_media_px": m, "contorno_p95_px": p}
    E = d["dE"][uni]                                                # na UNIAO: figura faltando ou sobrando conta contra o fundo
    reg = d["reg"] * zona; ids = np.unique(reg[ma]); ids = ids[ids > 0]; n = nd.sum(ma, reg, ids); ids = ids[n >= 25]
    med = [np.array([nd.mean(x[..., i], reg, ids) for i in range(3)]).T for x in (d["La"], d["Lb"])]; R = deltaE_ciede2000(*med) if len(ids) else np.zeros(1)
    r["cor"] = {"de2000_media": float(E.mean()), "de2000_p95": float(np.percentile(E, 95)), "frac_menor_5": float((E < 5).mean()), "regiao_media": float(R.mean()), "regiao_p95": float(np.percentile(R, 95)), "regiao_pior": float(R.max()), "regioes": int(len(ids))}
    r["estrutura"] = {"ssim": float(d["ssim"][uni].mean()), "ssim_p5": float(np.percentile(d["ssim"][uni], 5))}
    t, q, _, _ = traco(d["La"][..., 0], d["Lb"][..., 0], d["ma"], d["mb"], zona); k = sorted(t)
    r["traco"] = {"f1": t[k[0]][0], "precisao": t[k[0]][1], "revocacao": t[k[0]][2], f"f1_tol{k[1]:g}px": t[k[1]][0], "quantidade_render_sobre_ficha": q}
    s, c, e, t = r["silhueta"], r["cor"], r["estrutura"], r["traco"]
    s["nota"] = (curva("iou", s["iou"]) + curva("contorno_media", m) + curva("contorno_p95", p)) / 3
    c["nota"] = (curva("de_media", c["de2000_media"]) + curva("de_p95", c["de2000_p95"]) + curva("de_menor5", c["frac_menor_5"]) + curva("de_regiao_p95", c["regiao_p95"])) / 4
    e["nota"] = curva("ssim", e["ssim"]); t["nota"] = curva("traco_f1", t["f1"]); nota_visual(r, d, zona, 2); return r
def geo(p): w = sum(k for k, _ in p); return float(np.exp(sum(k * np.log(max(1., v)) for k, v in p) / w))
def comparar(render, alvo, faixa=None, alinhar_=True, escala=None, saida=None, rotulo=""):
    nome, vista = alvo.split("/"); faixa = faixa or ((.03, .97) if vista == "retrato" else None); F, bg = ficha(nome, vista); H, W = F.shape[:2]; h = H - 2 * MARG
    f0, f1 = faixa or (0, 1); lin = np.zeros(H, bool); a = 0 if f0 <= 0 else MARG + round(f0 * h); b = H if f1 >= 1 else MARG + round(f1 * h); lin[a:b] = True
    A = ler(render); s, tx, ty = alinhar(F, A, lin, escala, parcial=bool(faixa)) if alinhar_ else (1., float(MARG), float(MARG))
    G = amostra(planos(A), s, tx, ty, (H, W)); zona = np.repeat(lin[:, None], W, 1)
    fundo = lab2rgb(np.array(bg)[None, None])[0, 0]; comp = lambda x: np.clip(x[..., :3] + (1 - x[..., 3:]) * fundo, 0, 1)
    ca, cb = comp(F), comp(G); La, Lb = rgb2lab(ca), rgb2lab(cb); ma, mb = F[..., 3] >= .5, G[..., 3] >= .5
    d = dict(ma=ma, mb=mb, aa=F[..., 3], ab=G[..., 3], La=La, Lb=Lb, dE=deltaE_ciede2000(La, Lb), ssim=ssim_mapa(La[..., 0], Lb[..., 0]))
    d["reg"] = slic(ca, n_segments=120, compactness=6, mask=ma, start_label=1, channel_axis=-1)       # regioes da FICHA, por cor e lugar
    d["tol"] = {k: tolerante(d, k) for k in (1, 2)}; r = medir(d, zona); q = CAB["queixo"][nome][vista] + MARG
    cab = np.zeros((H, W), bool); cx = np.where(ma[:q].any(0))[0]; cab[:q, max(0, cx.min() - 4):cx.max() + 5] = True; cab &= zona
    rc = medir(d, cab); pc = {k: rc[k]["nota"] for k in ("silhueta", "cor", "estrutura", "traco")}
    pele = miolo(ma, nome, vista)
    if pele is not None and (pele & ~zona).sum() == 0:                                              # onde mora a semelhanca: olhos, nariz e boca
        e = d["dE"][pele]; mi = {"de2000_media": float(e.mean()), "de2000_p95": float(np.percentile(e, 95)), "frac_menor_5": float((e < 5).mean()), "ssim": float(d["ssim"][pele].mean()), "area_px": int(pele.sum())}; mi["nota"] = (curva("de_media", mi["de2000_media"]) + curva("de_p95", mi["de2000_p95"]) + 2 * curva("ssim", mi["ssim"])) / 4; pc["miolo"] = mi["nota"]; rc["miolo"] = mi
        S1, E1 = d["tol"][1]; e = E1[pele]; mi["visual"] = {"ssim": float(S1[pele].mean()), "de2000_media": float(e.mean()), "de2000_p95": float(np.percentile(e, 95))}; u = mi["visual"]
        rc["visual"]["notas"]["miolo"] = (curva("de_media", u["de2000_media"]) + curva("de_p95", u["de2000_p95"]) + 2 * curva("ssim", u["ssim"])) / 4
    pk = dict(silhueta=1, cor=1, estrutura=1, traco=1, miolo=2); rc["nota"] = fecha(pc, pk); r["rosto"] = rc; vis = {**r["visual"]["notas"], "rosto": fecha(rc["visual"]["notas"], pk)}
    notas = {k: round(r[k]["nota"], 1) for k in PESOS}; pior = min(notas, key=notas.get)
    j = {"alvo": alvo, "render": str(render) if not isinstance(render, Image.Image) else rotulo, "parcial": list(faixa) if faixa else None,
         "ajuste": {"escala_ficha_por_render": round(s, 5), "tx_px": round(tx - MARG, 3), "ty_px": round(ty - MARG, 3), "alinhado": alinhar_, "altura_render_na_ficha_px": altura(mb & zona), "altura_ficha_px": altura(ma & zona), "render_px_por_ficha_px": round(1 / s, 3)},
         "nota": fecha(notas, PESOS), "nota_visual": fecha(vis, PESOS), "pior": [pior, notas[pior]], "notas": notas, "notas_visual": {k: round(v, 1) for k, v in vis.items()}, "medidas": arred(r)}
    if saida: folha(Path(saida), j, ca, cb, d, zona, cab)
    return j
def altura(m): y = np.where(m.any(1))[0]; return int(y[-1] - y[0] + 1) if len(y) else 0
def miolo(ma, nome, vista):
    """caixa sobrancelhas-olhos-nariz-boca, marcada a mao em cabecas.json; None nas vistas de costas."""
    b = CAB["miolo"][nome].get(vista)
    if not b: return None
    z = np.zeros_like(ma); z[b[1] + MARG:b[3] + MARG, b[0] + MARG:b[2] + MARG] = True; return z & ma
def arred(o): return {k: arred(v) for k, v in o.items()} if isinstance(o, dict) else round(float(o), 4) if isinstance(o, (float, np.floating)) else o

# ---------- folha visual ----------
def folha(saida, j, ca, cb, d, zona, cab):
    saida.mkdir(parents=True, exist_ok=True); base = f"{j['alvo'].replace('/', '_')}{('_' + Path(str(j['render'])).stem) if j['render'] else ''}"; H, W = zona.shape; z = 3
    esc = np.where(zona[..., None], 1, .25); u = (d["ma"] | d["mb"]) & zona; t = np.clip(d["dE"] / 20, 0, 1) * u
    mapa = np.dstack([np.clip(3 * t, 0, 1), np.clip(3 * t - 1, 0, 1), np.clip(3 * t - 2, 0, 1)]); sil = np.dstack([d["ma"] & ~d["mb"], d["ma"] & d["mb"], d["mb"] & ~d["ma"]]) * .9 * esc; sil[..., 1] = sil[..., 1] * .35 + sil[..., 2] * .8
    _, _, fa, fb = traco(d["La"][..., 0], d["Lb"][..., 0], d["ma"], d["mb"], zona); tr = np.dstack([fa, fb, fb]).astype(float) * esc
    P = [("FICHA", ca * esc), ("RENDER alinhado", cb * esc), ("dE2000 (branco>=20)", mapa), ("silhueta: verm falta, ciano sobra", sil), ("traco: verm ficha, ciano render", tr)]
    im = Image.new("RGB", (len(P) * W * z, H * z + 150), (24, 24, 28)); dr = ImageDraw.Draw(im)
    for i, (n, p) in enumerate(P): im.paste(Image.fromarray((p * 255).astype("uint8")).resize((W * z, H * z), 0), (i * W * z, 20)); dr.text((i * W * z + 4, 4), n, fill="white")
    m, s = j["medidas"], j["ajuste"]; y = H * z + 26
    def lin(r): return [f"silhueta  IoU {r['silhueta']['iou']:.3f}  contorno media {r['silhueta']['contorno_media_px']:.2f}px p95 {r['silhueta']['contorno_p95_px']:.2f}px", f"cor  dE media {r['cor']['de2000_media']:.2f} p95 {r['cor']['de2000_p95']:.1f}  <5: {100 * r['cor']['frac_menor_5']:.0f}%  regiao p95 {r['cor']['regiao_p95']:.1f}", f"SSIM {r['estrutura']['ssim']:.3f}   traco F1 {r['traco']['f1']:.2f} (P {r['traco']['precisao']:.2f} R {r['traco']['revocacao']:.2f})"]
    T = [f"{j['alvo']}  NOTA {j['nota']}   VISUAL {j['nota_visual']}{'  (PARCIAL ' + str(j['parcial']) + ')' if j['parcial'] else ''}   pior: {j['pior'][0]} {j['pior'][1]}", "notas  " + "  ".join(f"{k} {v}" for k, v in j["notas"].items()) + "      visual  " + "  ".join(f"{k} {v}" for k, v in j["notas_visual"].items()), "FIGURA  " + " | ".join(lin(m)), "ROSTO   " + " | ".join(lin(m["rosto"])), f"miolo do rosto  {m['rosto'].get('miolo')}", f"ajuste  escala {s['escala_ficha_por_render']}  tx {s['tx_px']}  ty {s['ty_px']}  altura {s['altura_render_na_ficha_px']} / {s['altura_ficha_px']} px"]
    for i, t_ in enumerate(T): dr.text((8, y + i * 19), t_, fill="white")
    y, x = np.where(cab); dr.rectangle([x.min() * z, y.min() * z + 20, x.max() * z, y.max() * z + 20], outline=(255, 200, 0))
    im.save(saida / f"{base}.png"); json.dump(j, open(saida / f"{base}.json", "w"), indent=1, ensure_ascii=False)
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("render"); ap.add_argument("alvo"); ap.add_argument("--saida", default="."); ap.add_argument("--faixa", nargs=2, type=float); ap.add_argument("--sem-alinhar", action="store_true"); ap.add_argument("--escala", type=float)
    a = ap.parse_args(); print(json.dumps(comparar(a.render, a.alvo, a.faixa, not a.sem_alinhar, a.escala, a.saida), indent=1, ensure_ascii=False))
