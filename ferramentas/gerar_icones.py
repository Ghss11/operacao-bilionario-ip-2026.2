# ferramentas/gerar_icones.py
# Desenha os ícones dos coletáveis em pixel art (24x24) e salva em assets/imagens/itens/.
# Rodar uma vez:  python ferramentas/gerar_icones.py
# Para trocar um ícone por outra imagem, é só pôr um PNG com o mesmo nome na pasta.
import os

from PIL import Image, ImageDraw

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "imagens", "itens")
T = 24
CONTORNO = (20, 20, 28, 255)


def novo():
    im = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def c(rgb, a=255):
    return tuple(rgb) + (a,)


def ret(d, x0, y0, x1, y1, cor, borda=CONTORNO):
    d.rectangle((x0, y0, x1, y1), fill=c(cor) if len(cor) == 3 else cor, outline=borda)


def px(d, pontos, cor):
    for p in pontos:
        d.point(p, fill=c(cor))


def salvar(nome, im):
    os.makedirs(PASTA, exist_ok=True)
    im.save(os.path.join(PASTA, nome + ".png"))
    print("criado", nome + ".png")


# ------------------------------------------------------------------ desenhos
def gpu(dourada=False):
    im, d = novo()
    corpo = (232, 186, 60) if dourada else (44, 48, 56)
    claro = (255, 226, 120) if dourada else (78, 84, 96)
    escuro = (160, 118, 30) if dourada else (26, 28, 34)
    faixa = (255, 250, 210) if dourada else (130, 230, 40)
    ret(d, 1, 6, 22, 17, corpo)
    d.line((2, 7, 21, 7), fill=c(claro))
    d.line((2, 16, 21, 16), fill=c(escuro))
    for cx in (7, 16):                                      # duas ventoinhas
        d.ellipse((cx - 4, 8, cx + 4, 16), fill=c(escuro), outline=CONTORNO)
        d.ellipse((cx - 3, 9, cx + 3, 15), fill=c((110, 116, 128) if not dourada else (200, 150, 40)))
        d.line((cx - 2, 12, cx + 2, 12), fill=c(escuro))
        d.line((cx, 10, cx, 14), fill=c(escuro))
        d.point((cx, 12), fill=c(faixa))
    d.line((3, 6, 20, 6), fill=c(faixa))                   # faixa de LED no topo
    ret(d, 4, 18, 19, 20, (220, 170, 40), CONTORNO)        # contatos dourados
    for x in range(5, 19, 2):
        d.point((x, 19), fill=c((255, 230, 120)))
    ret(d, 0, 9, 1, 15, (150, 156, 166), CONTORNO)         # chapinha da traseira
    if dourada:                                            # brilhos
        px(d, [(20, 3), (21, 2), (19, 2), (20, 1), (2, 3), (3, 2)], (255, 255, 230))
    return im


def documento():
    im, d = novo()
    d.polygon([(5, 2), (15, 2), (19, 6), (19, 21), (5, 21)], fill=c((242, 240, 228)), outline=CONTORNO)
    d.polygon([(15, 2), (15, 6), (19, 6)], fill=c((200, 196, 180)), outline=CONTORNO)
    for y in (8, 10, 12, 14):
        d.line((7, y, 16, y), fill=c((150, 150, 160)))
    d.rectangle((6, 4, 13, 6), fill=c((200, 40, 40)))      # carimbo SECRETO
    d.ellipse((12, 15, 18, 21), fill=c((200, 40, 40)), outline=CONTORNO)
    d.point((15, 18), fill=c((255, 200, 200)))
    return im


def macaco_triste():
    im, d = novo()
    ret(d, 1, 1, 22, 22, (200, 160, 60))                    # moldura de quadro
    ret(d, 3, 3, 20, 20, (110, 190, 220), (90, 60, 20))
    d.ellipse((5, 6, 9, 10), fill=c((140, 90, 50)), outline=CONTORNO)    # orelhas
    d.ellipse((14, 6, 18, 10), fill=c((140, 90, 50)), outline=CONTORNO)
    d.ellipse((7, 5, 16, 15), fill=c((140, 90, 50)), outline=CONTORNO)    # cabeça
    d.ellipse((8, 9, 15, 17), fill=c((230, 196, 150)), outline=CONTORNO)  # rosto
    px(d, [(10, 11), (13, 11)], (20, 20, 28))
    px(d, [(10, 12)], (90, 160, 255))                                     # lágrima
    d.line((10, 15, 13, 15), fill=CONTORNO)
    px(d, [(9, 16), (14, 16)], (20, 20, 28))                              # boca triste
    return im


def pendrive():
    im, d = novo()
    ret(d, 4, 7, 17, 16, (40, 110, 190))
    d.line((5, 8, 16, 8), fill=c((90, 160, 230)))
    ret(d, 17, 9, 21, 14, (190, 194, 200))
    px(d, [(19, 10), (19, 13)], (60, 60, 70))
    d.line((8, 10, 8, 14), fill=c((255, 255, 255)))          # âncora do iate
    d.line((7, 11, 9, 11), fill=c((255, 255, 255)))
    px(d, [(7, 14), (9, 14), (6, 13), (10, 13)], (255, 255, 255))
    px(d, [(12, 10), (13, 10), (14, 11), (13, 12), (14, 13), (12, 14), (13, 14)], (255, 230, 120))   # "3"
    return im


def moeda():
    im, d = novo()
    d.ellipse((2, 2, 21, 21), fill=c((200, 130, 20)), outline=CONTORNO)
    d.ellipse((4, 4, 19, 19), fill=c((247, 170, 40)), outline=c((200, 120, 20)))
    # letra B desenhada à mão
    d.line((9, 7, 9, 16), fill=c((255, 255, 255)), width=2)
    d.line((10, 7, 13, 7), fill=c((255, 255, 255)), width=1)
    d.line((10, 11, 14, 11), fill=c((255, 255, 255)), width=1)
    d.line((10, 16, 14, 16), fill=c((255, 255, 255)), width=1)
    px(d, [(14, 8), (14, 9), (14, 10), (15, 12), (15, 13), (15, 14), (15, 15), (10, 6), (12, 6), (10, 17), (12, 17)],
       (255, 255, 255))
    px(d, [(6, 5), (5, 6), (5, 7)], (255, 230, 150))
    return im


def celular_senha():
    im, d = novo()
    ret(d, 6, 1, 17, 22, (30, 30, 36))
    ret(d, 7, 3, 16, 18, (230, 70, 160), None)
    d.ellipse((9, 5, 14, 10), outline=c((255, 255, 255)))    # cadeado
    ret(d, 8, 9, 15, 14, (255, 220, 90))
    px(d, [(11, 11), (12, 11), (11, 12), (12, 12)], (30, 30, 36))
    for x in (8, 10, 12, 14):
        d.point((x, 16), fill=c((255, 255, 255)))
    d.point((11, 20), fill=c((120, 120, 130)))
    return im


def relatorio_directs():
    im, d = novo()
    d.polygon([(2, 6), (9, 6), (11, 8), (21, 8), (21, 21), (2, 21)], fill=c((220, 170, 60)), outline=CONTORNO)
    d.rectangle((3, 10, 20, 20), fill=c((245, 200, 90)))
    d.rounded_rectangle((5, 2, 15, 9), radius=2, fill=c((255, 255, 255)), outline=CONTORNO)   # balões de conversa
    d.polygon([(7, 9), (9, 9), (7, 11)], fill=c((255, 255, 255)))
    d.rounded_rectangle((11, 11, 20, 17), radius=2, fill=c((200, 60, 60)), outline=CONTORNO)
    px(d, [(7, 5), (9, 5), (11, 5), (13, 5)], (60, 60, 70))
    px(d, [(13, 14), (15, 14), (17, 14)], (255, 255, 255))
    return im


def oculos_vr():
    im, d = novo()
    d.rounded_rectangle((1, 7, 22, 17), radius=4, fill=c((240, 242, 248)), outline=CONTORNO)
    d.rounded_rectangle((3, 9, 10, 15), radius=2, fill=c((63, 210, 255)), outline=CONTORNO)
    d.rounded_rectangle((13, 9, 20, 15), radius=2, fill=c((63, 210, 255)), outline=CONTORNO)
    px(d, [(4, 10), (5, 10), (14, 10), (15, 10)], (220, 250, 255))
    d.line((0, 11, 0, 13), fill=CONTORNO)
    d.line((23, 11, 23, 13), fill=CONTORNO)
    d.rectangle((10, 15, 13, 17), fill=c((240, 242, 248)), outline=CONTORNO)
    return im


def jaqueta(pequena=False):
    im, d = novo()
    e = 2 if pequena else 0
    corpo = [(6 + e, 4 + e), (10, 2 + e), (13, 2 + e), (17 - e, 4 + e), (20 - e, 20), (3 + e, 20)]
    d.polygon(corpo, fill=c((34, 34, 38)), outline=CONTORNO)
    d.polygon([(10, 2 + e), (11, 7 + e), (12, 7 + e), (13, 2 + e)], fill=c((210, 210, 215)))   # camiseta
    d.polygon([(6 + e, 4 + e), (9, 3 + e), (11, 9 + e), (8, 10 + e)], fill=c((52, 52, 58)), outline=CONTORNO)   # gola
    d.polygon([(17 - e, 4 + e), (14, 3 + e), (12, 9 + e), (15, 10 + e)], fill=c((52, 52, 58)), outline=CONTORNO)
    d.line((11, 9 + e, 11, 19), fill=c((150, 150, 160)))                                       # zíper
    px(d, [(7 + e, 8 + e), (7 + e, 12), (6 + e, 15)], (90, 90, 100))                         # brilho do couro
    if pequena:                                                                                 # etiqueta P
        ret(d, 15, 13, 22, 21, (255, 255, 255))
        d.line((17, 15, 17, 19), fill=CONTORNO)
        d.line((18, 15, 19, 15), fill=CONTORNO)
        d.line((18, 17, 19, 17), fill=CONTORNO)
        d.point((20, 16), fill=CONTORNO)
    else:                                                                                       # etiqueta 147
        ret(d, 14, 14, 22, 19, (230, 190, 60))
        px(d, [(15, 15), (15, 16), (15, 17), (15, 18), (17, 15), (17, 16), (18, 16), (19, 15), (19, 16), (19, 17), (19, 18),
               (21, 15), (21, 16), (21, 17), (21, 18), (20, 15)], (20, 20, 28))                  # "147" miudinho
    return im


def bilhete():
    im, d = novo()
    d.polygon([(2, 5), (20, 3), (22, 19), (4, 21)], fill=c((255, 236, 240)), outline=CONTORNO)
    for y in (12, 15):
        d.line((6, y, 18, y - 1), fill=c((220, 140, 160)))
    # coração em forma de chip
    d.rectangle((8, 5, 14, 10), fill=c((118, 210, 30)), outline=CONTORNO)
    px(d, [(9, 4), (11, 4), (13, 4), (9, 11), (11, 11), (13, 11), (7, 7), (15, 7)], (118, 210, 30))
    d.rectangle((10, 7, 12, 8), fill=c((200, 30, 60)))
    px(d, [(16, 15), (17, 15), (18, 15), (17, 16), (17, 17), (17, 18), (16, 19), (15, 18), (19, 19)], (200, 30, 60))   # "J."
    return im


def recibo():
    im, d = novo()
    pontos = [(5, 1), (18, 1), (18, 20)]
    for x in range(18, 4, -2):
        pontos.append((x - 1, 22 if (x // 2) % 2 else 20))
    pontos += [(5, 20)]
    d.polygon(pontos, fill=c((250, 248, 236)), outline=CONTORNO)
    for y in (4, 7, 10):
        d.line((7, y, 16, y), fill=c((140, 140, 150)))
    d.line((7, 13, 11, 13), fill=c((140, 140, 150)))
    px(d, [(13, 12), (14, 12), (15, 12), (13, 14), (15, 14)], (200, 60, 60))
    d.ellipse((12, 15, 17, 19), fill=c((255, 255, 255)), outline=c((200, 60, 60)))   # 2 sobremesas: 2 bolinhas
    d.ellipse((7, 15, 11, 19), fill=c((255, 255, 255)), outline=c((200, 60, 60)))
    return im


def gaveta_vazia():
    im, d = novo()
    ret(d, 2, 4, 21, 12, (120, 84, 50))                  # móvel
    d.line((3, 5, 20, 5), fill=c((150, 110, 70)))
    d.polygon([(1, 12), (22, 12), (23, 21), (0, 21)], fill=c((150, 108, 66)), outline=CONTORNO)   # gaveta aberta
    d.rectangle((3, 14, 20, 19), fill=c((70, 48, 30)))                                            # fundo vazio
    d.rectangle((9, 9, 14, 10), fill=c((210, 190, 120)))                                          # puxador
    px(d, [(5, 16), (6, 17), (17, 15)], (110, 80, 50))                                            # poeira
    d.line((14, 15, 16, 17), fill=c((180, 180, 190)))                                             # teia de aranha
    d.line((16, 15, 14, 17), fill=c((180, 180, 190)))
    return im


ICONES = {
    "documento": documento(), "gpu": gpu(), "gpu_dourada": gpu(True), "macaco_triste": macaco_triste(),
    "pendrive_iate": pendrive(), "bitcoin": moeda(), "senha_cr8": celular_senha(),
    "relatorio_directs": relatorio_directs(), "mita_glasses": oculos_vr(), "jaqueta_147": jaqueta(),
    "jaqueta_p": jaqueta(True), "bilhete_j": bilhete(), "recibo_taipei": recibo(),
    "gaveta_vazia": gaveta_vazia(),
}

if __name__ == "__main__":
    for nome, im in ICONES.items():
        salvar(nome, im)
    # folha de prévia, ampliada 4x

    folha = Image.new("RGBA", (len(ICONES) * 104, 104), (30, 32, 40, 255))
    for k, im in enumerate(ICONES.values()):
        folha.alpha_composite(im.resize((96, 96), Image.NEAREST), (k * 104 + 4, 4))
    folha.save(os.path.join(PASTA, "previa_icones.png.tmp"))  # prévia (pode apagar)
