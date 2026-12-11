# ferramentas/montar_rua.py
# Monta o mapa da RUA a partir da arte pronta do grupo (rua_dos_bilionarios.png, 1600 x 1160):
#   - assets/mapas/rua.png  (a arte aumentada 1,5x, para a jogadora ficar do tamanho certo)
#   - assets/mapas/rua.tmj  (paredes, portas das 3 mansões e início, no formato do Tiled)
# As posições abaixo estão em pixels da arte ORIGINAL; o script multiplica pela ESCALA.
# Rodar:  python ferramentas/montar_rua.py <arte.png>
import json
import os
import sys

from PIL import Image

ARTE = sys.argv[1]
SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "mapas")
ESCALA = 1.5

# Coisas desenhadas na arte que a gente apaga (ficariam paradas no meio do jogo):
# (de onde copiar o pedaço de calçada limpa, para onde)
REMENDOS = [((201, 486, 241, 524), (726, 486)), ((186, 494, 201, 524), (711, 494))]   # bonequinha de vermelho do lado do correio da Mita

# Portas: área em frente a cada porta (onde a jogadora aperta E)
PORTAS = [
    ("braian", "Mansão do Braian", (228, 335, 96, 35)),
    ("marcos", "Mansão do Marcos", (755, 335, 92, 35)),
    ("jesen", "Mansão do Jesen", (1276, 335, 98, 35)),
]
INICIO = (800, 975)                     # na praça, entre os canteiros, de frente para a rua

PAREDES = [
    # mansões: tudo acima da calçada é parede, menos os caminhos até as portas
    (0, 0, 1600, 350), (0, 350, 222, 92), (328, 350, 422, 92), (850, 350, 425, 92), (1373, 350, 227, 92),
    # calçada de cima: árvores, correios, bancos, lixeiras e postes
    (32, 462, 56, 46), (150, 455, 50, 60), (325, 468, 70, 24), (397, 462, 52, 48), (548, 486, 24, 26),
    (570, 462, 58, 48), (675, 455, 50, 60), (857, 468, 70, 24), (937, 462, 52, 48), (1028, 486, 24, 26),
    (1094, 462, 56, 48), (1198, 455, 52, 60), (1397, 468, 70, 24), (1466, 462, 54, 48),
    (224, 525, 12, 12), (514, 525, 12, 12), (1054, 525, 12, 12), (1284, 525, 12, 12),
    # carros na rua
    (52, 570, 190, 85), (700, 720, 185, 85), (1240, 572, 195, 85),
    # calçada de baixo: postes, canteiros, o segurança e a vizinha com o cachorro
    (124, 835, 12, 12), (554, 835, 12, 12), (1034, 835, 12, 12), (1464, 835, 12, 12),
    (415, 858, 55, 55), (735, 858, 55, 55), (1220, 858, 60, 60), (318, 884, 24, 20), (998, 876, 62, 26),
    # gramado: portaria, cancela, árvores, placa
    (228, 945, 155, 100), (375, 984, 45, 12), (30, 970, 85, 75), (420, 965, 85, 80), (130, 1065, 85, 85),
    (1085, 1060, 85, 85), (1385, 1065, 80, 80), (1485, 980, 80, 75), (1220, 960, 240, 50), (1335, 1010, 10, 35),
    # praça: canteiros, postes, chafariz e bancos
    (600, 958, 120, 32), (880, 958, 120, 32), (652, 998, 14, 14), (932, 998, 14, 14),
    (746, 1006, 108, 108), (608, 1098, 68, 22), (925, 1098, 68, 22),
    # bordas do mapa
    (0, 0, 8, 1160), (1592, 0, 8, 1160), (0, 1150, 1600, 10),
]


def esc(r):
    return [round(v * ESCALA) for v in r]


arte = Image.open(ARTE).convert("RGB")
for caixa, destino in REMENDOS:
    arte.paste(arte.crop(caixa), destino)
W, H = round(arte.width * ESCALA), round(arte.height * ESCALA)
os.makedirs(SAIDA, exist_ok=True)
arte.resize((W, H), Image.LANCZOS).save(os.path.join(SAIDA, "rua.png"))


def obj(oid, x, y, w, h, nome, classe, props=None, ponto=False):
    o = {"id": oid, "name": nome, "type": classe, "x": x, "y": y, "width": w, "height": h, "rotation": 0, "visible": True}
    if props:
        o["properties"] = [{"name": k, "type": "string", "value": v} for k, v in props.items()]
    if ponto:
        o["point"] = True
    return o


objs = []
for p in PAREDES:
    objs.append(obj(len(objs) + 1, *esc(p), "parede", "parede"))
for pid, titulo, r in PORTAS:
    objs.append(obj(len(objs) + 1, *esc(r), titulo, "porta", {"mansao": pid}))
objs.append(obj(len(objs) + 1, 0, 0, W, H, "Rua dos Bilionários", "sala"))
objs.append(obj(len(objs) + 1, *esc(INICIO), 0, 0, "inicio", "inicio", ponto=True))
mapa = {"type": "map", "version": "1.10", "orientation": "orthogonal", "renderorder": "right-down",
        "width": W // 40, "height": H // 40, "tilewidth": 40, "tileheight": 40, "infinite": False,
        "layers": [{"type": "imagelayer", "id": 1, "name": "mapa", "image": "rua.png", "x": 0, "y": 0, "opacity": 1, "visible": True},
                   {"type": "objectgroup", "id": 2, "name": "objetos", "objects": objs, "opacity": 1, "visible": True,
                    "x": 0, "y": 0, "draworder": "topdown"}],
        "tilesets": [], "nextlayerid": 3, "nextobjectid": len(objs) + 1,
        "properties": [{"name": "andar", "type": "string", "value": "Rua dos Bilionários"},
                       {"name": "mansao", "type": "string", "value": "Rua"}]}
with open(os.path.join(SAIDA, "rua.tmj"), "w", encoding="utf-8") as f:
    json.dump(mapa, f, ensure_ascii=False, indent=1)
print(f"rua.png ({W} x {H}) e rua.tmj: {len(PAREDES)} paredes, {len(PORTAS)} portas")
