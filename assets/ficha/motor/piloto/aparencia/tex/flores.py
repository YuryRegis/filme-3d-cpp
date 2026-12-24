"""Estampa como ELEMENTOS inteiros: cada flor (com suas folhas) sai da textura do pano e vira um recorte com campo de distancia, preso a um ponto do corpo."""
from tex.camadas import *
from scipy.optimize import linear_sum_assignment
def recorte(E, v, p, x0, y0, c, mi, Z, **extra):
    """guarda um elemento inteiro (mascara mi na camada) com campo de distancia e cor estendida."""
    y, x = np.where(mi); a_ = 3 * Z; sl = np.s_[max(0, y.min() - a_):y.max() + a_, max(0, x.min() - a_):x.max() + a_]; m = mi[sl]; sd = nd.gaussian_filter(nd.distance_transform_edt(m) - nd.distance_transform_edt(~m), .5); ix = nd.distance_transform_edt(~m, return_distances=False, return_indices=True); cc = c[sl][ix[0], ix[1]]
    E.append(dict(v=v, p=p, c=np.array([x.mean() + x0 + .5, y.mean() + y0 + .5]), o=(sl[1].start + x0, sl[0].start + y0), sd=sd.astype(np.float32), cor=cc.astype(np.float32), r=float(np.hypot(y - y.mean(), x - x.mean()).max() + 1.5 * Z), corm=rgb2lab(np.clip(c[mi], 0, 1)[None])[0].mean(0), area=mi.sum() / Z / Z, **extra))
def decalca(cam, E, D, Z):
    """decalque = desenho unico e sem simetria preso a uma peca (figura na camisa): sai inteiro do pano e nunca e espelhado."""
    for d in D:
        for (v, p), (x0, y0, c, val) in list(cam.items()):
            if p != d["peca"] or v not in d.get("vistas", ["frente", "34frente", "perfil"]): continue
            lab = rgb2lab(np.clip(nd.gaussian_filter(c, (1.2, 1.2, 0)), 0, 1)); b = np.median(lab[val], 0); q = (np.linalg.norm((lab - b)[..., 1:], axis=-1) > d["dab"]) & val; q = nd.binary_closing(np.pad(q, 20), iterations=int(d.get("une_px", 3) * Z))[20:-20, 20:-20] & val; l, n = nd.label(nd.binary_fill_holes(nd.binary_opening(q, iterations=2)))
            if not n: continue
            sz = nd.sum(l > 0, l, range(n + 1)); perto = nd.distance_transform_edt(l != int(np.argmax(sz))) < d.get("junta_px", 12) * Z; m = np.isin(l, [i for i in range(1, n + 1) if sz[i] > 3 * Z * Z and (perto & (l == i)).any()])
            if sz.max() < d.get("area_min_px", 25) * Z * Z: continue
            m = nd.binary_dilation(m, iterations=int(.8 * Z)); recorte(E, v, p, x0, y0, c, m, Z, fixo=True); fora = nd.binary_dilation(m, iterations=int(.8 * Z)); cam[v, p] = (x0, y0, np.where(fora[..., None], preenche(c, val & ~fora, 2 * Z), c).astype(np.float32), val)
@functools.lru_cache(4)
@disco
def estampa(nome, Z=4, tira=None):
    """-> (camadas sem flor, [elementos])  elemento: vista, peca, centro na carta (px), raio, sd (campo de distancia, px), cor estendida, canto."""
    cfg = config(nome); tx = cfg.get("tex", {}); cam = dict(camadas(nome, Z, tira)); E = []; es = tx.get("estampa") or {}; pecas = es.get("pecas", []); decalca(cam, E, tx.get("decalques", []), Z)
    for (v, p), (x0, y0, c, val) in list(cam.items()):
        if p not in pecas or val.sum() < 400: continue
        lab = rgb2lab(np.clip(nd.gaussian_filter(c, (1., 1., 0)), 0, 1)); s = np.s_[::Z, ::Z]; claro = val & (lab[..., 1] < es["base_a_max"]); 
        if claro.sum() < 200: continue
        w = nd.gaussian_filter(claro.astype(float), 5 * Z) + 1e-4; bs = np.stack([nd.gaussian_filter(lab[..., i] * claro, 5 * Z) / w for i in range(3)], -1); da = lab[..., 1] - bs[..., 1]; dl = bs[..., 0] - lab[..., 0]; verm = (da > es["a_min"]) & val; l, n = nd.label(nd.binary_dilation(verm, iterations=int(.4 * Z)))
        sz = nd.sum(verm, l, range(n + 1)) / Z / Z; bb = nd.find_objects(l); boa = np.zeros(n + 1, bool)
        for i in range(1, n + 1):
            h_, w_ = [(b.stop - b.start) / Z for b in bb[i - 1]]; boa[i] = es["area_px"][0] < sz[i] < es["area_px"][1] and max(h_, w_) < es["lado_max_px"] and not (w_ > 7 and w_ > 3 * h_)
        fl = boa[l] & verm
        if not fl.any(): continue
        perto = nd.distance_transform_edt(~fl) < es["folha_px"] * Z; folha = (dl > es["folha_dl"]) & (da < 9) & val & perto; lf, nf = nd.label(folha); 
        for i, b in enumerate(nd.find_objects(lf), 1):
            if max((q.stop - q.start) for q in b) > 8 * Z: folha[lf == i] = False
        m = nd.binary_closing(np.pad(fl | folha, 9), iterations=int(.6 * Z))[9:-9, 9:-9] | fl | folha; grupo, ng = nd.label(nd.binary_dilation(fl | folha, iterations=int(.9 * Z))); mask = nd.binary_dilation(m, iterations=int(.7 * Z)); alvo = nd.binary_dilation(m, iterations=int(1.4 * Z)); limpo = preenche(c, val & ~alvo, 1.6 * Z).astype(np.float32); a = nd.gaussian_filter(alvo.astype(np.float32), .4 * Z)[..., None]; a = np.where(alvo[..., None], 1, a); cam[v, p] = (x0, y0, (c * (1 - a) + limpo * a).astype(np.float32), val)
        for i, b in enumerate(nd.find_objects(grupo), 1):
            mi = mask & (nd.binary_dilation(grupo == i, iterations=1)); a_ = 3 * Z; sl = np.s_[max(0, b[0].start - a_):b[0].stop + a_, max(0, b[1].start - a_):b[1].stop + a_]; mi = mi[sl]; q = (fl & (grupo == i))[sl]
            if q.sum() < 1.5 * Z * Z: continue
            y, x = np.where(q); sd = nd.distance_transform_edt(mi) - nd.distance_transform_edt(~mi); sd = nd.gaussian_filter(sd, .5) - .5 * 0; ix = nd.distance_transform_edt(~mi, return_distances=False, return_indices=True); cc = c[sl][ix[0], ix[1]]; yy, xx = np.where(mi)
            E.append(dict(v=v, p=p, c=np.array([x.mean() + sl[1].start + x0 + .5, y.mean() + sl[0].start + y0 + .5]), o=(sl[1].start + x0, sl[0].start + y0), sd=sd.astype(np.float32), cor=cc.astype(np.float32), r=float(np.hypot(yy - y.mean(), xx - x.mean()).max() + 1.5 * Z), corm=lab[sl][q].mean(0), area=q.sum() / Z / Z))
    return cam, E
