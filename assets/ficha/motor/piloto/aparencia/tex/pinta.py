"""Renderizador por textura. modo 'unica': o peso de cada vista depende so do lugar no corpo. modo 'chaves': depende tambem da guinada, continuo."""
from tex.fluxo import *; from tex.contorno import *; import pintar as Pt, rosto as Ro
MEDE = None
def pesos_chave(nome, yaw, modo):
    K = chaves(nome); g = np.array([norm180(k[1]) if k[0] != "costas" else 180. for k in K]); n = len(K)
    if modo == "unica": return np.array([.12 if k[3] else 1. for k in K])
    y = norm180(yaw); y = 180. if y == -180 else y; j = int(np.searchsorted(g, y)); T = np.zeros(n)
    if j < n and abs(g[j] - y) < 1e-6: T[j] = 1; return T
    a, b = (j - 1) % n, j % n; ga = g[a] - (360 if g[a] > y else 0); gb = g[b] + (360 if g[b] < y else 0); t = (y - ga) / (gb - ga); T[a], T[b] = 1 - t, t; return T
def escolhe(nome, W, T, cfg):
    """dona e segunda de cada ponto, e fracao da segunda na costura estreita."""
    e = cfg.get("expo", 2.); s = (T + 2e-4) * np.maximum(W, 0) ** e + T * 1e-6 + 1e-9; o = np.argsort(-s, 1)[:, :2]; r = np.arange(len(s)); a, b = s[r, o[:, 0]], s[r, o[:, 1]]; f = b / (a + b); return o[:, 0], o[:, 1], .5 * smooth(.5 - cfg.get("costura", .06), .5, f), f
def busca(cam, v, p, xy):
    if (v, p) not in cam: return None
    x0, y0, c, _ = cam[v, p]; q = [np.clip(xy[:, 1] - y0 - .5 + .0, 0, c.shape[0] - 1), np.clip(xy[:, 0] - x0 - .5, 0, c.shape[1] - 1)]; return np.stack([nd.map_coordinates(c[..., i], q, order=1) for i in range(3)], 1)
@functools.lru_cache(8)
def cam_sem(nome, Z, cap, tr):
    """camadas de textura sem a faixa clara de borda."""
    O = {}
    for (v, p), (x0, y0, c, val) in estampa(nome, Z, tr)[0].items():
        M = sem_faixa(nome, v, cap, Z); H, W = c.shape[:2]; f = np.zeros((H, W), bool); a = M[max(0, y0):y0 + H, max(0, x0):x0 + W]; f[:a.shape[0], :a.shape[1]] = a; bom = val & ~f
        if (f & val).sum() > 20 and bom.sum() > 60: c = np.where(f[..., None] | ~val[..., None], difunde(c, bom, Z), c).astype(np.float32)
        O[v, p] = (x0, y0, c, val)
    return O
def amostra_chave(nome, cam, peca, xy, k, Z):
    """cor (sRGB) da chave k para pontos com indice de peca e xy na carta."""
    P = modelo(nome)[0]; r, y, v, esp = chaves(nome)[k]; out = np.full((len(xy), 3), np.nan)
    for i in np.unique(peca):
        m = peca == i; c = busca(cam, v, troca(P[i]) if esp else P[i], xy[m])
        if c is not None: out[m] = c
    return out
def par_atual(nome, yaw):
    """(indice do par, fracao t) das chaves que cercam a guinada."""
    T = pesos_chave(nome, yaw, "chaves"); q = np.where(T > 0)[0]; PA = pares_chave(nome)
    if len(q) == 1: return [n for n, (i, j) in enumerate(PA) if i == q[0]][0], 0.
    n = [n for n, (i, j) in enumerate(PA) if {i, j} == set(q.tolist())][0]; return n, float(T[PA[n][1]])
LONGE = {}
def viu(nome, cam, peca, xy, k, Z, r):
    """1 onde a vista mostrou de fato a peca, caindo a 0 longe disso (r = px da ficha): cor esticada de um canto visivel nao manda no resto da peca."""
    P = modelo(nome)[0]; _, _, v, esp = chaves(nome)[k]; out = np.full(len(xy), 1e-3)
    for i in np.unique(peca):
        q = (v, troca(P[i]) if esp else P[i])
        if q not in cam: continue
        x0, y0, _, val = cam[q]; id_ = (nome, id(cam)) + q
        if id_ not in LONGE: LONGE[id_] = np.pad(nd.distance_transform_edt(~np.pad(val, 60)), 0).astype(np.float32) / Z
        m = peca == i; D = LONGE[id_]; d = nd.map_coordinates(D, [np.clip(xy[m, 1] - y0 + 59.5, 0, D.shape[0] - 1), np.clip(xy[m, 0] - x0 + 59.5, 0, D.shape[1] - 1)], order=1); out[m] = np.maximum(smooth(r[1], r[0], d), 1e-3)
    return out
def cor_textura(nome, g, yaw, modo, cfg, cam, Z=4, flores=True):
    XY, W = cartas(nome, Z); m = g["ok"]; pc = g["peca"][m]; nk = XY.shape[1]; xy = interp(nome, g, XY.reshape(len(XY), -1)).reshape(-1, nk, 2); w = interp(nome, g, W); T = pesos_chave(nome, yaw, modo); D_ = interp(nome, g, dona(nome, Z))
    if cfg.get("viu_px"): D_ = D_ * np.stack([viu(nome, cam, pc, xy[:, q], q, Z, cfg["viu_px"]) for q in range(nk)], 1)
    d1, d2, mix, f = escolhe(nome, D_, T, cfg); C = np.zeros((len(pc), 3)); n = np.zeros(len(pc)); cor = np.full(xy.shape, 0.) if cfg.get("fluxo", 1) else None
    PA = pares_chave(nome); alvo = [par_atual(nome, yaw)] if modo == "chaves" else [(i, None) for i in range(nk)]
    if cor is not None and not (modo == "chaves" and alvo[0][1] == 0):
        Rg = registro(nome)
        for q, t in alvo:
            i, j = PA[q]; mm = np.ones(len(pc), bool) if t is not None else (((d1 == i) & (d2 == j)) | ((d1 == j) & (d2 == i))) & (f > .02)
            if not mm.any(): continue
            u = np.zeros((len(pc), 2)); u[mm] = interp(nome, g, Rg[q]["U"])[mm]; tt = np.full(len(pc), t) if t is not None else np.where(d1 == i, f, 1 - f)
            for p in np.unique(pc[mm]): z = np.where(mm & (pc == p))[0]; da, db = desloca(Rg[q], int(p), u[z], tt[z]); cor[z, i] += da; cor[z, j] += db
    lido = xy if cor is None else xy + cor
    for k in range(nk):
        for dn, a in ((d1, 1 - mix), (d2, mix)):
            q = (dn == k) & (a > 0)
            if q.any():
                c = amostra_chave(nome, cam, pc[q], lido[q, k], k, Z); sf = float(smooth(0, .12, 1 - T[k])) if modo == "chaves" and cfg.get("faixa_px") else 0.
                if sf > 0: c = c * (1 - sf) + amostra_chave(nome, cam_sem(nome, Z, cfg["faixa_px"], None), pc[q], lido[q, k], k, Z) * sf
                ok = np.isfinite(c[:, 0]); j = np.where(q)[0][ok]; C[j] += c[ok] * a[j][:, None]; n[j] += a[j]
    z = np.where(n == 0)[0]                                                # peca que nenhuma das chaves da vez mostra: usa a chave que melhor a ve
    for k in np.argsort(-w[z].mean(0)) if len(z) else ():
        z = z[n[z] == 0]
        if not len(z): break
        c = amostra_chave(nome, cam, pc[z], xy[z, k], k, Z); ok = np.isfinite(c[:, 0]); C[z[ok]] = c[ok]; n[z[ok]] = 1
    if MEDE is not None:                                                   # fantasma: pixel feito de duas chaves que discordam (dE > 8)
        z = np.where(mix > .1)[0]; ca, cb = (np.full((len(z), 3), np.nan) for _ in "ab")
        for k in range(nk):
            for dn, c_ in ((d1, ca), (d2, cb)):
                q = dn[z] == k
                if q.any(): c_[q] = amostra_chave(nome, cam, pc[z][q], lido[z[q], k], k, Z)
        ok = np.isfinite(ca[:, 0]) & np.isfinite(cb[:, 0]); MEDE["fantasma_pct"] = 100 * float((np.linalg.norm(rgb2lab(np.clip(ca[ok], 0, 1)[None]) - rgb2lab(np.clip(cb[ok], 0, 1)[None]), axis=-1) > 8).sum()) / len(pc) if len(z) else 0.
    out = np.zeros(g["peca"].shape + (3,)); out[m] = C / np.maximum(n, 1e-6)[:, None]; dono = np.full(g["peca"].shape, -1); dono[m] = d1; return out, dono, xy, w
def le_elem(e, xy):
    q = [xy[:, 1] - e["o"][1] - .5, xy[:, 0] - e["o"][0] - .5]; return nd.map_coordinates(e["sd"], q, order=1, mode="constant", cval=-9.), np.stack([nd.map_coordinates(e["cor"][..., i], q, order=1, mode="nearest") for i in range(3)], 1)
def unicos(nome):
    """UNICA: um so conjunto de flores; cada lugar do corpo fica com a flor da vista que a ve mais de frente, inteira."""
    por, _ = elementos(nome); Ch = chaves(nome); L = sorted([x for l in por for x in l], key=lambda x: -x["fr"] * (.3 if Ch[x["k"]][3] else 1)); ac = []
    for x in L:
        if x["fr"] < .12 or x["fr"] < .8 * max(x["todas"][k] * (.3 if Ch[k][3] else 1) for k in range(len(Ch)) if not Ch[k][3]): continue
        rx = np.sqrt(x["e"]["area"]) / 300 * .75
        if all(z["p"] != x["p"] or np.linalg.norm(z["pos"] - x["pos"]) > rx + np.sqrt(z["e"]["area"]) / 300 * .75 for z in ac): ac.append(x)
    return ac
def pinta_flores(nome, g, yaw, modo, cfg, c, xy, w, k, Z=4):
    m = g["ok"]; pc = g["peca"][m]; cor = c[m]; por, M = elementos(nome); esc = k / Z
    def poe(z, sd, cc): a = np.clip(sd * esc + .5, 0, 1)[:, None]; cor[z] = cor[z] * (1 - a) + cc * a
    if modo == "unica":
        for x in unicos(nome):
            z = np.where((pc == x["p"]) & (w[:, x["k"]] > .02))[0]; z = z[np.linalg.norm(xy[z, x["k"]] - x["e"]["c"], axis=1) < x["e"]["r"]]
            if len(z): poe(z, *le_elem(x["e"], xy[z, x["k"]]))
    else:
        q, t = par_atual(nome, yaw); i, j = pares_chave(nome)[q]; R = registro(nome)[q]; u = interp(nome, g, R["U"]); par = M[q]; inv = set(par.values()); fator = E0 / 300 / Z; ja = {}
        def cont(x, lado, f, tt, rho, z):
            G = R["G"].get(x["p"])
            if G is None or (tt == 0 and lado == 0 or tt == 1 and lado == 1) and rho == 1: return xy[z, x["k"]]
            x0, y0, XA, XB, _ = G; X = (XA, XB)[lado]; c0 = x["w"] @ R["U"][x["vi"]]; s = tt if lado == 0 else tt - 1; u2 = c0 + (u[z] - c0 - s * f) / rho; return xy[z, x["k"]] + grade(X, x0, y0, u2) - grade(X, x0, y0, u[z])
        for lado, L, T_ in ((0, por[i], t), (1, por[j], 1 - t)):
            for n, x in enumerate(L):
                cx = x["w"] @ R["U"][x["vi"]]; z0 = pc == x["p"]
                if lado == 0 and n in par:
                    y = por[j][par[n]]; f = y["w"] @ R["U"][y["vi"]] - cx if not x["e"].get("fixo") else np.zeros(2); r = max(x["e"]["r"], y["e"]["r"]) * fator * 1.5; z = np.where(z0 & (np.linalg.norm(u - cx - t * f, axis=1) < r) & (np.maximum(w[:, x["k"]], w[:, y["k"]]) > .01 if x["e"].get("fixo") else True))[0]
                    if not len(z): continue
                    if t == 0: poe(z, *le_elem(x["e"], xy[z, x["k"]])); continue
                    s1, c1 = le_elem(x["e"], cont(x, 0, f, t, 1, z)); s2, c2 = le_elem(y["e"], cont(y, 1, f, t, 1, z)); tm = smooth(.2, .8, t) if not x["e"].get("fixo") else smooth(.85, 1., t) if x["e"]["area"] >= y["e"]["area"] else smooth(0., .15, t)          # decalque: manda o desenho mais inteiro
                    if cfg.get("flor_troca") and not x["e"].get("fixo"):          # troca por regiao: uma frente atravessa a flor; cada ponto e de um desenho so (sem cor misturada, sem salto)
                        h = .5 + (u[z, 0] - cx[0] - t * f[0]) / (2 * max(x["e"]["r"], y["e"]["r"]) * fator); e_ = cfg["flor_troca"] / (2 * max(x["e"]["r"], y["e"]["r"]) * fator) * E0 / 300; tm = smooth(-e_, e_, smooth(0., 1., t) * (1 + 2 * e_) - e_ - np.clip(h, 0, 1))
                        poe(z, (1 - tm) * s1 + tm * s2, (1 - tm[:, None]) * c1 + tm[:, None] * c2); continue
                    poe(z, (1 - tm) * s1 + tm * s2, (1 - tm) * c1 + tm * c2); continue
                if lado == 1 and n in inv: continue
                outro = x["todas"][j if lado == 0 else i]; ini = .5
                for n2, y in enumerate(por[i] + por[j]):                       # sem colisao, a flor que sai so encolhe depois que a que entra cresceu
                    if y is not x and y["p"] == x["p"] and np.linalg.norm(y["pos"] - x["pos"]) < .75 * (np.sqrt(x["e"]["area"]) + np.sqrt(y["e"]["area"])) / 300 * .8 + .012: ini = .22; break
                rho = 1. if outro < .12 or x["e"].get("fixo") else float(1 - smooth(ini, ini + .28, T_))
                if rho < .05 or (lado == 1 and T_ >= 1 - 1e-6 and outro >= .12): continue
                if T_ >= 1 - 1e-6: continue
                r = x["e"]["r"] * fator * 1.5; z = np.where(z0 & (np.linalg.norm(u - cx, axis=1) < r) & (w[:, x["k"]] > .01))[0]
                if len(z): poe(z, *le_elem(x["e"], cont(x, lado, 0., T_ if lado == 0 else 1 - T_, rho, z)))
    c[m] = cor; return c
def pinta(nome, yaw, altura=300, S=None, modo="chaves", cfg=None, exp=None, sem=(), enq=None, tex=None):
    cfg = cfg or config(nome); tx = tex or cfg.get("tex", {}); S = S or max(2, int(np.ceil(1200 / altura))); E = altura * S; k = E / 300
    if enq is None: H, L = int(np.ceil(1.08 * E / S)) * S, int(np.ceil(.56 * E / S)) * S; q = dict(W=L, H=H, cx=L / 2, cy=H - .05 * E, escala=E, pitch=None)
    else: q = enq
    g = bruto(nome, yaw, q["escala"], q["W"], q["H"], q["cx"], q["cy"], q["pitch"], True, cfg["limpa_px"] * k); tr = tx.get("tira_px"); cam = estampa(nome, 4, None if tr == config(nome).get("tex", {}).get("tira_px") else tr)[0]; c, dono, xy_, w_ = cor_textura(nome, g, yaw, modo, tx, cam)
    if "flores" not in sem: c = pinta_flores(nome, g, yaw, modo, tx, c, xy_, w_, k)
    lin = s2l(c); a = g["ok"].astype(np.float32)
    P, V_, *_ = modelo(nome); pos = np.zeros(c.shape, np.float32); pos[g["ok"]] = interp(nome, g, V_); T = Tela(dict(peca=g["peca"], profundidade=g["Z"], normal=np.zeros_like(pos), pos=pos, pecas=P), k, yaw); T.dono = dono
    if "linha" not in sem:
        if modo == "chaves" and tx.get("contorno", "chave") == "chave":
            la = tx.get("anel_px", 2.8); cap = tx.get("faixa_px", 0.) if len(np.where(pesos_chave(nome, yaw, modo) > 0)[0]) > 1 else 0.; B = bordas(g["peca"], pos, k, max(la, cap + .5)); cc, ok, _, fx = cor_contorno(nome, B, pos, k, pesos_chave(nome, yaw, modo), tx=tx); y, x = B[:, 0].astype(int), B[:, 1].astype(int); w = (np.maximum(smooth(la * k, (la - tx.get("anel_mistura", .6)) * k, B[:, 2]), fx) * ok)[:, None]; lin[y, x] = s2l(l2s(lin[y, x]) * (1 - w) + cc * w)
        else: lin = contornos(T, cfg, tx, lin)
    if "rosto" not in sem and tx.get("rosto_vetor", 1):
        from tex.face import pinta_rosto
        lin = s2l(np.clip(pinta_rosto(nome, l2s(np.clip(lin, 0, None)), g["peca"], yaw, {**q, "pitch": g["pitch"]}, exp), 0, 1))
    if tx.get("oculos") and "oculos" not in sem: from tex.oculos import veste; lin, a = veste(nome, lin, a, g, yaw, q, k)
    return lin, a, T
def contornos(T, cfg, tx, lin):
    """linhas de fronteira e rim: por regra, seguem a silhueta de cada angulo."""
    k = T.k; mats, mp = cfg["materiais"], cfg["pecas"]; nomes = [mp.get(p, mp["_"]) for p in T.pecas]; tab = lambda q: np.array([s2l(hx(mats[n][q])) for n in nomes] + [[0, 0, 0]])[T.peca]; num = lambda q: np.array([mats[n].get(q, 0.) for n in nomes] + [0.])[T.peca]; gr = tx.get("ganho_rim", 1.)
    c = cfg["rim"]; d, ix = nd.distance_transform_edt(np.pad(T.fig, 1), return_indices=True); d = d[1:-1, 1:-1]; ny = (ix[0][1:-1, 1:-1] - 1 - T.yy) / np.maximum(d, 1); nx = (ix[1][1:-1, 1:-1] - 1 - T.xx) / np.maximum(d, 1); lado = nx * c["dir"][0] - ny * c["dir"][1]; f = np.where(lado > c["corte"], num("rim"), num("rim_dir")) * gr; w = c["larg_px"] * k; f = np.clip(f * (1 - smooth(w * .6, w * 1.3, d)), 0, 1); lin = s2l(l2s(lin) * (1 - f[..., None]) + l2s(tab("rim_cor")) * f[..., None])
    R = cfg["linhas"]; a = R["fundo"]["_"] * np.clip(R["fundo_larg_px"] * k - d + 1, 0, 1); lin = s2l(l2s(lin) * (1 - a[..., None]) + hx(R["fundo_cor"]) * a[..., None])
    E = Pt.pares(T, cfg); w = R["larg_px"] * k; d, ix = nd.distance_transform_edt(E <= .02, return_indices=True); a = E[ix[0], ix[1]] * np.clip(w * .62 - d + .5, 0, 1) * ((T.peca == T.peca[ix[0], ix[1]]) | (d < w * .35)) * T.fig; tinta = tab("base") * np.array(R["tinta"]); return s2l(l2s(lin) * (1 - a[..., None]) + l2s(tinta) * a[..., None])
def saida(lin, a, S, cfg, k):
    c = {**cfg, "acabamento": cfg.get("tex", {}).get("acabamento", {"sigma_px": .3, "nitidez": .3})}; return Pt.reduzir(lin, a, S, c, min(k, 1.))
def render(nome, yaw, altura=300, S=None, modo="chaves", **kw):
    cfg = kw.pop("cfg", None) or config(nome); S = S or max(2, int(np.ceil(1200 / altura))); lin, a, T = pinta(nome, yaw, altura, S, modo, cfg, **kw); return saida(lin, a, S, cfg, altura / 300)
