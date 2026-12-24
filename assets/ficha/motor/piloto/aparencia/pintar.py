"""Shader: G-buffer -> RGBA. Dois tons por regra, linha em px da ficha, rim preso a tela, desenho preso ao repouso, rosto vetorial."""
from base import *
import rosto as Rosto
def pares(T, cfg):
    """arestas entre pecas e degraus de profundidade -> alfa por aresta e lado."""
    R = cfg["linhas"]; g = cfg["grupo_linha"]; I = T.peca; n = len(T.pecas); G = [g.get(p, p) for p in T.pecas]
    A = np.zeros((n + 1, n + 1), np.float32)
    for i in range(n):
        for j in range(n):
            if i == j: continue
            a, b = sorted((G[i], G[j])); A[i, j] = min(1, R["pares"].get(f"{a}|{b}", R["sem_par"] if a != b else R["mesmo_grupo"]) * R.get("ganho_pares", 1.))
    E = np.zeros(I.shape, np.float32)
    for ax in (0, 1):
        a = np.s_[:-1, :] if ax == 0 else np.s_[:, :-1]; b = np.s_[1:, :] if ax == 0 else np.s_[:, 1:]
        ia, ib = I[a], I[b]; e = np.where(ia != ib, A[ia, ib], 0); dz = np.abs(T.Z[a] - T.Z[b]); d0 = np.abs(np.diff(T.Z, axis=ax)); dz = dz - np.minimum(np.roll(d0, 2, ax), np.roll(d0, -2, ax)) * 1.5 - np.maximum(np.minimum(np.roll(d0, 1, ax), 9) * 0, 0); lim = R["degrau_A"]
        e = np.maximum(e, np.where((ia == ib) & (ia >= 0) & (dz > lim), R["degrau_alfa"], 0)); fr = np.where(T.Z[a] > T.Z[b], 0, 1)            # aresta fica no lado da frente
        E[a] = np.maximum(E[a], np.where((fr == 0) | (ib < 0), e, 0)); E[b] = np.maximum(E[b], np.where(((fr == 1) | (ia < 0)) & (ib >= 0), e, 0))
    return E
def projetada(T, cfg):
    """sombra projetada em espaco de tela: marcha na direcao da luz contra o buffer de profundidade."""
    c = cfg["luz"]["projetada"]; L = np.array(c["dir"], float); esc = 300 * T.k; S = np.zeros(T.fig.shape, bool); n = 40; g = cfg["grupo_linha"]
    gs_ = sorted({g.get(p, p) for p in T.pecas}); G = np.array([gs_.index(g.get(p, p)) for p in T.pecas] + [-1]); gi = G[T.peca]; rec = np.isin(T.peca, [T.id(p) for p in T.pecas if p not in c["nao_recebe"]]); faz = np.isin(T.peca, [T.id(p) for p in T.pecas if p not in c["nao_faz"]])
    for t in np.linspace(.004, c["alcance_A"], n):
        dx, dy = int(round(t * L[0] / L[2] * esc)), int(round(-t * L[1] / L[2] * esc)); 
        if abs(dy) >= T.h or abs(dx) >= T.w: break
        Zs = np.full(T.fig.shape, -9., np.float32); gs = np.full(T.fig.shape, -1); f = np.zeros(T.fig.shape, bool); y0, y1, x0, x1 = max(0, -dy), min(T.h, T.h - dy), max(0, -dx), min(T.w, T.w - dx)
        o = np.s_[y0:y1, x0:x1]; q = np.s_[y0 + dy:y1 + dy, x0 + dx:x1 + dx]; Zs[o] = T.Z[q]; gs[o] = gi[q]; f[o] = faz[q]
        S |= f & (Zs > T.Z + t + c["folga_A"]) & (gs != gi)
    return S & T.fig & rec
def oclusao(T, cfg):
    """membro de tras escurece perto do membro da frente (perna sobre perna): distancia na tela ate a peca-irma mais proxima da camera."""
    c = cfg["luz"]["oclusao"]; S = np.zeros(T.fig.shape, bool)
    for a, b in c["pares"]:
        ma, mb = T.m(*a), T.m(*b)
        if not ma.any() or not mb.any(): continue
        if np.median(T.Z[ma]) > np.median(T.Z[mb]): ma, mb = mb, ma
        dz = np.median(T.Z[mb]) - np.median(T.Z[ma]); r = c["raio_A"] * smooth(c["dz"][0], c["dz"][1], dz) * 300 * T.k; S |= ma & (nd.distance_transform_edt(~mb) < r)
    return S
def atributos(T, m, Ns, s, k):
    """variaveis do degrade: normal na tela, altura no repouso, distancia da silhueta (px da ficha), sombra. As mesmas em todos os angulos."""
    n = Ns[m]; y = T.P[m][:, 1]; y = (y - .5) * 2; e = np.exp(-T.dsil[m] / (3. * k)); q = s[m].astype(float); o = np.ones(len(n))
    return np.c_[o, n[:, 0], n[:, 1], n[:, 2], n[:, 0] * n[:, 1], n[:, 0] ** 2, n[:, 1] ** 2, y, y * y, y * n[:, 0], e, e * n[:, 0], e * n[:, 1], q, q * n[:, 0], q * n[:, 1], q * y]
def degrade(T, cfg, lin, Ns, s, k, livre):
    """soma um desvio suave de cor por grupo de peca: regressao unica ajustada nas 5 vistas juntas (calibrar_degrade.py)."""
    D = cfg.get("degrade") or {}; g = cfg["grupo_linha"]; c = l2s(lin)
    for i, p in enumerate(T.pecas):
        w = D.get(g.get(p, p)); m = (T.peca == i) & livre
        if w is None or not m.any(): continue
        c[m] = np.clip(c[m] + np.clip(atributos(T, m, Ns, s, k) @ np.array(w), -cfg.get("degrade_max", .12), cfg.get("degrade_max", .12)), 0, 1)
    return s2l(c)
def barras(T, cfg, manch):
    """vies a distancia constante (px da ficha) da barra da peca; nao desenha onde outra peca cobre a barra."""
    for p, c in cfg.get("barras", {}).items():
        m = T.m(p); cols = np.where(m.any(0))[0]
        if len(cols) < 5: continue
        yb = T.h - 1 - np.argmax(m[::-1][:, cols], 0); ab = np.minimum(yb + 1, T.h - 1); cob = (T.peca[ab, cols] >= 0) & (T.Z[ab, cols] > T.Z[yb, cols]); yb = nd.gaussian_filter1d(yb.astype(float), .8 * T.k, mode="nearest")
        d = np.full(T.w, 1e9); d[cols] = np.where(cob, 1e9, yb); d = (d[None] - T.yy) / T.k; f = m & (d >= c["de"]) & (d <= c["ate"]); perto = m & (d < c["limpa"])
        for q in manch: manch[q] = manch[q] & ~(perto if q == c["classe"] else f)
        manch[c["classe"]] = manch.get(c["classe"], np.zeros_like(m)) | f; T.barra = getattr(T, "barra", np.zeros_like(m)) | f
def pintar(T, cfg, des=None, exp=None, sem=()):
    if des is not None and "repinta" not in sem and not hasattr(T, "peca0"): des.repinta(T)
    k = T.k; I = T.peca; mats = cfg["materiais"]; mp = cfg["pecas"]; nomes = list(mats); M = np.full(I.shape, -1)
    for i, p in enumerate(T.pecas): M[I == i] = nomes.index(mp.get(p, mp["_"]))
    manch = des.manchas(T) if des is not None and "manchas" not in sem else {}
    if "manchas" not in sem: barras(T, cfg, manch)
    for cl, m in manch.items():
        if cl in mats: M[m] = nomes.index(cl)
    tab = lambda q: np.array([s2l(hx(mats[n][q])) for n in nomes] + [[0, 0, 0]]); num = lambda q, d=0.: np.array([mats[n].get(q, d) for n in nomes] + [0.])
    base, som, cla = tab("base")[M], tab("sombra")[M], tab("claro")[M]; lin = base.copy(); L = cfg["luz"]
    # sombra: normal suavizada + projetada + desenhada
    Ns = suaviza_na_peca(T.N.astype(np.float32), I, L["suaviza_px"] * k); Ns /= np.linalg.norm(Ns, axis=-1, keepdims=True) + 1e-6; l = np.array(L["dir"], float); l /= np.linalg.norm(l); nl = Ns @ l
    lim = np.array([cfg["limiar"].get(p, cfg["limiar"].get(mp.get(p, "_"), cfg["limiar"]["_"])) for p in T.pecas] + [-9.])[I]; s = nl < lim
    if "projetada" not in sem: s |= projetada(T, cfg)
    if "oclusao" in L and "projetada" not in sem: s |= oclusao(T, cfg)
    if "sombra" in manch: s = s | manch["sombra"]
    if hasattr(T, "barra"): s = s & ~T.barra
    if "sombra" not in sem: lin[s] = som[s]
    if "claro" in manch: q = manch["claro"] & ~s if cfg.get("claro_so_na_luz", 0) else manch["claro"]; lin[q] = cla[q]
    if "linha" not in sem and "escuro" in manch: q = manch["escuro"]; lin[q] = som[q] * .45
    # rim: faixa junto a silhueta e aos grandes degraus, esquerda/topo da tela
    if "rim" not in sem:
        c = cfg["rim"]; ap = np.pad(T.fig, 1); d, ix = nd.distance_transform_edt(ap, return_indices=True); d = d[1:-1, 1:-1]; ny = (ix[0][1:-1, 1:-1] - 1 - T.yy) / np.maximum(d, 1); nx = (ix[1][1:-1, 1:-1] - 1 - T.xx) / np.maximum(d, 1); lado = nx * c["dir"][0] - ny * c["dir"][1]
        f = np.where(lado > c["corte"], num("rim")[M], num("rim_dir")[M]); w = c["larg_px"] * k; f = f * (1 - smooth(w * .6, w * 1.3, d))
        lin = s2l(l2s(lin) * (1 - f[..., None]) + l2s(tab("rim_cor")[M]) * f[..., None])
    T.dsil = nd.distance_transform_edt(np.pad(T.fig, 1))[1:-1, 1:-1]; livre = T.fig.copy()
    for q in ("flor_v", "flor_l", "folha", "vermelho_tecido"):
        if q in manch: livre &= ~manch[q]
    if "degrade" not in sem: lin = degrade(T, cfg, lin, Ns, s, k, livre)
    T.aux = (Ns, s, livre)
    # linha
    tinta = base * np.array(cfg["linhas"]["tinta"])
    if des is not None and "decalques" not in sem: lin = des.decalques(T, lin, s, M, nomes, som / np.maximum(base, 1e-4))
    if "rosto" not in sem: lin = Rosto.pele(T, cfg, lin, s, exp)
    if "linha" not in sem:
        R = cfg["linhas"]; d = nd.distance_transform_edt(np.pad(T.fig, 1))[1:-1, 1:-1]; a = R["fundo"]["_"] * np.clip(R["fundo_larg_px"] * k - d + 1, 0, 1); lin = s2l(l2s(lin) * (1 - a[..., None]) + hx(R["fundo_cor"]) * a[..., None])
        E = pares(T, cfg); w = cfg["linhas"]["larg_px"] * k; d, ix = nd.distance_transform_edt(E <= .02, return_indices=True); a = E[ix[0], ix[1]] * np.clip(w * .62 - d + .5, 0, 1); same = (I == I[ix[0], ix[1]]) | (d < w * .35); a = a * same * T.fig
        if des is not None and "tracos" not in sem: c2, _ = des.tracos(T).cobre(T); a = np.maximum(a, c2 * T.fig)
        lin = s2l(l2s(lin) * (1 - a[..., None]) + l2s(tinta) * a[..., None])
    if "rosto" not in sem: lin = Rosto.tracos(T, cfg, lin, exp)
    return lin, T.fig.astype(np.float32)
def reduzir(lin, a, S, cfg, k_saida):
    """media por bloco em luz linear, alfa premultiplicado; acabamento opcional da ficha (PSF + leve nitidez, em px da ficha)."""
    h, w = a.shape[0] // S * S, a.shape[1] // S * S; f = lambda x: x[:h, :w].reshape(h // S, S, w // S, S, -1).mean((1, 3)); al = f(a)[..., 0]; c = f(l2s(lin) * a[..., None]) / np.maximum(al, 1e-4)[..., None]
    p = cfg["acabamento"]
    if p["sigma_px"] > 0:
        def g(x, s): w_ = nd.gaussian_filter(al, s) + 1e-4; return np.dstack([nd.gaussian_filter(x[..., i] * al, s) / w_ for i in range(3)])
        b = g(c, p["sigma_px"] * k_saida); c = b + p["nitidez"] * (b - g(b, 1. * k_saida))
    return np.dstack([np.clip(c, 0, 1), al])
