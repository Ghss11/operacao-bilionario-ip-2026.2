# ferramentas/gerar_rua.py
# Desenha a rua com as 3 mansões (assets/mapas/rua.png) e o arquivo do Tiled com paredes,
# portas e início (assets/mapas/rua.tmj), no mesmo formato dos outros mapas.
# Usa peças do LPC Revised (ElizaWy/LPC, OGA-BY 3.0): telhados, janelas, portas, cerca.
# Rodar:  python ferramentas/gerar_rua.py <pasta do LPC>
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

LPC = sys.argv[1] if len(sys.argv) > 1 else "assets/lpc"
SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "mapas")
W, H = 2400, 1000
R = random.Random(11)
FONTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
if not os.path.exists(FONTE):
    FONTE = None

img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
d = ImageDraw.Draw(img)
luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))      # brilhos (somados no fim)
paredes, portas = [], []


def spr(arquivo, caixa):
    return Image.open(os.path.join(LPC, arquivo)).convert("RGBA").crop(caixa)


def ladrilhar(alvo, textura, caixa):
    x0, y0, x1, y1 = caixa
    tw, th = textura.size
    camada = Image.new("RGBA", (x1 - x0, y1 - y0))
    for y in range(0, y1 - y0, th):
        for x in range(0, x1 - x0, tw):
            camada.paste(textura, (x, y))
    alvo.alpha_composite(camada, (x0, y0))


def brilho(cx, cy, r, cor, forca=0.6):
    g = Image.new("RGBA", (r * 2, r * 2), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    for k in range(r, 0, -2):
        a = int(255 * forca * (1 - k / r) ** 1.6)
        gd.ellipse((r - k, r - k, r + k, r + k), fill=tuple(cor) + (a,))
    luz.alpha_composite(g, (int(cx - r), int(cy - r)))


def texto(x, y, msg, tam, cor, centro=True):
    f = ImageFont.truetype(FONTE, tam) if FONTE else ImageFont.load_default()
    bb = d.textbbox((0, 0), msg, font=f)
    if centro:
        x -= (bb[2] - bb[0]) // 2
    d.text((x, y), msg, font=f, fill=cor)


# ------------------------------------------------------------------ chão
# grama com variação de pixel
grama = Image.new("RGBA", (W, H))
gp = grama.load()
for y in range(H):
    for x in range(W):
        n = (x * 7 + y * 13 + (x * y) % 17) % 23
        base = (62, 118, 52) if n < 15 else (70, 128, 58) if n < 21 else (54, 104, 46)
        gp[x, y] = base + (255,)
img.alpha_composite(grama)
for _ in range(2200):                                   # tufinhos
    x, y = R.randrange(W), R.randrange(H)
    d.line((x, y, x + R.choice((-1, 1)), y - 2), fill=(96, 158, 70, 255))

# calçada de cima (y 590-670), rua (670-850), calçada de baixo (850-905)
CAL1, RUA0, RUA1, CAL2 = 590, 670, 850, 905
for y in range(CAL1, RUA0, 20):
    for x in range(0, W, 40):
        off = 20 if (y // 20) % 2 else 0
        d.rectangle((x - off, y, x - off + 38, y + 18), fill=(184, 180, 170, 255), outline=(150, 146, 138, 255))
d.rectangle((0, RUA0 - 6, W, RUA0), fill=(120, 116, 110, 255))                     # meio-fio
d.rectangle((0, RUA0, W, RUA1), fill=(52, 54, 60, 255))                            # asfalto
for _ in range(9000):
    x, y = R.randrange(W), R.randrange(RUA0, RUA1)
    c = R.choice(((60, 62, 68), (46, 48, 54), (66, 68, 74)))
    d.point((x, y), fill=c + (255,))
for x in range(0, W, 120):                                                          # faixa amarela
    d.rectangle((x + 20, (RUA0 + RUA1) // 2 - 3, x + 90, (RUA0 + RUA1) // 2 + 3), fill=(232, 196, 60, 255))
for y in (RUA0 + 10, RUA1 - 14):                                                    # faixas brancas
    d.line((0, y, W, y), fill=(210, 210, 210, 255), width=2)
d.rectangle((0, RUA1, W, RUA1 + 6), fill=(120, 116, 110, 255))
for y in range(RUA1 + 6, CAL2, 20):
    for x in range(0, W, 40):
        off = 20 if (y // 20) % 2 else 0
        d.rectangle((x - off, y, x - off + 38, y + 18), fill=(184, 180, 170, 255), outline=(150, 146, 138, 255))
# faixa de pedestres na frente de cada mansão
for cx in (440, 1200, 1960):
    for k in range(6):
        d.rectangle((cx - 70 + k * 26, RUA0 + 22, cx - 70 + k * 26 + 14, RUA1 - 26), fill=(226, 226, 222, 255))


# ------------------------------------------------------------------ árvores, postes, arbustos
def arvore(cx, cy, r=34, colide=True):
    d.ellipse((cx - r, cy + r - 10, cx + r, cy + r + 12), fill=(36, 74, 32, 255))
    d.rectangle((cx - 5, cy + 10, cx + 5, cy + r + 4), fill=(96, 64, 38, 255), outline=(50, 34, 20, 255))
    for k, (dx, dy, rr, c) in enumerate([(0, 0, r, (40, 96, 44)), (-r // 3, -r // 4, r * 2 // 3, (54, 118, 52)),
                                         (r // 3, -r // 3, r // 2, (70, 140, 62)), (-r // 4, -r // 2, r // 3, (96, 166, 80))]):
        d.ellipse((cx + dx - rr, cy + dy - rr, cx + dx + rr, cy + dy + rr), fill=c + (255,),
                  outline=(24, 60, 28, 255) if k == 0 else None)
    if colide:
        paredes.append((cx - 10, cy + r - 8, 20, 14))


def arbusto(x0, y0, x1, y1, colide=True):
    d.rounded_rectangle((x0, y0, x1, y1), radius=10, fill=(44, 104, 46, 255), outline=(24, 60, 28, 255))
    for x in range(x0 + 6, x1 - 6, 14):
        d.ellipse((x - 6, y0 - 4, x + 8, y0 + 10), fill=(60, 126, 56, 255))
    if colide:
        paredes.append((x0, y0, x1 - x0, y1 - y0))


def poste(x, y):
    d.ellipse((x - 10, y + 4, x + 10, y + 12), fill=(120, 116, 108, 255))
    d.rectangle((x - 3, y - 70, x + 3, y + 8), fill=(40, 42, 48, 255), outline=(20, 20, 24, 255))
    d.line((x, y - 70, x + 18, y - 76), fill=(40, 42, 48, 255), width=4)
    d.rounded_rectangle((x + 10, y - 82, x + 30, y - 72), radius=3, fill=(250, 236, 170, 255), outline=(20, 20, 24, 255))
    brilho(x + 20, y - 60, 70, (255, 230, 150), 0.45)
    paredes.append((x - 5, y, 10, 8))


for x in range(160, W, 400):
    poste(x, CAL1 + 52)
for x in range(80, W, 230):
    arvore(x + R.randint(-20, 20), CAL2 + 40, 28, colide=False)

# ------------------------------------------------------------------ mansões
TEL_CINZA = spr("Structure/Roofing/Hipped Shingle Roof A.png", (32, 32, 96, 96))
TEL_ESCURO = spr("Structure/Roofing/Hipped Shingle Roof A.png", (32, 192, 96, 256))
TEL_VERMELHO = spr("Structure/Roofing/Hipped Shingle Roof A.png", (512, 352, 576, 416))
JANELA_AZUL = spr("Structure/Windows/Ornamental Windows A.png", (32, 0, 64, 112))
JANELA_AMARELA = spr("Structure/Windows/Ornamental Windows A.png", (64, 0, 96, 112))
PORTA = spr("Structure/Doors/64x64px Arched Doors/Arched Double Doors A.png", (0, 0, 64, 96))
PORTA_ESC = spr("Structure/Doors/64x64px Arched Doors/Arched Double Doors A.png", (0, 96, 64, 192))
CERCA = spr("Structure/Fences/Ornamental Fence A.png", (0, 0, 32, 64))

MANSOES = [
    {"id": "braian", "x": 90, "empresa": "COINBAIXA", "titulo": "Mansão do Braian", "telha": TEL_VERMELHO,
     "parede": (204, 160, 52), "rejunte": (150, 112, 30), "detalhe": (247, 147, 26), "janela": JANELA_AMARELA,
     "porta": PORTA},
    {"id": "marcos", "x": 850, "empresa": "MITA", "titulo": "Mansão do Marcos", "telha": TEL_CINZA,
     "parede": (226, 230, 238), "rejunte": (180, 186, 200), "detalhe": (63, 160, 255), "janela": JANELA_AZUL,
     "porta": PORTA},
    {"id": "jesen", "x": 1610, "empresa": "NVIDRO", "titulo": "Mansão do Jesen", "telha": TEL_ESCURO,
     "parede": (40, 42, 48), "rejunte": (26, 28, 32), "detalhe": (118, 210, 30), "janela": JANELA_AZUL,
     "porta": PORTA_ESC},
]
ROOF0, ROOF1, FACE1, CERCA_Y = 70, 250, 440, 556

for m in MANSOES:
    x0 = m["x"]
    larg = 700
    cx = x0 + larg // 2
    bx0, bx1 = x0 + 40, x0 + larg - 40
    det = m["detalhe"]
    # gramado da frente + caminho de pedra até o portão
    d.rectangle((cx - 30, FACE1 + 24, cx + 30, CERCA_Y + 34), fill=(170, 164, 150, 255))
    for y in range(FACE1 + 26, CERCA_Y + 34, 16):
        for k in range(3):
            d.rounded_rectangle((cx - 28 + k * 19, y, cx - 28 + k * 19 + 17, y + 14), radius=3,
                                fill=(196, 190, 176, 255), outline=(140, 134, 122, 255))
    # cerca do fundo do terreno (desenhada antes da casa, fica atrás da chaminé)
    fundo_y = ROOF0 - 40
    for x in range(x0 + 10, x0 + larg - 6, 14):
        d.line((x, fundo_y - 20, x, fundo_y + 12), fill=(28, 28, 32, 255), width=3)
        d.polygon([(x - 3, fundo_y - 20), (x + 3, fundo_y - 20), (x, fundo_y - 27)], fill=(210, 170, 60, 255))
    for yy in (fundo_y - 13, fundo_y + 6):
        d.line((x0 + 10, yy, x0 + larg - 10, yy), fill=(28, 28, 32, 255), width=3)
    # sombra da casa
    d.rectangle((bx0 + 10, FACE1, bx1 + 10, FACE1 + 18), fill=(40, 82, 36, 255))
    # telhado (visto de cima) com beiral
    ladrilhar(img, m["telha"], (bx0 - 16, ROOF0, bx1 + 16, ROOF1))
    d.rectangle((bx0 - 16, ROOF0, bx1 + 16, ROOF1), outline=(20, 20, 26, 255), width=3)
    d.rectangle((bx0 - 16, ROOF1 - 8, bx1 + 16, ROOF1), fill=(30, 30, 36, 255))                 # beiral
    d.rectangle((bx1 - 110, ROOF0 - 30, bx1 - 76, ROOF0 + 30), fill=(120, 70, 50, 255), outline=(40, 24, 18, 255))  # chaminé
    d.rectangle((bx1 - 114, ROOF0 - 36, bx1 - 72, ROOF0 - 28), fill=(90, 54, 40, 255), outline=(40, 24, 18, 255))
    # fachada
    d.rectangle((bx0, ROOF1, bx1, FACE1), fill=m["parede"] + (255,))
    for y in range(ROOF1 + 12, FACE1, 14):                                                     # textura de tijolo/painel
        off = 18 if (y // 14) % 2 else 0
        d.line((bx0, y, bx1, y), fill=m["rejunte"] + (255,))
        for x in range(bx0 + off, bx1, 36):
            d.line((x, y - 14, x, y), fill=m["rejunte"] + (255,))
    d.rectangle((bx0, ROOF1, bx1, FACE1), outline=(20, 20, 26, 255), width=3)
    d.rectangle((bx0, FACE1 - 10, bx1, FACE1), fill=tuple(int(c * 0.7) for c in m["parede"]) + (255,))   # rodapé
    d.line((bx0, ROOF1 + 4, bx1, ROOF1 + 4), fill=det + (255,), width=4)                       # faixa da cor da empresa
    # janelas (cinco de cada lado da porta)
    for k in range(8):
        jx = bx0 + 30 + k * 76 + (64 if k >= 4 else 0)
        if jx + 32 > bx1 - 20:
            continue
        img.alpha_composite(m["janela"], (jx, ROOF1 + 30))
        brilho(jx + 16, ROOF1 + 80, 40, (255, 230, 150) if m["janela"] is JANELA_AMARELA else (170, 220, 255), 0.35)
    # pórtico: colunas, degraus e porta
    d.rectangle((cx - 72, ROOF1 + 30, cx + 72, ROOF1 + 46), fill=(232, 226, 210, 255), outline=(60, 56, 50, 255))
    for px_ in (cx - 66, cx + 54):
        d.rectangle((px_, ROOF1 + 46, px_ + 12, FACE1), fill=(236, 232, 220, 255), outline=(70, 66, 60, 255))
        d.line((px_ + 3, ROOF1 + 48, px_ + 3, FACE1 - 2), fill=(255, 255, 255, 255))
    img.alpha_composite(m["porta"], (cx - 32, FACE1 - 96))
    for k in range(3):
        d.rectangle((cx - 52 + k * 4, FACE1 + k * 8, cx + 52 - k * 4, FACE1 + 8 + k * 8),
                    fill=(200, 196, 186, 255), outline=(120, 116, 108, 255))
    # placa da empresa em cima da porta
    d.rounded_rectangle((cx - 110, ROOF1 - 34, cx + 110, ROOF1 + 4), radius=6, fill=(16, 18, 22, 255), outline=det + (255,), width=3)
    texto(cx, ROOF1 - 28, m["empresa"], 22, det + (255,))
    brilho(cx, ROOF1 - 14, 110, det, 0.55)
    # logo de cada empresa no telhado
    lx, ly = cx, ROOF0 + 92
    if m["id"] == "braian":                                    # moeda com B
        d.ellipse((lx - 34, ly - 34, lx + 34, ly + 34), fill=(247, 170, 40, 255), outline=(150, 90, 10, 255), width=4)
        texto(lx, ly - 24, "B", 40, (255, 255, 255, 255))
    elif m["id"] == "marcos":                                  # símbolo de infinito azul
        for s in (-1, 1):
            d.ellipse((lx + s * 18 - 20, ly - 16, lx + s * 18 + 20, ly + 16), outline=(63, 160, 255, 255), width=8)
    else:                                                      # chip verde
        d.rectangle((lx - 26, ly - 26, lx + 26, ly + 26), fill=(118, 210, 30, 255), outline=(10, 12, 14, 255), width=3)
        d.rectangle((lx - 14, ly - 14, lx + 14, ly + 14), fill=(16, 18, 22, 255))
        for k in range(-20, 24, 10):
            for (a, b, c_, e) in ((lx + k, ly - 34, lx + k, ly - 27), (lx + k, ly + 27, lx + k, ly + 34),
                                  (lx - 34, ly + k, lx - 27, ly + k), (lx + 27, ly + k, lx + 34, ly + k)):
                d.line((a, b, c_, e), fill=(118, 210, 30, 255), width=3)
        brilho(lx, ly, 70, (118, 210, 30), 0.5)
    # luminárias da porta
    for px_ in (cx - 84, cx + 76):
        d.rectangle((px_, ROOF1 + 70, px_ + 8, ROOF1 + 84), fill=(250, 236, 170, 255), outline=(30, 30, 30, 255))
        brilho(px_ + 4, ROOF1 + 80, 34, (255, 226, 150), 0.5)
    # jardim: arbustos e árvores
    arbusto(bx0 + 10, FACE1 + 30, bx0 + 200, FACE1 + 54)
    arbusto(bx1 - 200, FACE1 + 30, bx1 - 10, FACE1 + 54)
    arvore(bx0 + 250, FACE1 + 70, 24)
    arvore(bx1 - 250, FACE1 + 70, 24)
    # cerca com portão aberto no meio
    for x in range(x0 + 10, x0 + larg - 10, 14):           # grade de ferro preta com pontas douradas
        if abs(x - cx) < 58:
            continue
        d.line((x, CERCA_Y - 26, x, CERCA_Y + 18), fill=(28, 28, 32, 255), width=3)
        d.polygon([(x - 3, CERCA_Y - 26), (x + 3, CERCA_Y - 26), (x, CERCA_Y - 33)], fill=(210, 170, 60, 255))
    for yy in (CERCA_Y - 18, CERCA_Y + 10):
        for a, b in ((x0 + 10, cx - 58), (cx + 58, x0 + larg - 10)):
            d.line((a, yy, b, yy), fill=(28, 28, 32, 255), width=3)
    # laterais da cerca: fecham o lote dos dois lados, da frente até o fundo do terreno
    for lx in (x0 + 10, x0 + larg - 10):
        topo_cerca = ROOF0 - 40
        d.rectangle((lx - 4, topo_cerca - 6, lx + 4, CERCA_Y + 10), fill=(40, 82, 36, 255))     # sombrinha na grama
        for dx in (-5, 5):                                # dois corrimãos de ferro (vistos de cima)
            d.line((lx + dx, topo_cerca - 10, lx + dx, CERCA_Y + 10), fill=(28, 28, 32, 255), width=3)
        for yy in range(topo_cerca, CERCA_Y + 6, 14):     # barras com ponta dourada
            d.line((lx - 6, yy, lx + 6, yy), fill=(28, 28, 32, 255), width=3)
            d.rectangle((lx - 2, yy - 3, lx + 2, yy + 1), fill=(210, 170, 60, 255), outline=(120, 90, 20, 255))
        d.rectangle((lx - 5, CERCA_Y - 30, lx + 5, CERCA_Y + 20), fill=(210, 204, 190, 255), outline=(80, 76, 70, 255))  # pilar do canto
        d.rectangle((lx - 7, CERCA_Y - 36, lx + 7, CERCA_Y - 28), fill=det + (255,), outline=(30, 30, 30, 255))
    for px_ in (cx - 56, cx + 46):                                               # pilares do portão
        d.rectangle((px_, CERCA_Y - 30, px_ + 10, CERCA_Y + 20), fill=(210, 204, 190, 255), outline=(80, 76, 70, 255))
        d.rectangle((px_ - 3, CERCA_Y - 36, px_ + 13, CERCA_Y - 28), fill=det + (255,), outline=(30, 30, 30, 255))
    # colisões: casa, cerca (menos o portão), laterais do lote
    paredes.append((bx0 - 16, ROOF0 - 36, bx1 - bx0 + 32, FACE1 - ROOF0 + 36))
    paredes.append((x0 + 10, CERCA_Y + 8, cx - 56 - (x0 + 10), 16))
    paredes.append((cx + 56, CERCA_Y + 8, x0 + larg - 10 - (cx + 56), 16))
    paredes.append((x0 + 3, ROOF0 - 60, 14, CERCA_Y + 24 - (ROOF0 - 60)))
    paredes.append((x0 + larg - 17, ROOF0 - 60, 14, CERCA_Y + 24 - (ROOF0 - 60)))
    # porta (área para entrar): em cima dos degraus
    portas.append({"id": m["id"], "titulo": m["titulo"], "rect": (cx - 44, FACE1 + 4, 88, 28)})

# entre as mansões: canteiros com árvores
for x in (810, 1570):
    arvore(x, 330, 36)
    arvore(x, 470, 30)
# placa da rua no começo
d.rectangle((40, CAL1 - 4, 46, CAL1 + 60), fill=(60, 62, 66, 255))
d.rounded_rectangle((8, CAL1 - 44, 232, CAL1 - 6), radius=5, fill=(30, 110, 60, 255), outline=(240, 240, 240, 255), width=3)
texto(120, CAL1 - 36, "RUA DOS BILIONÁRIOS", 14, (255, 255, 255, 255))
paredes.append((38, CAL1 + 50, 10, 10))

# bordas do mapa
paredes += [(0, 0, W, ROOF0 - 40), (0, 0, 8, H), (W - 8, 0, 8, H), (0, H - 30, W, 30)]

# luz por cima (soma)
img = Image.alpha_composite(img, Image.new("RGBA", (W, H), (0, 0, 0, 0)))
base = img.convert("RGB")
brilho_rgb = luz.convert("RGB")
from PIL import ImageChops
img = ImageChops.add(base, Image.composite(brilho_rgb, Image.new("RGB", (W, H)), luz.getchannel("A")))

os.makedirs(SAIDA, exist_ok=True)
img.save(os.path.join(SAIDA, "rua.png"))


# ------------------------------------------------------------------ .tmj (Tiled), mesmo formato dos mapas
def obj(oid, x, y, w, h, nome, classe, props=None, ponto=False):
    o = {"id": oid, "name": nome, "type": classe, "x": x, "y": y, "width": w, "height": h, "rotation": 0, "visible": True}
    if props:
        o["properties"] = [{"name": k, "type": "string", "value": v} for k, v in props.items()]
    if ponto:
        o["point"] = True
    return o


objs, oid = [], 1
for p in paredes:
    objs.append(obj(oid, *p, "parede", "parede"))
    oid += 1
for p in portas:
    objs.append(obj(oid, *p["rect"], p["titulo"], "porta", {"mansao": p["id"]}))
    oid += 1
objs.append(obj(oid, 0, 0, W, H, "Rua dos Bilionários", "sala"))
oid += 1
objs.append(obj(oid, 120, CAL1 + 40, 0, 0, "inicio", "inicio", ponto=True))
oid += 1
mapa = {"type": "map", "version": "1.10", "orientation": "orthogonal", "renderorder": "right-down",
        "width": W // 40, "height": H // 40, "tilewidth": 40, "tileheight": 40, "infinite": False,
        "layers": [{"type": "imagelayer", "id": 1, "name": "mapa", "image": "rua.png", "x": 0, "y": 0, "opacity": 1, "visible": True},
                   {"type": "objectgroup", "id": 2, "name": "objetos", "objects": objs, "opacity": 1, "visible": True,
                    "x": 0, "y": 0, "draworder": "topdown"}],
        "tilesets": [], "nextlayerid": 3, "nextobjectid": oid,
        "properties": [{"name": "andar", "type": "string", "value": "Rua dos Bilionários"},
                       {"name": "mansao", "type": "string", "value": "Rua"}]}
json.dump(mapa, open(os.path.join(SAIDA, "rua.tmj"), "w"), ensure_ascii=False, indent=1)
print("criado mapas/rua.png e mapas/rua.tmj", len(paredes), "paredes,", len(portas), "portas")
