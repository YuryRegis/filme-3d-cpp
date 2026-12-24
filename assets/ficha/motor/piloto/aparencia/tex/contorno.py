"""Contorno desenhado: na chave, o traco vive em coordenadas da SILHUETA (par de pecas, lugar no corpo, lado, distancia a borda), nao da superficie. Assim ele acompanha a silhueta em
qualquer angulo e nao escorrega para dentro da figura. Entre chaves, os dois perfis do MESMO ponto do contorno sao interpolados (espessura e cor mudam; o traco nao duplica)."""
from tex.camadas import *
def bordas(peca, pos, k, larg):
    """para cada pixel a menos de larg px da ficha da fronteira da sua peca: distancia, normal suave p/ fora, pe da borda, peca vizinha."""
    H, W = peca.shape; O = []
    for i in np.unique(peca[peca >= 0]):
        y, x = np.where(peca == i); a = int(3 * k) + 3; y0, y1, x0, x1 = max(0, y.min() - a), min(H, y.max() + a + 1), max(0, x.min() - a), min(W, x.max() + a + 1); m = np.pad(peca[y0:y1, x0:x1] == i, 1); d, ix = nd.distance_transform_edt(m, return_indices=True); g = nd.gaussian_filter(m.astype(np.float32), .8 * k); gy, gx = np.gradient(g); q = m & (d <= larg * k)
        yy, xx = np.where(q); dd = d[q]; oy, ox = ix[0][q], ix[1][q]; u = np.c_[ox - xx, oy - yy] / dd[:, None]; fx, fy = np.round(ox - u[:, 0] * 1.).astype(int), np.round(oy - u[:, 1] * 1.).astype(int); n = -np.c_[gx[oy, ox], gy[oy, ox]]; nn = np.linalg.norm(n, axis=1); n = np.where(nn[:, None] > 1e-5, n / np.maximum(nn, 1e-5)[:, None], u)
        ok = m[fy, fx]; fy, fx = np.where(ok, fy, yy), np.where(ok, fx, xx); Y, X = np.clip(oy - 1 + y0, 0, H - 1), np.clip(ox - 1 + x0, 0, W - 1); fora = (oy - 1 + y0 != Y) | (ox - 1 + x0 != X); j = np.where(fora, -1, peca[Y, X]); O.append(np.c_[yy - 1 + y0, xx - 1 + x0, dd - .5, n, fy - 1 + y0, fx - 1 + x0, np.full(len(yy), i), j])
    return np.concatenate(O)
PESO = np.array([.35, 1., .35]); LN = .05
def traco_id(P, V_, i, pos, n): return np.c_[pos * PESO, n * LN]
@functools.lru_cache(12)
@disco
def ficha_anel(nome, v, Z=4, sem=False):
    """ficha lida pelo contorno; sem=True tira os decalques (entre chaves eles sao desenhados inteiros por cima do pano, o anel nao pode repeti-los)."""
    rgb, _ = ficha_limpa(nome, v, Z)
    if not sem or not config(nome)["tex"].get("decalques"): return rgb
    from tex.flores import estampa
    out = rgb; fi = alinha_hr(nome, v, Z)[1]; P = modelo(nome)[0]
    for e in estampa(nome, Z)[1]:
        if not e.get("fixo") or e["v"] != v: continue
        m = np.zeros(fi.shape, bool); (x, y), s = e["o"], e["sd"]; h, w = min(s.shape[0], fi.shape[0] - y), min(s.shape[1], fi.shape[1] - x); m[y:y + h, x:x + w] = s[:h, :w] > -1.2 * Z; u = fi == P.index(e["p"]); val = u & ~m & (nd.distance_transform_edt(u) > 1.6 * Z); q = m & u; out = out.copy(); out[q] = preenche(rgb, val, 1.2 * Z)[q]
    return out
@functools.lru_cache(80)
@disco
def so_peca(nome, v, p, Z=4, sem=False):
    """(ficha continuada so com a propria peca, distancia em px da ficha ate a peca desenhada)."""
    rgb = ficha_anel(nome, v, Z, sem); g, fi = alinha_hr(nome, v, Z); m = fi == modelo(nome)[0].index(p)
    if m.sum() < 40: return None
    e = nd.distance_transform_edt(m); return preenche(rgb, m & (e > min(2.6 * Z, .6 * e.max())), .8 * Z).astype(np.float32), np.maximum(nd.distance_transform_edt(~m) / Z, 50 * smooth(.7, 1.2, nd.distance_transform_edt(fi < 0) / Z)).astype(np.float32)          # fundo da ficha nunca entra no modelo
def gruda(fi, i, j, xy, n, lim):
    """desloca o pe do contorno do modelo para a borda DESENHADA da mesma peca (par i|j quando existe)."""
    m = fi == i
    if m.sum() < 40: return xy
    b = m & ~nd.binary_erosion(m); viz = nd.grey_dilation(np.where(m, -9, fi), 3) if j is not None and j >= 0 else None
    if viz is not None and (b & (nd.binary_dilation(fi == j, iterations=2))).sum() > 12: b &= nd.binary_dilation(fi == j, iterations=2)
    y, x = np.where(b); d, ix = cKDTree(np.c_[x + .5, y + .5]).query(xy); lim = np.where(fi[np.clip(xy[:, 1].astype(int), 0, fi.shape[0] - 1), np.clip(xy[:, 0].astype(int), 0, fi.shape[1] - 1)] < 0, 3.5 * lim, lim); D = np.c_[x + .5, y + .5][ix] - xy; ok = d < lim; D[~ok] = 0; K = min(25, len(xy)); _, q = cKDTree(xy).query(xy, k=K); D = np.median(D[q], 1) if K > 1 else D; return xy + D
@functools.lru_cache(8)
@disco
def perfis(nome, Z=4, cola=0.):
    """biblioteca por vista: arvore por (peca, vizinha) dos pes de borda, com xy e normal no quadro da ficha."""
    P, V_, *_ = modelo(nome); L = {}
    for v in RV:
        g, fi = alinha_hr(nome, v, Z); pos = np.zeros(g["peca"].shape + (3,)); pos[g["ok"]] = interp(nome, g, V_); B = bordas(g["peca"], pos, Z, 1.2 / Z); y, x = B[:, 5].astype(int), B[:, 6].astype(int)
        for i in np.unique(B[:, 7]).astype(int):
            for j in list(np.unique(B[B[:, 7] == i, 8]).astype(int)) + [None]:
                m = (B[:, 7] == i) & ((B[:, 8] == j) if j is not None else True)
                if m.sum() < 6: continue
                L[v, P[i], None if j is None else P[j] if j >= 0 else ""] = (cKDTree(traco_id(P, V_, i, pos[y[m], x[m]], B[m, 3:5])), np.c_[x[m] + .5, y[m] + .5], B[m, 3:5], gruda(fi, i, j, np.c_[x[m] + .5, y[m] + .5], B[m, 3:5], cola * Z) - np.c_[x[m] + .5, y[m] + .5], nd.gaussian_filter((fi < 0).astype(np.float32), .3 * Z)[y[m], x[m]])
    return L
@functools.lru_cache(4)
@disco
def mostra(nome, Z=4):
    """quanto cada chave mostra cada peca (0..1, area desenhada contra a maior): chave que so ve uma lasca quase nao opina."""
    P = modelo(nome)[0]; A = {v: np.bincount(alinha_hr(nome, v, Z)[1].ravel() + 9, minlength=len(P) + 9)[9:] for v in RV}; M = np.array([[A[v][P.index(troca(p) if esp else p)] if (troca(p) if esp else p) in P else 0 for p in P] for r, y, v, esp in chaves(nome)], float); return .04 + .96 * smooth(.12, .6, M / np.maximum(M.max(0), 1))
def alisa(p, n, X, peso, raio, it=3, K=28):
    """X(p) ao longo do contorno: regressao linear local robusta (vizinhos na tela com normal parecida). -> valor e derivada em cada pe."""
    q = np.c_[p / raio, n * 1.6]; passo = max(1, len(p) // 6000); a = np.arange(0, len(p), passo); K = min(K, len(a)); esp = max(1, int(len(a) / 1)); d, ix = cKDTree(q[a]).query(q, k=K, distance_upper_bound=2.2); ok = np.isfinite(d); ix = np.where(ok, ix, 0); g = np.where(ok, np.exp(-d ** 2), 0) * peso[a][ix]; dp = (p[a][ix] - p[:, None]) / raio; Y = X[a][ix]; M = np.concatenate([np.ones(dp.shape[:2] + (1,)), dp], 2); w = g + 1e-12
    for _ in range(it):
        H = np.einsum("nki,nk,nkj->nij", M, w, M) + np.diag([1e-6, .05, .05]) * (w.sum(1)[:, None, None] + 1e-9); B = np.linalg.solve(H, np.einsum("nki,nk,nkc->nic", M, w, Y)); r = np.linalg.norm((Y - np.einsum("nki,nic->nkc", M, B))[..., :2], axis=2); esc = np.maximum(np.einsum("nk,nk->n", w, r) / np.maximum(w.sum(1), 1e-9), .6)[:, None]; w = g / (1 + (r / esc) ** 2) + 1e-12
    return B[:, 0], B[:, 1:] / raio
@functools.lru_cache(12)
def fundo_ficha(nome, v, Z=4): return nd.gaussian_filter((alinha_hr(nome, v, Z)[1] < 0).astype(np.float32), .4 * Z)
PROF = np.arange(.25, 12.01, .25)
@functools.lru_cache(12)
@disco
def luz(nome, v, Z=4):
    """mapa 0..1: ponto bem mais claro que o miolo da PROPRIA peca (luz de borda desenhada)."""
    rgb = ficha_limpa(nome, v, Z)[0]; fi = alinha_hr(nome, v, Z)[1]; L = nd.gaussian_filter(rgb2lab(np.clip(rgb, 0, 1))[..., 0], .25 * Z); O = np.zeros(L.shape, np.float32)
    for i in np.unique(fi[fi >= 0]):
        m = fi == i; d = nd.distance_transform_edt(m) / Z
        if m.sum() < 300 * Z: continue
        base = np.median(L[m & (d > min(3, .4 * d.max()))]); t = max(6., .45 * (np.percentile(L[m & (d < 7) & (d > 1)], 95) - base)); l_ = smooth(t - 2, t + 2, L[m] - base)
        if (l_ > .5).mean() < .25: O[m] = l_                                 # claro demais em area e material de outra cor (biqueira, sola), nao luz
    return O
def largura(le, xy, n, cap):
    """fim (px da ficha) da faixa clara que encosta na borda, por pe; 0 = nao ha faixa, ou ela nao termina antes de cap (ai e mecha, fica na textura)."""
    pr = PROF[PROF <= cap + 1]; A = np.stack([le(xy - n * d) for d in pr], 1) > .5; ini = np.where(A[:, pr <= 3.2].any(1), A.argmax(1), 0); tem = A[:, pr <= 3.2].any(1); dep = (np.arange(len(pr))[None] > ini[:, None]) & ~A; fim = np.where(dep.any(1), dep.argmax(1), len(pr) - 1); return np.where(tem & (pr[fim] <= cap) & (pr[fim] > 1.5), pr[fim], 0.)
def suaviza(p, w, raio, K=24):
    """mediana ao longo da borda: a faixa nao pisca de pe em pe."""
    d, ix = cKDTree(p).query(p, k=min(K, len(p)), distance_upper_bound=raio); ix = np.where(np.isfinite(d), ix, np.arange(len(p))[:, None]); w = np.median(w[ix], 1); return w[ix].mean(1)
@functools.lru_cache(12)
@disco
def sem_faixa(nome, v, cap, Z=4):
    """mascara, na ficha, dos pontos da faixa clara de borda (a que passa a andar com a silhueta)."""
    fi = alinha_hr(nome, v, Z)[1]; Lz = luz(nome, v, Z); O = np.zeros(fi.shape, bool)
    for i in np.unique(fi[fi >= 0]):
        m = fi == i
        if m.sum() < 300 * Z or not (Lz[m] > .5).any(): continue
        d, ix = nd.distance_transform_edt(m, return_indices=True); g = nd.gaussian_filter(m.astype(np.float32), 1.5 * Z); gy, gx = np.gradient(g); b = m & (d <= 1.01); y, x = np.where(b); n = -np.c_[gx[y, x], gy[y, x]]; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9; xy = np.c_[x, y].astype(float)
        w = suaviza(xy, largura(lambda q: nd.map_coordinates(Lz * m, [q[:, 1], q[:, 0]], order=1), xy, n * Z, cap) * (nd.map_coordinates(fundo_ficha(nome, v, Z), [xy[:, 1] + n[:, 1] * 1.5 * Z, xy[:, 0] + n[:, 0] * 1.5 * Z], order=1, mode="nearest") > .4), 2.5 * Z); W = np.zeros(fi.shape); W[b] = w; Y, X = np.where(m & (d <= (cap + 1) * Z)); _, q = cKDTree(xy).query(np.c_[X, Y]); O[Y, X] = (w[q] > 1.5) & (d[Y, X] <= (w[q] + .9) * Z)
    return O
def cor_contorno(nome, B, pos, k, T, Z=4, K=3, tx={}):
    """cor do anel de contorno para os pixels B. A correspondencia pe -> ficha e achada por pe e ALISADA ao longo da borda: vizinhos leem vizinhos, o traco nao picota."""
    P = modelo(nome)[0]; L = perfis(nome, Z, tx.get('anel_gruda', 3.)); fp = tx.get('anel_peca', .25); ex = tx.get('anel_expo', 4.); Ch = chaves(nome); Q = mostra(nome, Z); C = np.zeros((len(B), 3)); S = np.zeros(len(B)); W_ = pos.shape[1]; cod = (B[:, 7] * 100 + B[:, 8] + 1).astype(int); dist = np.zeros(len(B)); raio = tx.get('anel_alisa', 2.5) * k; topo = max(T[c] for c in range(len(T))); cap = tx.get("faixa_px", 0.); la = tx.get("anel_px", 2.8); FX = np.zeros(len(B)); mist = float(smooth(0, .12, 1 - topo))
    for q in np.unique(cod):
        m = np.where(cod == q)[0]; pid = B[m, 5].astype(int) * W_ + B[m, 6].astype(int); up, inv = np.unique(pid, return_inverse=True); f1 = np.zeros(len(up), int); f1[inv] = np.arange(len(m)); fy, fx = up // W_, up % W_; p = np.c_[fx, fy].astype(float) + .5; ns = np.stack([np.bincount(inv, B[m, 3 + z], len(up)) for z in range(2)], 1); ns /= np.linalg.norm(ns, axis=1)[:, None] + 1e-9; nl = alisa(p, ns, np.c_[ns, ns[:, :1] * 0], np.ones(len(p)), raio, 1)[0][:, :2] if len(p) > 8 else ns; nl /= np.linalg.norm(nl, axis=1)[:, None] + 1e-9
        pix = np.c_[B[m, 1], B[m, 0]] + .5; pe = pix + nl[inv] * B[m, 2:3]; dt = pe - p[inv]; dt = dt * np.minimum(1, 3 * k / (np.linalg.norm(dt, axis=1)[:, None] + 1e-9)); dd = B[m, 2][:, None] * Z / k
        AC = []
        for c in np.where(T > 1e-9)[0]:
            r, yw, v, esp = Ch[c]; i0, j = P[q // 100], (q % 100) - 1; j = P[j] if j >= 0 else ""; i, j = (troca(i0), troca(j)) if esp else (i0, j); e = L.get((v, i, j)) or L.get((v, i, None))
            if e is None: continue
            sem = bool(T[c] < .97); sp = so_peca(nome, v, i, Z, sem) if fp else None; folga = fp + next((x for a, x in tx.get("anel_folga", {}).items() if i.startswith(a)), 6) * smooth(.7, 1., T[c]) ** 2                 # o que a ficha mostra de OUTRA peca cresce da borda ao chegar na chave
            if fp and sp is None: continue                               # a ficha nao mostra esta peca nesta chave: a chave nao opina
            pp, n = pos[fy, fx].copy(), ns.copy()
            if esp: pp[:, 0] *= -1; n[:, 0] *= -1
            d, ix = e[0].query(traco_id(P, None, None, pp, n), k=1); solta = np.maximum(1 - smooth(.75, 1., T[c]), smooth(.45, .8, e[4][ix])); X = np.c_[e[1][ix] + solta[:, None] * e[3][ix], e[2][ix], d]; J = np.zeros((len(p), 2, 5))
            if len(p) > 8:
                Xl, Jl = alisa(p, ns, X, np.exp(-(d / .03) ** 2) + 1e-3, raio); a = smooth(.0, .12, 1 - T[c]); X = X * (1 - a) + Xl * a; J = Jl * a             # na chave a correspondencia ja e exata
            wf = np.zeros(len(p))
            if cap and mist > 0 and len(p) > 8:
                nn_ = X[:, 2:4] / (np.linalg.norm(X[:, 2:4], axis=1)[:, None] + 1e-9); Lz = luz(nome, v, Z); wf = suaviza(p, largura(lambda q: nd.map_coordinates(Lz, [q[:, 1] - .5, q[:, 0] - .5], order=1, mode="nearest"), X[:, :2], nn_ * Z, cap) * (nd.map_coordinates(fundo_ficha(nome, v, Z), [X[:, 1] + nn_[:, 1] * 1.5 * Z, X[:, 0] + nn_[:, 0] * 1.5 * Z], order=1, mode="nearest") > .4), 2.5 * k)
            fd = np.zeros(len(p))
            if q % 100 > 0 and cap and mist > 0:
                nf = X[:, 2:4] / (np.linalg.norm(X[:, 2:4], axis=1)[:, None] + 1e-9); pf_ = X[:, :2] + nf * 1.5 * Z; fd = smooth(.3, .7, nd.map_coordinates(fundo_ficha(nome, v, Z), [pf_[:, 1] - .5, pf_[:, 0] - .5], order=1, mode="nearest")) * mist
            fd = suaviza(p, fd, 2.5 * k) if len(p) > 8 else fd; wf = wf * (1 - fd)          # luz de contorno so existe contra o FUNDO: se aqui a vizinha ja e outra peca, a chave que via fundo nao opina
            AC.append((c, v, i, sem, sp, folga, X, J, wf, fd))
        if not AC: continue
        pf = [T[a[0]] * Q[a[0], q // 100] * (np.exp(-(a[6][:, 4] / .035) ** 2) + 1e-4) for a in AC]; wm = sum(a * b[8] for a, b in zip(pf, AC)) / sum(pf); dp_ = B[m, 2] / k; wi = wm[inv]; tem = wi > 1.5
        FX[m] = np.where(tem, smooth(wi + .35, wi - .35, dp_), 0) * mist
        for c, v, i, sem, sp, folga, X, J, wf, fd in AC:
            le = lambda I: nd.map_coordinates(I, [xy[:, 1] - .5, xy[:, 0] - .5], order=1, mode="nearest"); wc = wf[inv]; al = tem & (wc > 1.5); dc = np.where(al, np.where(dp_ < wi, np.minimum(dp_, 1.2) + np.maximum(dp_ - 1.2, 0) * (wc - 1.2) / np.maximum(wi - 1.2, .3), wc + dp_ - wi), dp_); dd = (dp_ + (dc - dp_) * mist)[:, None] * Z; op = np.where(tem, 1 - mist * smooth(1., 1.8, dp_) * smooth(wi + .5, wi, dp_) * (1 - .02 - .98 * smooth(1.5, 2.5, wc)), 1.) * (1 - .97 * fd[inv])
            xy = X[inv, :2] + np.einsum("nd,ndc->nc", dt, J[inv][:, :, :2]); n2 = X[inv, 2:4]; n2 = n2 / (np.linalg.norm(n2, axis=1)[:, None] + 1e-9); xy = xy - n2 * dd; le = lambda I: nd.map_coordinates(I, [xy[:, 1] - .5, xy[:, 0] - .5], order=1, mode="nearest"); u = np.stack([le(ficha_anel(nome, v, Z, sem)[..., z]) for z in range(3)], 1)
            if sp: q_ = smooth(folga, folga + .4, le(sp[1]))[:, None]; u = u * (1 - q_) + np.stack([le(sp[0][..., z]) for z in range(3)], 1) * q_
            g = (T[c] * Q[c, q // 100] * (np.exp(-(X[inv, 4] / .035) ** 2) + 1e-4)) ** ex * op; C[m] += g[:, None] * u; S[m] += g; dist[m] += g * X[inv, 4]
    C /= np.maximum(S, 1e-30)[:, None]; ok = S > (1e-4 * topo) ** ex; am = tx.get("anel_min", 0.); a = am + (1 - am) * float(smooth(0., .2, 1 - topo)); R_ = tx.get("anel_corre", 5.) * k
    if a > 0:
        for q in np.unique(cod):
            m = np.where((cod == q) & ok & ((B[:, 2] <= la * k) | (FX > 0)))[0]
            if len(m) > 40: C[m] = C[m] * (1 - a) + corre(np.c_[B[m, 6], B[m, 5]] / R_, B[m, 3:5], B[m, 2] / k, C[m]) * a
        O = tom_escuro(nome, Z); ok = ok.astype(float)
        for i in np.unique(B[:, 7]).astype(int):                              # escuro demais para esta peca: ate ~1 px da borda e linha (vira a base escurecida); mais fundo e fundo da ficha (vale a textura da peca)
            m = np.where((B[:, 7] == i) & (ok > 0))[0]; t, c = O[i]; L = rgb2lab(np.clip(C[m], 0, 1)[None])[0, :, 0]; e = smooth(t + 3, t - 5, L)[:, None] * a; C[m] = C[m] * (1 - e) + c * e; ok[m] *= 1 - smooth(t + 6, t, L) * smooth(.8, 1.3, B[m, 2] / k) * a
    return C, ok, dist, FX
@functools.lru_cache(4)
@disco
def tom_escuro(nome, Z=4):
    """por peca: (L minimo, cor) do traco mais escuro que a ficha desenha DENTRO dela, longe do fundo."""
    P = modelo(nome)[0]; A = {p: [] for p in P}
    for v in RV:
        rgb = ficha_limpa(nome, v, Z)[0]; fi = alinha_hr(nome, v, Z)[1]; d = nd.distance_transform_edt(fi >= 0) / Z
        for i, p in enumerate(P):
            m = (fi == i) & (d > 1.1)
            if m.sum() > 40: A[p].append(rgb[m])
    O = {}
    for i, p in enumerate(P):
        X = np.concatenate(A[p] + A.get(troca(p), [])) if A[p] or A.get(troca(p)) else np.zeros((1, 3)); L = rgb2lab(np.clip(X, 0, 1)[None])[0, :, 0]; t = np.percentile(L, 3); b = np.median(X, 0); f = np.linspace(.05, 1, 60); Lf = rgb2lab(np.clip(b * f[:, None], 0, 1)[None])[0, :, 0]; O[i] = (float(t), b * f[int(np.argmin(abs(Lf - t)))])          # linha = base da peca escurecida
    return O
def corre(p, n, d, C, K=48, prof=.3):
    """cor alisada AO LONGO da borda, a mesma profundidade: guarda o perfil do traco (escuro, luz, base) e tira o que pica. Mediana robusta (IRLS), com amostra regular."""
    r = np.random.default_rng(0); X = np.c_[p, n * .9, d / prof]; a = np.arange(len(p)) if len(p) < 9000 else np.sort(r.choice(len(p), 9000, False)); K = min(K, len(a)); q, ix = cKDTree(X[a]).query(X, k=K, distance_upper_bound=2.); z = np.isfinite(q); ix = np.where(z, ix, 0); g = np.where(z, np.exp(-1.2 * q ** 2), 0) + 1e-9; Y = C[a][ix]; w = g
    for _ in range(6): c = np.einsum("nk,nkc->nc", w, Y) / w.sum(1)[:, None]; w = g / (np.linalg.norm(Y - c[:, None], axis=2) + .02)
    return c
