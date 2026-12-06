# ferramentas/preparar_tela_inicial.py
# Prepara a arte da tela inicial para o menu funcionar:
#   - assets/imagens/tela_inicial.png       fundo em 1280 x 720, sem as setinhas fixas do "Jogar"
#   - assets/imagens/menu_<botao>.png       as letras de cada botão (brancas, fundo transparente)
# Rodar:  python ferramentas/preparar_tela_inicial.py <arte_original.png>
import os
import sys

from PIL import Image

ORIGINAL = sys.argv[1]
SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "imagens")
LARG, ALT = 1280, 720

# posição dos botões na arte original (1671 x 941)
BOTOES = {"jogar": (120, 475, 412, 552), "opcoes": (120, 571, 412, 639),
          "creditos": (120, 661, 412, 730), "sair": (120, 752, 412, 820)}
SETAS = [(72, 490, 108, 538), (418, 490, 454, 538)]

im = Image.open(ORIGINAL).convert("RGB")
fator = LARG / im.width

# 1) apaga as setinhas fixas, copiando a folhagem logo abaixo delas
limpa = im.copy()
for (x0, y0, x1, y1) in SETAS:
    remendo = im.crop((x0, y0 + 300, x1, y1 + 300))
    limpa.paste(remendo, (x0, y0))
os.makedirs(SAIDA, exist_ok=True)
limpa.resize((LARG, ALT), Image.LANCZOS).save(os.path.join(SAIDA, "tela_inicial.png"))

# 2) recorta as letras de cada botão: pixels claros viram branco, o resto transparente
for nome, (x0, y0, x1, y1) in BOTOES.items():
    caixa = im.crop((x0 + 14, y0 + 12, x1 - 14, y1 - 12))
    letras = Image.new("RGBA", caixa.size, (0, 0, 0, 0))
    px, pl = caixa.load(), letras.load()
    for y in range(caixa.height):
        for x in range(caixa.width):
            r, g, b = px[x, y]
            claro = min(r, g, b)
            if claro > 150 and max(r, g, b) - claro < 70:          # branco/cinza claro = letra
                a = min(255, int((claro - 150) * 2.6))
                pl[x, y] = (255, 255, 255, a)
    w, h = letras.size
    letras.resize((round(w * fator), round(h * fator)), Image.LANCZOS).save(os.path.join(SAIDA, f"menu_{nome}.png"))

print("prontos: tela_inicial.png e menu_*.png em", os.path.normpath(SAIDA))
for nome, (x0, y0, x1, y1) in BOTOES.items():
    print(f'    "{nome}": ({round(x0 * fator)}, {round(y0 * fator)}, {round((x1 - x0) * fator)}, {round((y1 - y0) * fator)}),')
