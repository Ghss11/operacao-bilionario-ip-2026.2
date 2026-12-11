# ferramentas/preparar_telas.py
# Prepara as artes das telas com botões (tela inicial, pausa, fase concluída, derrota, missão concluída).
# Para cada tela:
#   - acha os botões (as molduras vermelhas) sozinho
#   - apaga as setinhas brancas desenhadas na arte (o jogo desenha as suas, animadas)
#   - recorta as letras de cada botão (brancas, fundo transparente)
#   - salva em assets/imagens/telas/:  <tela>.png, <tela>_<botao>.png e telas.json (posição dos botões)
#
# Rodar:  python ferramentas/preparar_telas.py  inicial=arte1.png  pausa=arte2.png  ...
# (só as telas passadas são refeitas; as outras continuam no telas.json)
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "imagens", "telas")
LARG, ALT = 1280, 720

# ids dos botões de cada tela, de cima para baixo
TELAS = {
    "inicial": ["jogar", "opcoes", "creditos", "sair"],
    "pausa": ["continuar", "opcoes", "menu", "sair"],
    "fase_concluida": ["proxima", "menu", "sair"],
    "derrota": ["tentar", "menu", "sair"],
    "missao_concluida": ["jogar_novamente", "menu", "sair"],
    "vitoria_esposa": ["jogar_novamente", "menu", "sair"],     # fase 3B: vitória (botões verdes)
    "derrota_esposa": ["tentar", "menu", "sair"],              # fase 3B: autodestruição
}

# Telas cujos botões não têm moldura vermelha: as caixas vão escritas à mão (x0, y0, x1, y1 na arte original)
CAIXAS_FIXAS = {
    "vitoria_esposa": [(1144, 631, 1579, 711), (1144, 722, 1579, 801), (1144, 808, 1579, 887)],
}


def achar_botoes(a, n):
    """Molduras vermelhas grandes = botões. Devolve as n maiores, de cima para baixo."""
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    vermelho = (r > 170) & (g < 80) & (b < 80)
    lab, _ = ndimage.label(vermelho)
    caixas = []
    for sl in ndimage.find_objects(lab):
        w, h = sl[1].stop - sl[1].start, sl[0].stop - sl[0].start
        if 200 < w < 700 and 40 < h < 120 and 3.5 < w / h < 9 and sl[0].start > a.shape[0] * 0.45:
            parte = vermelho[sl]
            topo, base = parte[:6].any(axis=0).mean(), parte[-6:].any(axis=0).mean()
            if topo > 0.7 and base > 0.7:                  # moldura: borda de cima e de baixo inteiras
                caixas.append((sl[1].start, sl[0].start, sl[1].stop, sl[0].stop))
    caixas.sort(key=lambda c: (c[2] - c[0]) * (c[3] - c[1]), reverse=True)
    return sorted(caixas[:n], key=lambda c: c[1])


def mascara_setas(a, botoes):
    """As setinhas brancas que ficam do lado de fora do primeiro botão."""
    x0, y0, x1, y1 = botoes[0]
    branco = a.min(axis=2) > 205
    lab, _ = ndimage.label(branco)
    mascara = np.zeros(branco.shape, np.uint8)
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        bx0, by0, bx1, by1 = sl[1].start, sl[0].start, sl[1].stop, sl[0].stop
        w, h = bx1 - bx0, by1 - by0
        perto_x = (x0 - 90 < bx1 <= x0 + 4) or (x1 - 4 <= bx0 < x1 + 90)
        if perto_x and y0 - 10 < (by0 + by1) / 2 < y1 + 10 and 8 < w < 60 and 15 < h < 70:
            mascara[sl][lab[sl] == k] = 255
    return cv2.dilate(mascara, np.ones((9, 9), np.uint8))


def mascara_setas_inteira(a, botoes, margem=9):
    """Como mascara_setas, mas apaga o retângulo inteiro da seta (o branco + o contorno escuro),
    sem encostar na moldura do botão. Usada nas artes em que a seta tem contorno grosso."""
    fina = mascara_setas(a, botoes)
    mascara = np.zeros(fina.shape, np.uint8)
    ys, xs = np.nonzero(fina)
    if len(xs):
        x0 = botoes[0][0]
        mascara[max(0, ys.min() - margem):ys.max() + margem, max(0, xs.min() - margem):min(x0 - 1, xs.max() + margem)] = 255
    return mascara


def letras_do_botao(im, caixa, fator):
    x0, y0, x1, y1 = caixa
    corte = np.array(im.crop((x0 + 16, y0 + 12, x1 - 16, y1 - 12))).astype(int)
    claro = corte.min(axis=2)
    satur = corte.max(axis=2) - claro
    alfa = np.where((claro > 150) & (satur < 70), np.clip((claro - 150) * 2.6, 0, 255), 0).astype(np.uint8)
    rgba = np.dstack([np.full(alfa.shape, 255, np.uint8)] * 3 + [alfa])
    letras = Image.fromarray(rgba, "RGBA")
    ys, xs = np.nonzero(alfa)
    if len(xs):
        letras = letras.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    return letras.resize((max(1, round(letras.width * fator)), max(1, round(letras.height * fator))), Image.LANCZOS)


def preparar(nome, arquivo, dados):
    im = Image.open(arquivo).convert("RGB")
    a = np.array(im)
    ids = TELAS[nome]
    botoes = CAIXAS_FIXAS.get(nome) or achar_botoes(a, len(ids))
    if len(botoes) != len(ids):
        sys.exit(f"{nome}: achei {len(botoes)} botões, esperava {len(ids)}")
    mascara = mascara_setas_inteira(a, botoes) if nome.endswith("_esposa") else mascara_setas(a, botoes)
    limpa = cv2.inpaint(a, mascara, 6, cv2.INPAINT_TELEA)
    fator = LARG / im.width
    Image.fromarray(limpa).resize((LARG, ALT), Image.LANCZOS).save(os.path.join(SAIDA, f"{nome}.png"))
    dados[nome] = {}
    for bid, caixa in zip(ids, botoes):
        letras_do_botao(im, caixa, fator).save(os.path.join(SAIDA, f"{nome}_{bid}.png"))
        x0, y0, x1, y1 = caixa
        dados[nome][bid] = [round(x0 * fator), round(y0 * fator), round((x1 - x0) * fator), round((y1 - y0) * fator)]
    print(nome, dados[nome])


if __name__ == "__main__":
    os.makedirs(SAIDA, exist_ok=True)
    caminho_json = os.path.join(SAIDA, "telas.json")
    dados = json.load(open(caminho_json, encoding="utf-8")) if os.path.exists(caminho_json) else {}
    for arg in sys.argv[1:]:
        nome, arquivo = arg.split("=", 1)
        preparar(nome, arquivo, dados)
    with open(caminho_json, "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=1)
