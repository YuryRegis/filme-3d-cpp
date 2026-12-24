"""Ajusta os vetores do rosto contra a ficha ampliada, traco a traco, por minimos quadrados; grava tex/dados/rosto_<nome>.json. O primeiro palpite (px do recorte com folga) vem de config/<nome>.json. uso: ajusta_rosto <nome>"""
from tex.face import *; from tex.face import _t; import time
def pele_limpa(rgb, mask, s=5.): return preenche(rgb, ~mask, s)
def sem_armacao(nome, v, rgb, fi, Z):
    """os tracos do rosto sao ajustados sem a armacao por cima."""
    if not config(nome)["tex"].get("oculos"): return rgb
    from tex.oculos import sem_aros; return sem_aros(nome, v, rgb, fi, None, Z, False)
def move_olho(p, dx, dy, f=1.):
    """desloca (e estreita por f, depois do deslocamento) o vetor do olho."""
    p = np.array(p, float); i = NC * 3; C, E = p[:i].reshape(NC, 3), p[i:i + NE * 2].reshape(NE, 2); j = i + NE * 2; C[:, 0], E[:, 0] = (C[:, 0] + dx) * f, (E[:, 0] + dx) * f; C[:, 1] += dy; E[:, 1] += dy; p[j] = (p[j] + dx) * f; p[j + 1] += dy; p[[j + 2, j + 4, j + 6, j + 8, j + 10]] *= f; return p
def livre(nome, v, s, Z=4):
    """0 onde a ficha mostra armacao: ali nada se aprende sobre o rosto."""
    if not config(nome)["tex"].get("oculos"): return 1.
    from tex.oculos import aros, cresce; return ~cresce(aros(nome, v, Z)[0], .4 * Z)[s]
def patch(nome, v, chave, sg, rx, ry, Z=4, aro=False):      # aro=True le a ficha com a armacao: o olho dentro da lente se le melhor assim do que sobre a pele refeita
    q = quadro(nome, v, Z); a = ancora_xy(nome, Gb.cameras(nome)[v]["yaw"], q["escala"], q["cx"], q["cy"], q["pitch"], chave, sg); rgb, _ = ficha_hr(nome, v, Z); g, fi = alinha_hr(nome, v, Z); rgb = rgb if aro else sem_armacao(nome, v, rgb, fi, Z); P = modelo(nome)[0]; k = q["escala"] / ref(nome); x0, x1, y0, y1 = int(a[0] - rx * k), int(a[0] + rx * k), int(a[1] - ry * k), int(a[1] + ry * k); s = np.s_[y0:y1, x0:x1]; Y, X = np.mgrid[y0:y1, x0:x1]; pc = g["peca"][s]; return rgb[s].astype(float), (X + .5 - a[0]) / k * sg, (Y + .5 - a[1]) / k, np.isin(pc, [P.index(p) for p in [cfg_rosto(nome)["pele"]] + cfg_rosto(nome)["cobre"] if p in P]), a, k, fi[s], s
def ajusta(f, p0, passo, alvo, w, X, Y, fundo, M, lo=None, hi=None, its=(220, 220, 260, 260)):
    """gradiente automatico (Adam), do borrado ao nitido. passo = tamanho natural de cada numero."""
    T, W, X, Y, B, M = (_t(a) for a in (alvo, w, X, Y, fundo, M)); p0, ps = _t(p0), _t(passo); z = torch.zeros(len(p0), requires_grad=True); lo, hi = (None if q is None else _t(q) for q in (lo, hi)); K = torch.tensor([.9, 1.2, .8]); melhor = None
    def bl(I, s): r = int(2.5 * s) + 1; g = torch.exp(-torch.arange(-r, r + 1.) ** 2 / 2 / s ** 2); g = g / g.sum(); I = I.permute(2, 0, 1)[:, None]; I = torch.nn.functional.conv2d(torch.nn.functional.pad(I, (r, r, r, r), mode="replicate"), g[None, None, :, None]); return torch.nn.functional.conv2d(I, g[None, None, None])[:, 0].permute(1, 2, 0)
    val = lambda: (lambda p: p if lo is None else torch.minimum(torch.maximum(p, lo), hi))(p0 + z * ps)
    for n, m, s, lr in zip(its, (1.8, 1., .5, .34), (3., 2.2, 1.7, 1.7), (.08, .05, .03, .015)):
        op = torch.optim.Adam([z], lr=lr); Ts = bl(T, s)
        for k in range(n):
            op.zero_grad(); D = (bl(f(val(), X, Y, B, m, masc=M), s) - Ts) * K * W[..., None]; L = torch.sqrt(D ** 2 + 4e-4).mean() + 1.5 * (D ** 2).mean() + 1.2e-3 * (z ** 2).mean(); L.backward(); op.step()
    return val().detach().numpy(), float(L.detach())
def um(nome):
    J = dict(yaw={v: Gb.cameras(nome)[v]["yaw"] for v in RV}, olho={}, sobr={}, boca={}, nariz1={}, nariz2={}); D = AQ / "tex" / "dados"; D.mkdir(exist_ok=True); masc = {}; G = cfg_rosto(nome)["palpite"]
    for n, (v, sg, xa, xb, ya, yb) in G["olho"].items():
        alvo, X, Y, M, a, k, fi, s = patch(nome, v, "olho", sg, 11, 9.5, aro=True); xs = sorted([((x * 4 - a[0]) / k * sg) for x in (xa, xb)]); t, b = (ya * 4 - a[1]) / k, (yb * 4 - a[1]) / k; L = xs[1] - xs[0]; h = min(1., (b - t) / 11); cx = xs[0] + L * (.36 if L > 7.5 else .4)
        el = np.hypot((X - np.mean(xs)) / (L / 2 + 1.2 * h), (Y - (t + b) / 2) / ((b - t) / 2 + 1.1 * h)) < 1.12; fundo = pele_limpa(alvo, el, 6.)
        H_ = b - t; ax = lambda f: xs[0] + L * f
        cil = [(ax(x_), t + y_ * h, w_ * h) for x_, y_, w_ in ((-.02, 2.8, .8), (.18, 1.1, 1.5), (.42, .8, 1.9), (.66, 1.4, 1.7), (.86, 3.2, 1.3), (1., 6., .7))]; ab_ = [(ax(.03), t + 3.5 * h), (ax(.3), t + 1.4 * h), (ax(.65), t + 1.6 * h), (ax(.9), t + 4 * h), (ax(.92), t + 6.2 * h), (ax(.78), t + H_ * .78), (ax(.45), b), (ax(.16), t + H_ * .88), (ax(.02), t + H_ * .6)]
        p0 = np.r_[np.ravel(cil), np.ravel(ab_), cx, (t + b) / 2 + .8 * h, min(3., L * .3), H_ * .42, 0, -1.2 * h, min(1.3, L * .13), 1.8 * h, .3 * sg * h, -1.8 * h, .9 * h, .9 * h, 0, 0, .06, .05, .05, .95, .90, .78, .62, .55, .45, .05, .08, .07, .12, .22, .17, .25, .42, .30, .38, .52, .36, .3, .5, .8, 2.5, .1]; ps = np.r_[np.tile([.8, .8, .4], NC), np.full(NE * 2, .7), .6, .6, .4, .5, .4, .5, .3, .4, .4, .4, .3, .3, .1, .1, np.full(9, .12), np.full(12, .1), .2, .2, .2, .6, .15]; ps[:NC * 3 + NE * 2 + 12] *= h; assert len(p0) == N_OLHO
        w = M * smooth(1.45, 1.05, np.hypot((X - np.mean(xs)) / (L / 2 + 1.5 * h), (Y - (t + b) / 2) / ((b - t) / 2 + 1.5 * h))); q, c = ajusta(olho_t, p0, ps, alvo, w, X, Y, fundo, M); im = olho(q, X, Y, fundo, .34, masc=M); dE = np.linalg.norm(rgb2lab(np.clip(im, 0, 1)) - rgb2lab(np.clip(alvo, 0, 1)), axis=-1); print(n, "dE medio no olho %.2f" % dE[w > .5].mean(), flush=True); J["olho"][n] = q.round(4).tolist(); masc[n] = np.hstack([alvo, im])[:, ::1]
    def fios(dic, chave, alvo_j, larg, alfa, cor, rx0, ry, lados=True):
        for n, d in sorted(dic.items(), key=lambda x: not x[0].startswith("frente")):
            v, sg, pts = d if lados else (n, 1, d); q0 = quadro(nome, v, 4); a0 = ancora_xy(nome, J["yaw"][v], q0["escala"], q0["cx"], q0["cy"], q0["pitch"], chave, sg); rx = max(rx0, np.abs(np.array(pts)[:, 0] * 4 - a0[0]).max() / 4 + 3); alvo, X, Y, M, a, k, fi, s = patch(nome, v, chave, sg, rx, ry); q = (np.array(pts) * 4 - a) / k; q[:, 0] *= sg; w_ = np.array(larg); p0 = np.r_[np.c_[q, w_].ravel(), alfa, cor]; F_ = fio(p0); dist = np.min([np.hypot(X - x, Y - y) - w / 2 for x, y, w in F_], 0); fundo = pele_limpa(alvo, dist < .95, 2.); lo, hi, ps = p0 - 1.3, p0 + 1.3, np.full(19, .4); lo[2:15:3], hi[2:15:3] = .15, 3.; lo[15:], hi[15:], ps[15:] = 0, 1, .12; hi[15] = 1; 
            fr = J[alvo_j].get("frente_e"), J[alvo_j].get("frente_d")
            if chave == "sobr" and not n.startswith("frente") and fr[0] and fr[1]:      # uma mecha encostada esconde metade do traco: a forma e a espessura vem da sobrancelha de FRENTE, levada as pontas lidas nesta vista
                A_ = [np.array(z_)[:15].reshape(5, 3) for z_ in fr]; m_ = np.mean([np.c_[(z_[:, 0] - z_[0, 0]) / (z_[-1, 0] - z_[0, 0]), z_[:, 1] - np.interp(z_[:, 0], [z_[0, 0], z_[-1, 0]], [z_[0, 1], z_[-1, 1]]) if z_[-1, 0] > z_[0, 0] else z_[:, 1] * 0, z_[:, 2]] for z_ in A_], 0); u_ = np.clip(m_[:, 0], 0, 1)[:, None]; pf = np.c_[q[:1] * (1 - u_) + q[-1:] * u_ + np.c_[u_ * 0, m_[:, 1:2]], m_[:, 2]]; p0[:15] = pf.ravel(); lo[:15], hi[:15] = p0[:15] - .8, p0[:15] + .8; lo[2:15:3], hi[2:15:3] = .85 * m_[:, 2], 1.2 * m_[:, 2]; cf = np.mean([np.array(z_)[15:19] for z_ in fr], 0); p0[15:] = cf; lo[15:], hi[15:] = np.clip(cf - .05, 0, 1), np.clip(cf + .05, 0, 1)
            p0 = np.clip(p0, lo, hi); w = M * smooth(2.4, 1.2, dist) * livre(nome, v, s)
            z, c = ajusta(risco_t, p0, ps, alvo, w, X, Y, fundo, M, lo, hi, (120, 120, 150, 150)); im = risco(z, X, Y, fundo, .34, masc=M); print(chave, n, "%.2f" % np.linalg.norm(rgb2lab(np.clip(im, 0, 1)) - rgb2lab(np.clip(alvo, 0, 1)), axis=-1)[w > .5].mean(), flush=True); J[alvo_j][n] = z.round(4).tolist(); masc[chave + n] = np.hstack([alvo, im])
    fios(G["sobr"], "sobr", "sobr", [.7, 1.1, 1.2, 1.1, .8], .85, [.33, .2, .13], 13, 9); fios(G["boca"], "boca", "boca", [1., 1., 1.1, 1., 1.], .7, [.45, .3, .22], 9, 5, False)
    for nn, d in (("nariz1", G["nariz1"]), ("nariz2", G["nariz2"])): fios({v: [(x + t * .5, y) for t in (-1, -.5, 0, .5, 1)] for v, (x, y) in d.items()}, "nariz", nn, [1.2] * 5, .6, [.62, .38, .25], 7, 4, False)
    oa = cfg_rosto(nome).get("olho_anterior")
    if oa:                                                                 # olhos ja lidos em outra versao da malha: mesma forma, recolocada no mesmo ponto da ficha
        A0, A1 = json.load(open(D / oa["arquivo"])), oa["ancoras"]
        for n in oa["olhos"]: v, sg = G["olho"][n][:2]; q0 = quadro(nome, v, 4); k_ = q0["escala"] / ref(nome); a1 = ancora_xy(nome, J["yaw"][v], q0["escala"], q0["cx"], q0["cy"], q0["pitch"], "olho", sg); J["olho"][n] = move_olho(A0["olho"][n], (A1[n][0] - a1[0]) / k_ * sg, (A1[n][1] - a1[1]) / k_).tolist()
    for n, de in cfg_rosto(nome).get("olho_forma", {}).items():             # olho quase todo tapado pelo aro: forma de outro olho, levada a largura e altura lidas
        v, sg, xa, xb, ya, yb = G["olho"][n]; q0 = quadro(nome, v, 4); k_ = q0["escala"] / ref(nome); a1 = ancora_xy(nome, J["yaw"][v], q0["escala"], q0["cx"], q0["cy"], q0["pitch"], "olho", sg); xs = sorted((x * 4 - a1[0]) / k_ * sg for x in (xa, xb)); ys = [(y * 4 - a1[1]) / k_ for y in (ya, yb)]; p = np.array(J["olho"][de]); E = p[NC * 3:NC * 3 + NE * 2].reshape(NE, 2); C_ = p[:NC * 3].reshape(NC, 3); x0, x1 = min(E[:, 0].min(), C_[:, 0].min()), max(E[:, 0].max(), C_[:, 0].max()); f = (xs[1] - xs[0]) / (x1 - x0); p = move_olho(p, -x0, 0., f); J["olho"][n] = move_olho(p, xs[0], np.mean(ys) - np.mean([C_[:, 1].min(), E[:, 1].max()])).tolist()
    [J[n][v].__setitem__(15, 0.) for n, L in G.get("apaga", {}).items() for v in L]; json.dump(J, open(D / f"rosto_{nome}{TAG}.json", "w")); H = max(i.shape[0] for i in masc.values()); L = max(i.shape[1] for i in masc.values()); I = [np.pad(np.clip(i, 0, 1), ((0, H - i.shape[0]), (0, L - i.shape[1] + 4), (0, 0))) for i in masc.values()]; I += [I[0] * 0] * (-len(I) % 6); Image.fromarray((np.vstack([np.hstack(I[r:r + 6]) for r in range(0, len(I), 6)]) * 255).astype("uint8")).resize((6 * (L + 4) * 2, len(I) // 6 * H * 2), 0).save(AQ / "tmp" / "face.png")
if __name__ == "__main__": t = time.time(); um(sys.argv[1]); print("%.0f s" % (time.time() - t))
