# ferramentas/gerar_rua.py
# Desenha a rua com as 3 mansões (mapas/rua.png) e o arquivo do Tiled com paredes,
# portas e início (mapas/rua.tmj), no mesmo formato dos outros mapas.
# Usa peças do LPC Revised (ElizaWy/LPC, OGA-BY 3.0): telhados, janelas, portas, cerca.
# Rodar:  python ferramentas/gerar_rua.py <pasta do LPC>
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

LPC = sys.argv[1] if len(sys.argv) > 1 else "assets/lpc"
SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mapas")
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

# ------------------------------------------------------------------ coisas da rua
def escurecer(cor, f=0.6):
    return tuple(int(c * f) for c in cor[:3]) + (255,)


def clarear(cor, f=0.35):
    return tuple(int(c + (255 - c) * f) for c in cor[:3]) + (255,)


def carro(x, y, cor, frente=1, tipo="normal", w=140, h=60, colide=True):
    """Carro visto de cima. frente=1: virado para a direita; -1: para a esquerda."""
    cor = tuple(cor)
    d.rounded_rectangle((x + 6, y + 8, x + w + 6, y + h + 8), radius=16, fill=(20, 22, 26, 150))      # sombra
    for wx in (x + 20, x + w - 46):                                                                     # rodas
        for wy in (y - 4, y + h - 8):
            d.rounded_rectangle((wx, wy, wx + 26, wy + 12), radius=4, fill=(18, 18, 20, 255))
    d.rounded_rectangle((x, y, x + w, y + h), radius=16, fill=cor + (255,), outline=(16, 16, 20, 255), width=3)
    d.line((x + 12, y + 8, x + w - 12, y + 8), fill=clarear(cor, 0.45), width=3)                       # reflexo
    frente_x = x + w if frente > 0 else x
    tras_x = x if frente > 0 else x + w
    s = frente
    # para-brisa, teto e vidro de trás
    pb = [(frente_x - s * 34, y + 8), (frente_x - s * 52, y + 12), (frente_x - s * 52, y + h - 12), (frente_x - s * 34, y + h - 8)]
    d.polygon(pb, fill=(44, 62, 84, 255), outline=(16, 16, 20, 255))
    d.line((frente_x - s * 38, y + 14, frente_x - s * 46, y + 26), fill=(150, 190, 220, 255), width=2)
    if tipo == "limusine":
        teto = (min(tras_x + s * 30, frente_x - s * 52), y + 12, max(tras_x + s * 30, frente_x - s * 52), y + h - 12)
        d.rectangle(teto, fill=escurecer(cor, 0.8), outline=(16, 16, 20, 255))
        for k in range(1, 5):                                                                           # janelas laterais
            jx = teto[0] + k * (teto[2] - teto[0]) // 5
            d.rectangle((jx - 10, y + 4, jx + 10, y + 9), fill=(44, 62, 84, 255))
            d.rectangle((jx - 10, y + h - 9, jx + 10, y + h - 4), fill=(44, 62, 84, 255))
    else:
        tx0, tx1 = sorted((frente_x - s * 52, tras_x + s * 34))
        d.rectangle((tx0, y + 12, tx1, y + h - 12), fill=escurecer(cor, 0.82) if tipo != "esporte" else (30, 32, 38, 255),
                    outline=(16, 16, 20, 255))
        tv = [(tras_x + s * 34, y + 12), (tras_x + s * 22, y + 14), (tras_x + s * 22, y + h - 14), (tras_x + s * 34, y + h - 12)]
        d.polygon(tv, fill=(44, 62, 84, 255), outline=(16, 16, 20, 255))
    if tipo == "taxi":
        d.rounded_rectangle(((tx0 + tx1) // 2 - 14, y + h // 2 - 8, (tx0 + tx1) // 2 + 14, y + h // 2 + 8), radius=3,
                            fill=(250, 250, 240, 255), outline=(16, 16, 20, 255))
        texto((tx0 + tx1) // 2, y + h // 2 - 6, "TAXI", 9, (20, 20, 20, 255))
        for k in range(0, w - 20, 16):                                                                  # xadrez
            d.rectangle((x + 10 + k, y + h - 6, x + 18 + k, y + h - 3), fill=(20, 20, 20, 255))
    if tipo == "esporte":                                                                               # faixas no capô
        for dy in (-7, 3):
            d.line((frente_x - s * 4, y + h // 2 + dy, frente_x - s * 32, y + h // 2 + dy), fill=(250, 250, 250, 255), width=4)
    # faróis e lanternas
    for fy in (y + 6, y + h - 14):
        d.rectangle((frente_x - (8 if s > 0 else 0), fy, frente_x + (0 if s > 0 else 8), fy + 8), fill=(255, 250, 210, 255))
        d.rectangle((tras_x - (0 if s > 0 else 6), fy, tras_x + (6 if s > 0 else 0), fy + 8), fill=(220, 30, 30, 255))
    for my in (y - 5, y + h + 1):                                                                       # retrovisores
        d.rectangle((frente_x - s * 48 - 4, my, frente_x - s * 48 + 4, my + 4), fill=escurecer(cor))
    if colide:
        paredes.append((x, y - 4, w, h + 8))


def semaforo(x, y, aceso="vermelho", lado=1):
    """Semáforo: poste no chão (x, y) e a caixa com as 3 luzes."""
    d.ellipse((x - 9, y - 3, x + 9, y + 5), fill=(110, 108, 104, 255))
    d.rectangle((x - 3, y - 86, x + 3, y), fill=(44, 46, 52, 255), outline=(18, 18, 22, 255))
    d.rectangle((min(x, x + lado * 26) - 3, y - 86, max(x, x + lado * 26) + 3, y - 81), fill=(44, 46, 52, 255))  # braço
    bx = x + lado * 26 - 10
    d.rounded_rectangle((bx, y - 120, bx + 20, y - 66), radius=4, fill=(26, 28, 32, 255), outline=(10, 10, 12, 255), width=2)
    cores = {"vermelho": (240, 40, 36), "amarelo": (250, 196, 40), "verde": (60, 230, 90)}
    for k, nome in enumerate(("vermelho", "amarelo", "verde")):
        cy_ = y - 111 + k * 17
        ligado = nome == aceso
        c = cores[nome] if ligado else escurecer(cores[nome], 0.3)[:3]
        d.ellipse((bx + 4, cy_ - 6, bx + 16, cy_ + 6), fill=c + (255,))
        if ligado:
            brilho(bx + 10, cy_, 30, cores[nome], 0.7)
    paredes.append((x - 6, y - 6, 12, 10))


def orelhao(x, y, cor=(245, 140, 30)):
    """Orelhão: a "concha" de fibra no poste, com o telefone dentro."""
    d.ellipse((x - 26, y - 6, x + 26, y + 8), fill=(40, 70, 36, 120))
    d.rectangle((x - 3, y - 40, x + 3, y), fill=(70, 72, 78, 255), outline=(20, 20, 24, 255))
    concha = (x - 26, y - 98, x + 26, y - 36)
    d.ellipse(concha, fill=cor + (255,), outline=escurecer(cor, 0.45), width=3)
    d.ellipse((x - 18, y - 88, x + 18, y - 42), fill=escurecer(cor, 0.55))
    d.ellipse((x - 14, y - 82, x + 14, y - 48), fill=(225, 225, 225, 255), outline=(60, 60, 60, 255))
    d.rectangle((x - 8, y - 76, x + 8, y - 54), fill=(40, 90, 170, 255), outline=(20, 20, 24, 255))       # telefone
    d.rounded_rectangle((x - 11, y - 80, x - 5, y - 58), radius=3, fill=(20, 20, 24, 255))               # fone
    for k in range(3):
        for j in range(3):
            d.point((x - 1 + j * 3, y - 72 + k * 4), fill=(230, 230, 230, 255))
    d.arc((x - 22, y - 96, x + 10, y - 60), 200, 260, fill=clarear(cor, 0.5), width=3)                    # brilho
    paredes.append((x - 10, y - 6, 20, 10))


def hidrante(x, y):
    d.ellipse((x - 12, y - 2, x + 12, y + 6), fill=(40, 40, 44, 110))
    d.rounded_rectangle((x - 8, y - 26, x + 8, y + 2), radius=4, fill=(214, 40, 36, 255), outline=(90, 14, 12, 255), width=2)
    d.ellipse((x - 9, y - 32, x + 9, y - 20), fill=(236, 70, 60, 255), outline=(90, 14, 12, 255), width=2)
    for dx in (-12, 7):
        d.rectangle((x + dx, y - 18, x + dx + 5, y - 11), fill=(190, 190, 196, 255), outline=(60, 60, 60, 255))
    paredes.append((x - 8, y - 6, 16, 10))


def lixeira(x, y, cor=(40, 140, 70), rotulo=None):
    d.ellipse((x - 14, y - 2, x + 14, y + 6), fill=(40, 40, 44, 110))
    d.rectangle((x - 11, y - 34, x + 11, y + 2), fill=cor + (255,), outline=escurecer(cor, 0.45), width=2)
    d.rectangle((x - 13, y - 38, x + 13, y - 32), fill=escurecer(cor, 0.7), outline=(20, 20, 24, 255))
    for k in (-5, 0, 5):
        d.line((x + k, y - 28, x + k, y - 4), fill=escurecer(cor, 0.7), width=2)
    if rotulo:
        texto(x, y - 24, rotulo, 8, (255, 255, 255, 255))
    paredes.append((x - 11, y - 8, 22, 10))


def bueiro(x, y):
    d.ellipse((x - 18, y - 10, x + 18, y + 10), fill=(70, 72, 76, 255), outline=(30, 30, 34, 255), width=2)
    for k in range(-12, 14, 6):
        d.line((x + k, y - 7, x + k, y + 7), fill=(34, 36, 40, 255), width=2)


def ponto_de_onibus(x0, y):
    """Abrigo do ponto de ônibus na calçada de baixo (y = chão)."""
    d.rectangle((x0 + 4, y - 4, x0 + 176, y + 4), fill=(40, 40, 44, 90))
    for px_ in (x0 + 8, x0 + 166):
        d.rectangle((px_, y - 76, px_ + 6, y), fill=(150, 156, 166, 255), outline=(50, 54, 60, 255))
    d.rectangle((x0 + 14, y - 66, x0 + 166, y - 20), fill=(150, 200, 230, 110), outline=(200, 230, 250, 255))   # vidro
    d.rectangle((x0 + 120, y - 62, x0 + 160, y - 24), fill=(250, 250, 250, 255), outline=(60, 60, 60, 255))     # cartaz
    texto(x0 + 140, y - 52, "NVIDRO", 8, (90, 170, 20, 255))
    texto(x0 + 140, y - 40, "GPU 9090", 7, (30, 30, 30, 255))
    d.rectangle((x0, y - 88, x0 + 180, y - 74), fill=(30, 90, 170, 255), outline=(16, 40, 80, 255), width=2)     # teto
    texto(x0 + 90, y - 87, "PONTO DE ÔNIBUS", 10, (255, 255, 255, 255))
    d.rectangle((x0 + 26, y - 18, x0 + 110, y - 10), fill=(140, 92, 50, 255), outline=(70, 44, 20, 255))         # banco
    for px_ in (x0 + 30, x0 + 100):
        d.rectangle((px_, y - 10, px_ + 4, y), fill=(60, 60, 64, 255))
    # placa
    d.rectangle((x0 + 190, y - 70, x0 + 194, y), fill=(70, 72, 78, 255))
    d.ellipse((x0 + 178, y - 96, x0 + 206, y - 68), fill=(30, 90, 170, 255), outline=(255, 255, 255, 255), width=2)
    texto(x0 + 192, y - 90, "BUS", 9, (255, 255, 255, 255))
    paredes.append((x0 + 6, y - 14, 172, 16))


def banca(x0, y0):
    """Banca de jornal no gramado de baixo."""
    d.rectangle((x0 + 6, y0 + 6, x0 + 126, y0 + 66), fill=(30, 50, 28, 140))
    d.rectangle((x0, y0, x0 + 120, y0 + 60), fill=(40, 110, 64, 255), outline=(16, 40, 24, 255), width=3)
    d.rectangle((x0 - 6, y0 - 10, x0 + 126, y0 + 4), fill=(220, 60, 40, 255), outline=(90, 20, 10, 255), width=2)
    for k in range(0, 132, 12):                                                                         # toldo listrado
        d.rectangle((x0 - 6 + k, y0 - 10, x0 + k, y0 + 4), fill=(250, 250, 240, 255))
    texto(x0 + 60, y0 + 8, "BANCA", 12, (255, 255, 255, 255))
    for k, c in enumerate(((247, 147, 26), (63, 160, 255), (118, 210, 30), (230, 230, 230), (220, 60, 60))):  # revistas
        d.rectangle((x0 + 8 + k * 22, y0 + 28, x0 + 26 + k * 22, y0 + 52), fill=c + (255,), outline=(30, 30, 30, 255))
        d.line((x0 + 11 + k * 22, y0 + 34, x0 + 23 + k * 22, y0 + 34), fill=(30, 30, 30, 255), width=2)
    paredes.append((x0 - 6, y0 - 10, 132, 72))


def banco_praca(x, y):
    d.rectangle((x + 4, y + 4, x + 84, y + 22), fill=(30, 50, 28, 120))
    for k in range(3):
        d.rectangle((x, y + k * 6, x + 80, y + k * 6 + 4), fill=(150, 98, 54, 255), outline=(80, 50, 24, 255))
    for px_ in (x + 6, x + 70):
        d.rectangle((px_, y + 16, px_ + 4, y + 22), fill=(40, 40, 44, 255))
    paredes.append((x, y, 80, 20))


# carros estacionados (longe das faixas de pedestre, em x 440, 1200 e 1960)
FAIXA1, FAIXA2 = RUA0 + 10, RUA1 - 72                       # junto do meio-fio de cima / de baixo
carro(210, FAIXA1, (238, 196, 30), 1, "taxi")
carro(590, FAIXA1, (232, 176, 40), 1, "esporte")            # carrão dourado na frente da CoinBaixa
carro(820, FAIXA1, (22, 22, 26), 1, "limusine", w=200)
carro(1320, FAIXA1, (40, 130, 230), 1, "esporte")           # azul da Mita
carro(1580, FAIXA1, (210, 212, 216), 1)
carro(2090, FAIXA1, (24, 26, 30), 1, "esporte")             # preto da NVidro
d.line((2100, FAIXA1 + 30, 2220, FAIXA1 + 30), fill=(118, 210, 30, 255), width=3)
carro(60, FAIXA2, (170, 40, 40), -1)
carro(960, FAIXA2, (60, 70, 80), -1)
carro(1430, FAIXA2, (238, 196, 30), -1, "taxi")
carro(1700, FAIXA2, (40, 110, 60), -1)
carro(2200, FAIXA2, (230, 230, 236), -1)

# semáforos nas três faixas de pedestre e bueiros
for cx in (440, 1200, 1960):
    semaforo(cx - 100, CAL1 + 64, "vermelho", lado=1)
    semaforo(cx + 100, CAL2 - 6, "verde", lado=-1)
for x in (300, 600, 1640, 2100):
    bueiro(x, (RUA0 + RUA1) // 2 + 30)

# calçada de cima: orelhões, hidrantes e lixeiras
orelhao(300, CAL1 + 60)
orelhao(1500, CAL1 + 60, (40, 120, 220))
hidrante(760, CAL1 + 62)
hidrante(1700, CAL1 + 62)
lixeira(1060, CAL1 + 62, (40, 140, 70))
lixeira(2280, CAL1 + 62, (230, 120, 30))

# calçada e gramado de baixo: ponto de ônibus, banca e bancos
ponto_de_onibus(640, CAL2 - 6)
banca(1520, CAL2 + 12)
banco_praca(1290, CAL2 + 18)
banco_praca(2000, CAL2 + 18)
lixeira(880, CAL2 - 4, (40, 140, 70))

# bordas do mapa
paredes +=[(0, 0, W, ROOF0 - 40), (0, 0, 8, H), (W - 8, 0, 8, H), (0, H - 30, W, 30)]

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
