"""Camada de textura por peca e por vista: cor da ficha onde o modelo e a ficha mostram a MESMA peca, sem a faixa de contorno; o resto e preenchido por dentro da peca."""
from tex.ficha import *
def alinha_hr(nome, v, Z=4):
    """peca do modelo e peca da ficha no quadro da ficha ampliada."""
    q = quadro(nome, v, Z); y = Gb.cameras(nome)[v]["yaw"]; g = bruto(nome, y, q["escala"], q["W"], q["H"], q["cx"], q["cy"], q["pitch"], True, config(nome)["limpa_px"] * Z); Lr, nr = Tr.rotulo4(nome, v, F); P = modelo(nome)[0]; mp = np.array([P.index(p) if p in P else -9 for p in nr] + [-1]); fi = mp[Lr]; m = tracos(nome, v, fi.shape, Z)
    oc = config(nome)["tex"].get("oculos")
    if oc:                                                                 # sob a armacao o rotulo da ficha nao vale: conta a peca que o modelo mostra ali
        from tex.oculos import aros
        S = [P.index(p) for p in [config(nome)["tex"]["rosto"]["pele"]] + config(nome)["tex"]["rosto"]["cobre"] if p in P]; ar, mi, sa = aros(nome, v, Z); q = (ar | mi) & np.isin(g["peca"], S) & (np.isin(fi, S) | (Lr == (nr.index(oc["peca"]) if oc["peca"] in nr else -99))); fi[q] = g["peca"][q]; fi[sa & np.isin(fi, S) & (g["peca"] < 0)] = -1          # lente que sai do rosto mostra o fundo: nao e pele
    if m is not None: R = config(nome)["tex"]["rosto"]; S = [P.index(p) for p in [R["pele"]] + R["cobre"] if p in P]; q = m & np.isin(fi, S) & np.isin(g["peca"], S); fi[q] = g["peca"][q]          # sob sobrancelha e olho o rotulo da ficha se engana (sobrancelha = cabelo): vale a peca do modelo
    return g, fi
@functools.lru_cache(12)
@disco
def tracos(nome, v, forma, Z=4):
    if not (AQ / "tex" / "dados" / f"rosto_{nome}{TAG}.json").exists() or not config(nome).get("tex", {}).get("rosto_vetor", 1): return None
    from tex.face import mascara_tracos
    m = mascara_tracos(nome, v, forma, Z, 1.5); return m if m.any() else None
def difunde(c, val, Z):
    """preenche buraco por medias normalizadas, do largo ao fino: sem riscos."""
    f = None; v = val.astype(np.float32)
    for s in (12, 7, 4, 2.4, 1.4, .8, .45):
        w = nd.gaussian_filter(v, s * Z); n = np.dstack([nd.gaussian_filter(c[..., i] * v, s * Z) for i in range(3)]) / np.maximum(w, 1e-6)[..., None]; a = np.clip(w * 4, 0, 1)[..., None]; f = n if f is None else f * (1 - a) + n * a
    return f
def preenche(c, val, s):
    """fora de val: cor do ponto valido mais proximo, suavizada para nao riscar."""
    ix = nd.distance_transform_edt(~val, return_distances=False, return_indices=True); f = c[ix[0], ix[1]]; sm = np.dstack([nd.gaussian_filter(f[..., i], s) for i in range(3)]); d = nd.distance_transform_edt(~val); a = smooth(0, 2.5 * s, d)[..., None]; return f * (1 - a) + sm * a
@functools.lru_cache(12)
@disco
def ficha_limpa(nome, v, Z=4):
    """ficha ampliada SEM os tracos moveis do rosto (olhos, sobrancelhas, nariz, boca): eles sao desenhados por vetor."""
    rgb, o = ficha_hr(nome, v, Z)
    m = tracos(nome, v, rgb.shape[:2], Z)
    if config(nome)["tex"].get("oculos"): from tex.oculos import sem_aros; rgb = sem_aros(nome, v, rgb, alinha_hr(nome, v, Z)[1], m, Z)
    if m is None: return rgb, o
    out = rgb.copy(); fi = alinha_hr(nome, v, Z)[1]
    for l in np.unique(fi[m]):                                          # cada peca e completada so com ela mesma, longe da fronteira
        u = fi == l; d = nd.distance_transform_edt(u); val = u & ~m & (d > min(1.6 * Z, .4 * d.max()))
        if val.sum() > 20: q = m & u; out[q] = difunde(rgb, val, Z)[q]
    return out.astype(np.float32), o
@functools.lru_cache(4)
@disco
def camadas(nome, Z=4, tira=None, liberal=None):
    """{(vista, peca): (x0, y0, cor, valido)}. tira = px da ficha removidos junto da fronteira. liberal = px de folga em que uma peca trocada ainda e lida."""
    cfg = config(nome).get("tex", {}); tira = cfg.get("tira_px", 2.2) if tira is None else tira; P = modelo(nome)[0]; out = {}; peso = {}
    for v in RV:
        rgb, _ = ficha_limpa(nome, v, Z); g, fi = alinha_hr(nome, v, Z); pc = g["peca"]
        for i, p in enumerate(P):
            m = pc == i
            if m.sum() < 30: continue
            y, x = np.where(m); a = int(6 * Z); sl = np.s_[max(0, y.min() - a):y.max() + a + 1, max(0, x.min() - a):x.max() + a + 1]; same = (fi[sl] == i) & m[sl]; d = nd.distance_transform_edt(fi[sl] == i); t = min(tira * Z, .35 * d.max()); val = same & (d > t)
            alheio = cfg.get("alheio_px", 5.)
            if alheio and val.sum() > 60 * Z:                              # junto da fronteira, pixel com a cor da peca vizinha e rotulo errado da ficha: nao e desta peca
                lb = rgb2lab(np.clip(rgb[sl], 0, 1)); md = np.median(lb[val], 0); dp = np.linalg.norm(lb - md, axis=-1); per = val & (d < alheio * Z) & (dp > 25)
                for j in np.unique(fi[sl][nd.binary_dilation(per, iterations=int(3 * Z))]) if per.any() else ():
                    u = fi[sl] == j
                    if j != i and j >= 0 and u.sum() > 40: mj = np.median(lb[u], 0); val = val & ~(per & (np.linalg.norm(lb - mj, axis=-1) < .6 * dp) & (nd.distance_transform_edt(~u) < 5 * Z))
            fraca = val.sum() < 3 * Z * Z
            if val.sum() < 12: val = same if same.sum() > 4 else m[sl]
            out[v, p] = (sl[1].start, sl[0].start, preenche(rgb[sl], val, 1.2 * Z).astype(np.float32), val); peso[v, p] = 0 if fraca else val.sum()
    ruim = []
    for (v, p) in list(out):                                            # vista que mal mostra a peca, ou a mostra com cor de outra, nao fornece textura dela
        r = max((q for q in peso if q[1] == p), key=lambda q: peso[q]); med = lambda q: rgb2lab(np.clip(np.median(out[q][2][out[q][3]], 0), 0, 1)[None, None])[0, 0]
        if (v, p) != r and peso[r] > 0 and (peso[v, p] == 0 or np.linalg.norm(med((v, p)) - med(r)) > 30): ruim.append((v, p))
    return {q: x for q, x in out.items() if q not in ruim}
