"""giro de 5 em 5 graus: quadros, fantasma (pixels mistos de chaves discordantes) e nitidez entre chaves. uso: giro girl <modo> <pasta> [passo]; medir: giro medir <nome> <pasta>"""
from tex import pinta as Pi; from tex.pinta import *; import renderizar as Rz; from concurrent.futures import ProcessPoolExecutor
def um(q):
    n, y, m, p = q; f = Path(p) / f"yaw_{y:03d}.png"
    if f.exists(): return
    Pi.MEDE = {}; Rz.png(render(n, y if y <= 180 else y - 360, 300, 3, m)).save(f); json.dump(Pi.MEDE, open(Path(p) / f"f_{y:03d}.json", "w"))
def nit(p):
    a = np.asarray(Image.open(p).convert("RGBA")).astype(float) / 255; L = rgb2lab(a[..., :3]); d = nd.binary_erosion(a[..., 3] > .9, iterations=4); g = np.sqrt(sum(nd.sobel(L[..., i], j) ** 2 for i in range(3) for j in (0, 1))) / 8; v = g[d]; s = np.sort(v)[::-1]; return float(s[:len(s) // 5].mean())       # gradiente medio dos 20% mais fortes, sem a silhueta
def medir(p, nome):
    p = Path(p); F = sorted(p.glob("yaw_*.png")); Y = [int(f.stem[4:]) for f in F]; N = np.array([nit(f) for f in F]); fa = np.array([json.load(open(p / f"f_{y:03d}.json")).get("fantasma_pct", 0) for y in Y]); ky = np.array(sorted(k[1] % 360 for k in chaves(nome))); q = np.r_[ky - 360, ky, ky + 360]; Yk = lambda k: N[int(np.argmin(np.abs((np.array(Y) - k + 180) % 360 - 180)))]; ref = np.array([np.interp(y, q, [Yk(k) for k in q]) for y in Y]); r = N / ref; o = dict(nitidez_min=float(r.min()), nitidez_min_yaw=Y[int(r.argmin())], nitidez_mediana=float(np.median(r)), abaixo_90=[y for y, x in zip(Y, r) if x < .9], fantasma_max_pct=float(fa.max()), fantasma_max_yaw=Y[int(fa.argmax())], fantasma_medio_pct=float(fa.mean())); print(json.dumps(o)); return o
if __name__ == "__main__":
    if sys.argv[1] == "medir": medir(sys.argv[3], sys.argv[2])
    else:
        n, m, p = sys.argv[1:4]; ps = int(sys.argv[4]) if len(sys.argv) > 4 else 5; Path(p).mkdir(parents=True, exist_ok=True); cartas(n)
        with ProcessPoolExecutor(2) as ex: list(ex.map(um, [(n, y, m, p) for y in range(0, 360, ps)]))
        I = [Image.open(Path(p) / f"yaw_{y:03d}.png") for y in range(0, 360, 20 if ps <= 10 else ps)]; w, H = I[0].size; o = Image.new("RGB", (w * 9, H * 2), (24, 24, 30)); [o.paste(i, (w * (j % 9), H * (j // 9)), i) for j, i in enumerate(I)]; o.save(str(p).rstrip("/") + ".png"); medir(p, n)
