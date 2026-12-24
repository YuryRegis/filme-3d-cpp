"""Prova dos angulos ENTRE as vistas. Nao ha desenho para comparar: cobra coerencia de solido.
uso: entre_vistas.py <pasta> com quadros RGBA yaw_000.png ... yaw_350.png (passo igual, camera ortografica ou longe, mesma escala, figura parada)
 1 espelho   silhueta em t e em t+180 precisam ser espelhadas (corpo rigido). Troca de desenho por vista reprova.
 2 altura    topo e pe nao podem subir/descer com o giro.
 3 salto     mudanca entre quadros vizinhos: pico contra a mediana dos vizinhos. Troca brusca de textura/forma aparece como pico.
 4 volume    por linha, a extensao a direita do eixo h(t) (funcao de apoio) obedece h(t) <= (h(t-p) + h(t+p)) / (2 cos p); violacao = forma que nenhum solido tem."""
import sys, json, re, numpy as np
from pathlib import Path
from PIL import Image
from scipy import ndimage as nd
def medir(q):
    T = sorted(q); n = len(T); passo = 360 / n; M = np.array([q[t][..., 3] > .5 for t in T]); H, W = M.shape[1:]; h = np.ptp(np.where(M.any((0, 2)))[0]) + 1; out = {"quadros": n, "passo": passo}
    def iou(a, b): return (a & b).sum() / max(1, (a | b).sum())
    if n % 2 == 0:
        e = []
        for i in range(n // 2):
            b = M[i + n // 2][:, ::-1]; e.append(max(iou(M[i], np.roll(b, d, 1)) for d in range(-3, 4)))
        out["espelho_iou"] = {"min": min(e), "mediana": float(np.median(e)), "pior_yaw": T[int(np.argmin(e))]}
    y = [np.where(m.any(1))[0] for m in M]; out["altura_variacao_pct"] = 100 * max(np.ptp([v[0] for v in y]), np.ptp([v[-1] for v in y])) / h
    C = np.array([nd.gaussian_filter(q[t], (h / 150, h / 150, 0)) for t in T]); d = np.array([np.abs(C[(i + 1) % n] - C[i]).sum() / M[i].sum() for i in range(n)])
    viz = np.array([np.median(np.r_[np.roll(d, -i)[1:4], np.roll(d, -i)[-3:]]) for i in range(n)]) + .02 * d.max() + 1e-9; out["salto_max"] = float((d / viz).max()); out["salto_yaw"] = T[int(np.argmax(d / viz))]
    p = np.radians(passo); xs = np.arange(W) - W / 2 + .5; ap = np.where(M.any(2), np.where(M, xs[None, None], -1e9).max(2), np.nan)   # apoio a direita, por linha
    v = ap - (np.roll(ap, 1, 0) + np.roll(ap, -1, 0)) / (2 * np.cos(p)); out["volume_violacao_p99_pct_altura"] = float(100 * np.nanpercentile(np.maximum(v, 0), 99) / h)
    out["passa"] = bool(out.get("espelho_iou", {"min": 1})["min"] >= .97 and out["altura_variacao_pct"] <= 1 and out["salto_max"] <= 2 and out["volume_violacao_p99_pct_altura"] <= .7); return out
def teste():                                             # solido sintetico precisa passar; cinco cartazes trocados precisam reprovar
    r = np.random.default_rng(0); P = []
    for c, e, cor in (((0, .8, 0), (.13, .16, .15), (.5, .3, .1)), ((0, .4, 0), (.18, .28, .1), (.9, .8, .6)), ((.24, .42, .05), (.05, .22, .05), (.9, .6, .4)), ((-.24, .42, .02), (.05, .22, .05), (.9, .6, .4)), ((0, .8, .14), (.04, .03, .05), (.2, .5, .2))):
        u = r.normal(size=(60000, 3)); u /= np.linalg.norm(u, axis=1)[:, None]; P.append(np.c_[u * e + c, np.tile(cor, (len(u), 1))])
    P = np.vstack(P); H = 320; W = 240; q = {}
    for t in range(0, 360, 10):
        a = np.radians(t); x = P[:, 0] * np.cos(a) + P[:, 2] * np.sin(a); z = -P[:, 0] * np.sin(a) + P[:, 2] * np.cos(a); o = np.argsort(z); I = np.zeros((H, W, 4), np.float32); px = (W / 2 + x[o] * 290).astype(int); py = (305 - P[o, 1] * 290).astype(int); I[py, px, :3] = P[o, 3:]; I[py, px, 3] = 1; q[t] = nd.grey_closing(I, (3, 3, 1))
    print("solido sintetico", json.dumps(medir(q))); import comparar as C; c = {}
    for t in range(0, 360, 10):
        k = min(t, 360 - t); v = "frente" if k < 23 else "34frente" if k < 68 else "perfil" if k < 113 else "34costas" if k < 158 else "costas"; F = C.ficha("girl", v)[0]; I = np.zeros((345, 240, 4), np.float32); x = (240 - F.shape[1]) // 2; I[:F.shape[0], x:x + F.shape[1]] = F; c[t] = I[:, ::-1] if t > 180 else I
    print("cartazes da ficha", json.dumps(medir(c)))
if __name__ == "__main__":
    if sys.argv[1] == "teste": teste()
    else: q = {float(re.search(r"yaw_([\d.]+)\.png", p.name)[1]): np.asarray(Image.open(p).convert("RGBa")).astype(np.float32) / 255 for p in Path(sys.argv[1]).glob("yaw_*.png")}; print(json.dumps(medir(q), indent=1))
