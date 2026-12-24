"""uso: renderizar.py --nome girl (--vista frente|34frente|perfil|34costas|costas | --yaw N) [--altura PX] [--saida arq.png] [--sem rosto,linha,...] [--sim] [--exp '{"boca_abre":1}']
altura = altura da figura em px (a ficha tem ~300). Saida RGBA."""
import argparse
from base import *
from PIL import Image
import pintar as Pt, desenho as De
_C = {}
def gbuffer(nome, yaw, pitch, escala, deformado=True, sim=False):
    if sim: import gb_simulado as G; return G.gbuffer(nome, yaw, pitch, escala)
    if not oficial(nome): import gb_prov as G; return G.gbuffer(nome, yaw, pitch, escala)
    sys.path.insert(0, str(GEO)); import gbuffer as G; g = G.gbuffer(yaw, pitch, escala, deformado, nome); g["profundidade"] = np.where(g["peca"] >= 0, g["profundidade"], -9.); return g
def frente_rosto(nome, sim):
    """superficie frontal do rosto (x,y -> z) para prender ancoras; igual para todos os angulos."""
    if (nome, sim) not in _C:
        g = gbuffer(nome, 0, 0, 600, False, sim); y, x = np.where(g["peca"] == list(g["pecas"]).index("pele_cabeca")); P = g["pos"][y, x]; _C[nome, sim] = (cKDTree(P[:, :2]), P[:, 2])
    return _C[nome, sim]
def renderizar(nome, yaw, altura=300, pitch=None, S=None, cfg=None, deformado=True, sim=False, exp=None, sem=(), des=None, acab=True, cam=None):
    cfg = cfg or config(nome); S = S or max(2, int(np.ceil(1200 / altura))); k = altura / 300; g = gbuffer(nome, yaw, pitch or 0, altura * S, deformado, sim); g["frente_rosto"] = frente_rosto(nome, sim)
    g = {**limpa(g, cfg["limpa_px"] * k * S), "frente_rosto": g["frente_rosto"]}; T = Tela(g, k * S, yaw); des = des if des is not None else De.Desenho(cfg, AQ / "desenho" / f"{nome}.json"); lin, a = Pt.pintar(T, cfg, des, exp, sem)
    if not acab: cfg = {**cfg, "acabamento": {"sigma_px": 0}}
    return Pt.reduzir(lin, a, S, cfg, min(k, 1.))              # acima da ficha o acabamento fica em 0,5 px da saida, sem embacar
def png(a): return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8"), "RGBA")
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--nome", default="girl"); ap.add_argument("--vista"); ap.add_argument("--yaw", type=float); ap.add_argument("--altura", type=int, default=300); ap.add_argument("--saida"); ap.add_argument("--sem", default=""); ap.add_argument("--sim", action="store_true"); ap.add_argument("--exp"); ap.add_argument("--rigido", action="store_true")
    a = ap.parse_args(); yaw, pitch = a.yaw, 0
    if a.vista and not a.sim: c = camera(a.nome, a.vista); yaw, pitch = c["yaw"], c.get("pitch", 0)
    elif a.vista: yaw = [30, 0, 90, 130, 180][V.index(a.vista)]
    s = a.saida or str(AQ / "saida" / f"{a.nome}_{a.vista or int(yaw)}_{a.altura}.png"); png(renderizar(a.nome, yaw, a.altura, pitch, deformado=not a.rigido, sim=a.sim, exp=json.loads(a.exp) if a.exp else None, sem=a.sem.split(","))).save(s); print(s)
