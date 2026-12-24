"""Cria o que da para tirar SOZINHO da ficha para um personagem novo: material (base, sombra, claro, rim) de cada peca, medido onde a ficha mostra a peca. So preenche o que falta em
config/<nome>.json; o resto (palpite do rosto, estampa, decalques) e lido por uma pessoa. uso: inicia <nome>"""
from tex.camadas import *
def cor(L): r = np.clip(lab2rgb(np.asarray(L, float)[None, None])[0, 0], 0, 1); return "#" + "".join("%02X" % int(round(x * 255)) for x in r)
if __name__ == "__main__":
    n = sys.argv[1]; f = AQ / "config" / f"{n}.json"; c = json.load(open(f)) if f.exists() else {}; P = modelo(n)[0]; S = {}
    for v in RV:
        rgb, _ = ficha_hr(n, v); fi = alinha_hr(n, v)[1]
        for i, p in enumerate(P):
            m = fi == i
            if m.sum() < 200: continue
            d = nd.distance_transform_edt(m); q = d > min(2.5 * 4, .4 * d.max()); S.setdefault(min(p, troca(p)), []).append(rgb2lab(rgb[q][None])[0][::5])
    mats, pecas, grupo = {}, {}, {}
    for p, L in S.items():
        L = np.concatenate(L); o = np.argsort(L[:, 0]); b = np.median(L, 0); esc, cl = (np.median(L[o[int(a * len(o)):max(int(z * len(o)), int(a * len(o)) + 1)]], 0) for a, z in ((.03, .12), (.9, .97))); g = p[:-2] if p.endswith("_d") or p.endswith("_e") else p; mats[g] = dict(base=cor(b), sombra=cor(esc), claro=cor(cl), rim=.4, rim_dir=.2, rim_cor=cor(cl + [4, 0, 0]))
        for q in {p, troca(p)}: pecas[q] = g; grupo[q] = g
    falta = [p for p in P if p not in pecas]; print("pecas sem cor na ficha:", falta); g0 = next(iter(mats)); novo = dict(materiais=mats, pecas={"_": g0, **pecas}, grupo_linha=grupo, tex={}); json.dump({**novo, **c}, open(f, "w"), ensure_ascii=False, indent=1); print(f, {k: v["base"] for k, v in mats.items()})
