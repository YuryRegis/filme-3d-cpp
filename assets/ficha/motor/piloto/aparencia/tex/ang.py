"""recortes ampliados. uso: ang <nome> <saida.png> <guinadas> <altura> <modo> y0 y1 [zoom] [x0 x1]"""
import sys; from tex.pinta import *; import renderizar as Rz; from concurrent.futures import ProcessPoolExecutor
def um(q):
    n, y, h, mo = q; a = Rz.png(render(n, y, h, 2, modo=mo)); o = Image.new("RGB", a.size, (24, 24, 30)); o.paste(a, (0, 0), a); return np.asarray(o)
if __name__ == "__main__":
    n, f = sys.argv[1:3]; A = [float(x) for x in sys.argv[3].split(",")]; h = int(sys.argv[4]); mo = sys.argv[5]; b = [float(x) for x in sys.argv[6:8]]; z = int(sys.argv[8]) if len(sys.argv) > 8 else 1; c = [float(x) for x in sys.argv[9:11]] or [0, 1]
    with ProcessPoolExecutor(2) as ex: I = list(ex.map(um, [(n, y, h, mo) for y in A]))
    I = [np.kron(i[int(b[0] * i.shape[0]):int(b[1] * i.shape[0]), int(c[0] * i.shape[1]):int(c[1] * i.shape[1])], np.ones((z, z, 1), np.uint8)) for i in I]; Image.fromarray(np.hstack(I)).save(f)
