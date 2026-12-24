"""prova do retrato grande: so a camera (guinada, inclinacao) e ajustada. uso: retrato girl <rodada> [modo]"""
from tex.avalia import *
def cena(n, y, pt, m, E=380, S=2, sem=()):
    cfg = config(n); H, W = int(.46 * E) * S, int(.5 * E) * S; q = dict(W=W, H=H, cx=W / 2, cy=1.06 * E * S, escala=E * S, pitch=pt); lin, a, T = pinta(n, y, E, S, m, cfg, enq=q, sem=sem); return Rz.png(saida(lin, a, S, cfg, E / 300))
def t(q): n, y, pt, m = q; return y, pt, Av.resumo(C.comparar(cena(n, y, pt, m), f"{n}/retrato"))
if __name__ == "__main__":
    n, r = sys.argv[1:3]; m = sys.argv[3] if len(sys.argv) > 3 else "chaves"; p0 = Gb.cameras(n)["frente"]["pitch"]; print("pitch base", p0); d = AQ / "saida/tex" / r; d.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(2) as ex: L = list(ex.map(t, [(n, y, p0 + dp, m) for y in (8, 14, 20, 26) for dp in (-8, -3, 0, 5)]))
    b = max(L, key=lambda x: x[2]["estrita"] + x[2]["visual"]); print([(x[0], round(x[1]), round(x[2]["visual"], 1), round(x[2]["estrita"], 1)) for x in L], flush=True); im = cena(n, b[0], b[1], m, 900, 2); im.save(d / f"retrato_{m}.png"); R = C.comparar(cena(n, b[0], b[1], m), f"{n}/retrato", saida=str(d)); x = Av.resumo(R); json.dump(dict(yaw=b[0], pitch=b[1], **x), open(d / f"retrato_{m}.json", "w")); print(m, b[0], b[1], {k: (round(v, 2) if isinstance(v, float) else v) for k, v in x.items() if not isinstance(v, dict)})
