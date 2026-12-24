"""Oculos como peca propria (opcao tex.oculos em config/<nome>.json; sem ela nada muda). Duas partes independentes:
1. a ficha perde a armacao impressa e a mancha dentro da lente, refeitas com a propria pele (aros, sem_aros);
2. a armacao do modelo e desenhada por cima de tudo, com cor lida na ficha e contorno proprio (veste). O resto da pintura nem sabe que a peca existe."""
from tex.malha import *; from skimage.color import rgb2lab
def usa(nome): return config(nome).get("tex", {}).get("oculos")
def arq_mascara(nome): return Gb.AQ / "saida" / nome / usa(nome).get("mascara", "mascara_oculos.npz")
@functools.lru_cache(12)
def aros(nome, v, Z=4):
    """(armacao, miolo das lentes, parte que sai do rosto) no quadro da ficha ampliada com folga F. A mascara vem da geometria, em px da ficha: aro_<vista>, saliente_<vista>."""
    c = Gb.cameras(nome)[v]; H, W = c["altura"], c["largura"]; yy, xx = np.mgrid[:H * Z, :W * Z]
    with np.load(arq_mascara(nome)) as z: g, sa = (np.pad(nd.map_coordinates(z[f"{t}_{v}"].astype(np.float32), [(yy + .5) / Z - .5, (xx + .5) / Z - .5], order=1, mode="nearest") > .5, F * Z) for t in ("aro", "saliente"))
    if g.any():                                                            # engorda ate a beirada do traco escuro
        from tex.ficha import ficha_hr
        L = rgb2lab(np.clip(ficha_hr(nome, v, Z)[0], 0, 1))[..., 0]; g |= cresce(g, .8 * Z) & (L < np.percentile(L[g], 30) + 14) & (L > 9)
    f = nd.binary_closing(np.pad(g, 20), iterations=int(.8 * Z))[20:-20, 20:-20]; miolo = nd.binary_fill_holes(f) & ~f
    return g, miolo, sa
def cresce(m, r): return m if r <= 0 else nd.distance_transform_edt(~m) <= r        # redondo: a dilatacao por losango deixa a beirada do aro nas diagonais
def refaz(rgb, onde, val, Z):
    from tex.camadas import difunde
    y, x = np.where(onde); a = 20 * Z; s = np.s_[max(0, y.min() - a):y.max() + a, max(0, x.min() - a):x.max() + a]; return s, difunde(rgb[s], val[s], Z)
def sem_aros(nome, v, rgb, fi, olho, Z=4, lente=True):
    """ficha sem armacao. fi = pecas da ficha; olho = mascara dos tracos vetoriais (ou None). lente: tira tambem do miolo tudo que nao e pele."""
    g, mi, sa = aros(nome, v, Z)
    if not g.any(): return rgb
    u = usa(nome); P = modelo(nome)[0]; pele = P.index(config(nome)["tex"]["rosto"]["pele"]); fo = u.get("folga_px", 1.2); g = cresce(g, fo * Z); out = rgb.copy(); olho = np.zeros(g.shape, bool) if olho is None else olho; lb = rgb2lab(np.clip(rgb, 0, 1)); q = fi == pele; perto = cresce(g | mi, 8 * Z) & q & ~g & ~mi & ~olho & (nd.distance_transform_edt(q) > 1.6 * Z)
    if lente and perto.any():                                             # pele da regiao: o tom mais comum entre os quentes em volta das lentes (barba e sobrancelha sao cinza)
        c = lb[perto]; h = c[:, 1] + c[:, 2]; ref_ = np.median(c[h > np.percentile(h, 50)], 0); e_pele = np.linalg.norm((lb - ref_) * [.6, 1, 1], axis=-1) < u.get("tom", 16); alvo = mi & q & ~olho & ~nd.binary_erosion(e_pele, iterations=2); val = q & e_pele & ~g & ~olho & ~alvo & (nd.distance_transform_edt(q) > 1.6 * Z)
        if alvo.any() and val.sum() > 60: s, n = refaz(rgb, alvo, val, Z); out[s][alvo[s]] = n[alvo[s]]
        if val.sum() > 60: z = g & q & cresce(mi, 4 * Z) & ~cresce(q & ~e_pele & ~g & ~mi & ~olho & (nd.distance_transform_edt(q) > 1.6 * Z), 2 * Z); s, n = refaz(rgb, g, val, Z); out[s][z[s]] = n[z[s]]
        else: z = np.zeros_like(g)
        g = g & ~z
    pura = val if lente and perto.any() and val.sum() > 60 else None
    for l in np.unique(fi[g]):                                            # cada peca atras da haste e refeita so com ela mesma
        if l < 0: continue
        w = fi == l; d = nd.distance_transform_edt(w); val = w & ~g & ~olho & (d > min(1.6 * Z, .4 * d.max())) & ~(mi if lente else False)
        if l == pele and pura is not None: val = pura                       # nunca espalha sobrancelha, barba ou contorno na pele
        if val.sum() > 20: k = g & w; s, n = refaz(rgb, k, val, Z); out[s][k[s]] = n[k[s]]
    return out
@functools.lru_cache(4)
def cor_aro(nome, Z=4):
    """cor da armacao: miolo do traco nas vistas em que ela aparece de frente (mediana da metade mais escura)."""
    u = usa(nome)
    if "cor" in u: return hx(u["cor"])
    from tex.ficha import ficha_hr
    C = []
    for v in ("frente", "34frente"):
        g = aros(nome, v, Z)[0]
        if g.any(): c = ficha_hr(nome, v, Z)[0][g]; L = c @ [.3, .59, .11]; C.append(c[(L < np.percentile(L, 30))])
    return np.median(np.concatenate(C), 0)
def veste(nome, lin, a, g, yaw, q, k):
    """raster so da armacao, com teste de profundidade contra o corpo; cor chapada, beirada mais escura."""
    P, V_, Fc, pf, *_ = Gb.modelo(nome); u = usa(nome)
    if u["peca"] not in P: return lin, a
    X = vertices(nome, yaw); t, b, d = Nu.raster(Nu.projeta(X, yaw, g["pitch"], q["escala"], q["cx"], q["cy"]), Fc[pf == P.index(u["peca"])], q["W"], q["H"]); fz = np.where(g["peca"] == P.index(config(nome)["tex"]["rosto"]["pele"]), u.get("folga_pele", .02), u.get("folga_z", .002)); m = (t >= 0) & (d / q["escala"] > np.where(g["ok"], g["Z"], -9) - fz)          # na ficha o aro passa inteiro por cima do nariz
    if not m.any(): return lin, a
    c = cor_aro(nome); e = nd.distance_transform_edt(m) / k; f = (u.get("beira", .72) + (1 - u.get("beira", .72)) * smooth(.1, .45, e))[..., None]; lin = np.where(m[..., None], s2l(np.clip(c * f, 0, 1)), lin); a = np.maximum(a, m.astype(np.float32)); return lin, a
