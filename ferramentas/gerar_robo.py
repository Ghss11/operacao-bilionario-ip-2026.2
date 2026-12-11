# ferramentas/gerar_robo.py
# Desenha o robô aspirador (assets/imagens/sprites/robo.png) no formato da animação de andar do LPC:
# 4 linhas (cima, esquerda, baixo, direita) x 9 quadros de 64 x 64 px.
# Rodar:  python ferramentas/gerar_robo.py
import math
import os

from PIL import Image, ImageDraw

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "imagens", "sprites")
Q = 64
CONTORNO = (24, 24, 32, 255)
BRANCO = (236, 238, 244, 255)
CINZA = (176, 182, 196, 255)
ESCURO = (70, 74, 88, 255)
LARANJA = (255, 150, 30, 255)
LARANJA_ESC = (190, 96, 10, 255)
TELA = (20, 26, 36, 255)
OLHO = (90, 230, 255, 255)

# vetor "para onde o robô olha" em cada direção (x, y achatado pela perspectiva)
DIRECOES = {"cima": (0, -1), "esquerda": (-1, 0), "baixo": (0, 1), "direita": (1, 0)}


def escova(d, cx, cy, ang):
    """Escovinha lateral girando (3 cerdas)."""
    for k in range(3):
        a = ang + k * 2 * math.pi / 3
        d.line((cx, cy, cx + 5 * math.cos(a), cy + 2.5 * math.sin(a)), fill=(60, 60, 70, 255), width=1)
    d.point((cx, cy), fill=LARANJA)


def quadro(direcao, n):
    im = Image.new("RGBA", (Q, Q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    andando = n > 0
    pulo = (n % 2) if andando else 0               # sacolejo de 1 px andando
    cx, base = 32, 56 - pulo
    rx, ry = 19, 12                                 # disco visto de cima (achatado)
    dx, dy = DIRECOES[direcao]

    d.ellipse((cx - rx + 2, base - 4, cx + rx - 2, base + 4), fill=(0, 0, 0, 70))          # sombra
    if andando:                                                                            # poeirinha atrás
        for k in range(2):
            px, py = cx - dx * (rx + 4 + k * 4), base - 7 - dy * (ry + 2) + (k * 2 - 1) * (n % 3)
            r = 2 - k * 0.5 + (n % 2) * 0.5
            d.ellipse((px - r, py - r, px + r, py + r), fill=(210, 210, 200, 140 - 50 * k))

    topo = base - 9
    d.ellipse((cx - rx, topo - ry + 6, cx + rx, topo + ry + 6), fill=ESCURO, outline=CONTORNO)     # lateral
    d.ellipse((cx - rx, topo - ry + 4, cx + rx, topo + ry + 4), fill=LARANJA_ESC)                  # para-choque
    d.ellipse((cx - rx, topo - ry + 2, cx + rx, topo + ry + 2), fill=LARANJA, outline=CONTORNO)
    d.ellipse((cx - rx + 2, topo - ry, cx + rx - 2, topo + ry), fill=BRANCO, outline=CONTORNO)      # tampa
    d.arc((cx - rx + 5, topo - ry + 3, cx + rx - 5, topo + ry - 3), 200, 330, fill=CINZA)           # brilho/curva
    d.ellipse((cx - 3, topo - 2, cx + 3, topo + 2), fill=CINZA, outline=ESCURO)                     # botão do meio

    # telinha com olhos, virada para onde ele anda (de costas: só a ventilação)
    if direcao == "cima":
        for k in range(3):
            d.line((cx - 5, topo - 6 + k * 2, cx + 5, topo - 6 + k * 2), fill=CINZA)
    else:
        tx, ty = cx + dx * 7, topo + 4 + (2 if direcao == "baixo" else 0)
        larg = 14 if direcao == "baixo" else 9
        d.rounded_rectangle((tx - larg // 2, ty - 3, tx + larg // 2, ty + 3), radius=2, fill=TELA, outline=CONTORNO)
        piscando = andando and n == 5
        olhos = [(-3, 0), (3, 0)] if direcao == "baixo" else [(dx * 1, 0), (dx * -2.5, 0)]
        for ox, oy in olhos:
            if piscando:
                d.line((tx + ox - 1, ty, tx + ox + 1, ty), fill=OLHO)
            else:
                d.rectangle((tx + ox - 1, ty - 1, tx + ox, ty + 1), fill=OLHO)

    # escovinhas na frente (só aparecem as do lado de quem olha)
    ang = n * 0.9 if andando else 0.3
    frente = [(cx + dx * 12 - 9 * (dy != 0), topo + 9 + dy * 3), (cx + dx * 12 + 9 * (dy != 0), topo + 9 + dy * 3)]
    if direcao == "cima":
        frente = []                                  # escondidas atrás do robô
    elif dx:
        frente = [(cx + dx * 15, topo + 8)]
    for ex, ey in frente:
        escova(d, ex, ey, ang if ex >= cx else -ang)

    # antena com luz piscando
    luz = (255, 80, 80, 255) if (n // 2) % 2 == 0 or not andando else (120, 30, 30, 255)
    d.line((cx - dx * 8, topo - 6, cx - dx * 8, topo - 12 - pulo), fill=ESCURO)
    d.point((cx - dx * 8, topo - 13 - pulo), fill=luz)
    d.point((cx - dx * 8 + 1, topo - 13 - pulo), fill=luz)
    return im


def main():
    os.makedirs(PASTA, exist_ok=True)
    folha = Image.new("RGBA", (9 * Q, 4 * Q), (0, 0, 0, 0))
    for linha, direcao in enumerate(("cima", "esquerda", "baixo", "direita")):
        for n in range(9):
            folha.alpha_composite(quadro(direcao, n), (n * Q, linha * Q))
    folha.save(os.path.join(PASTA, "robo.png"))
    print("criado assets/imagens/sprites/robo.png")


if __name__ == "__main__":
    main()
