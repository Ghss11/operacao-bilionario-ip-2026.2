# recordes.py
# Guarda o MELHOR número de estrelas de cada fase em um arquivo (recordes.json, na pasta do jogo),
# para o recorde continuar existindo depois de fechar e abrir o jogo.
#
# As fases são numeradas pelo índice de FASES (dados/dados_fases.py): 0 = Braian, 1 = Marcos,
# 2 = Jesen com a infiltrada (3A) e 3 = Jesen com a esposa (3B).
#
# Uso na cena da fase, quando ela termina:
#
#   from recordes import calcular_estrelas, registrar
#
#   ganhas = calcular_estrelas(coletados, total_itens, foi_pega)   # 0, 1, 2 ou 3
#   registrar(indice_fase, ganhas)                                 # guarda se for o melhor resultado
#
# A tela de escolha de fase lê o arquivo sozinha, não precisa passar nada para ela.
#
# Se o arquivo não existir ou estiver quebrado, o jogo NÃO trava: começa sem recordes.

import json
import os

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recordes.json")
MAX_ESTRELAS = 3


def calcular_estrelas(coletados, total_itens, foi_pega=False):
    """1/3 dos itens = 1 estrela, 2/3 = 2, todos = 3. Se foi pega, 0 estrelas."""
    if foi_pega or total_itens <= 0:
        return 0
    return sum(1 for k in (1, 2, 3) if coletados * 3 >= k * total_itens)


def carregar():
    """Devolve um dicionário {índice da fase: estrelas}. Fases nunca jogadas não aparecem."""
    try:
        with open(ARQUIVO, "r", encoding="utf-8") as arq:
            bruto = json.load(arq)
        recordes = {}
        for chave, valor in bruto.items():
            recordes[int(chave)] = max(0, min(int(valor), MAX_ESTRELAS))
        return recordes
    except (OSError, ValueError, TypeError, AttributeError):
        return {}          # sem arquivo, arquivo quebrado ou formato estranho: começa do zero


def salvar(recordes):
    """Grava o dicionário no arquivo. Se não conseguir gravar, só ignora (o jogo continua)."""
    try:
        with open(ARQUIVO, "w", encoding="utf-8") as arq:
            json.dump({str(k): v for k, v in recordes.items()}, arq, indent=2)
    except OSError:
        pass


def registrar(indice_fase, estrelas_ganhas):
    """Guarda as estrelas da fase se forem o MELHOR resultado até agora. Devolve todos os recordes."""
    recordes = carregar()
    estrelas_ganhas = max(0, min(int(estrelas_ganhas), MAX_ESTRELAS))
    recordes[indice_fase] = max(recordes.get(indice_fase, 0), estrelas_ganhas)
    salvar(recordes)
    return recordes
