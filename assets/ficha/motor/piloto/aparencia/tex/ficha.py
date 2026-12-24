"""Ficha ampliada Z vezes com borda nitida (reduzida de volta, devolve a ficha original) e camadas por peca, sem o contorno."""
from tex.malha import *; from PIL import Image; from skimage.color import rgb2lab, lab2rgb
import rotulos as Rot; import tracar as Tr
def reduz(a, Z): h, w = a.shape[0] // Z, a.shape[1] // Z; return a[:h * Z, :w * Z].reshape(h, Z, w, Z, -1).mean((1, 3))
def amplia(c, Z): return np.dstack([np.asarray(Image.fromarray(c[..., i].astype(np.float32)).resize((c.shape[1] * Z, c.shape[0] * Z), Image.BICUBIC)) for i in range(c.shape[2])])
def nitida(c, Z=4, it=4, prof=.16):
    """aumenta por deformacao (warp-sharp): cada ponto busca a cor um pouco mais longe da borda. Nao cria cor nova nem halo; em 1x devolve quase a ficha."""
    u = amplia(c, Z).astype(float); yy, xx = np.mgrid[:u.shape[0], :u.shape[1]].astype(float); dy = np.zeros(xx.shape); dx = dy.copy()
    for k in range(it):
        w = np.dstack([nd.map_coordinates(u[..., i], [yy + dy, xx + dx], order=1, mode="nearest") for i in range(3)]); E = np.zeros(xx.shape)
        for i in range(3): g = nd.gaussian_filter(w[..., i], .28 * Z); a_, b_ = np.gradient(g); E = E + np.hypot(a_, b_)
        E = np.tanh(nd.gaussian_filter(E, .22 * Z) * 14); a_, b_ = np.gradient(E); dy -= prof * Z * Z * a_ ; dx -= prof * Z * Z * b_; n = np.hypot(dy, dx); f = np.minimum(1, .75 * Z / (n + 1e-6)); dy, dx = nd.gaussian_filter(dy * f, .7), nd.gaussian_filter(dx * f, .7)
    return np.clip(np.dstack([nd.map_coordinates(u[..., i], [yy + dy, xx + dx], order=1, mode="nearest") for i in range(3)]), 0, 1)
@functools.lru_cache(10)
def ficha_hr(nome, v, Z=4):
    b = json.load(open(RAIZ / "fundacao/vistas" / nome / "info.json"))["vistas"][v]["bbox"]; c = np.asarray(Image.open(Tr.PAN / f"{nome}RefAnime.png").convert("RGB").crop((b[0] - F, b[1] - F, b[2] + F, b[3] + F))) / 255.
    f = AQ / "tmp" / f"hr_{nome}_{v}_{Z}.npy"
    if not f.exists():                                                     # grava a parte e troca de uma vez: outro processo nunca ve o arquivo pela metade
        t = f.with_name(f"{f.stem}.{os.getpid()}.npy"); np.save(t, nitida(c, Z).astype(np.float32)); os.replace(t, f)
    return np.load(f), c
