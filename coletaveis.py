# coletaveis.py
# Os ITENS COLETÁVEIS da Operação Bilionário (parte do Gabriel).
#
# HERANÇA: Coletavel é a classe mãe; Documento, ItemExclusivo e ItemRaro são as filhas.
#   Todas guardam as mesmas informações (nome, tipo, pontos, cor e uma piada sorteada),
#   que vêm de um dicionário da lista "itens" de cada fase (dados/dados_fases.py).
#
# POLIMORFISMO: o jogo chama item.ao_coletar(jogo) sem saber de que classe o item é.
#   - Documento e ItemExclusivo usam o ao_coletar da mãe (só o som de coleta)
#   - ItemRaro SOBRESCREVE ao_coletar: toca o som especial e faz a desconfiança subir
#     (pegar o item mais valioso da mansão chama atenção)
#
# Para criar um item a partir dos dados:  criar_coletavel(dicionario)
# (o "tipo" do dicionário escolhe a classe: "comum", "exclusivo" ou "raro")

import random

from dados.dados_fases import DESCONFIANCA_ITEM_RARO


class Coletavel:
    """Classe mãe: tudo o que todo item da mansão tem."""

    def __init__(self, dados):
        self.dados = dados                              # o dicionário do item (ícone, quantidade...)
        self.nome = dados["nome"]
        self.tipo = dados["tipo"]
        self.pontos = dados["pontos"]
        self.cor = dados["cor"]
        self.mensagem = random.choice(dados["mensagens"])  # a piada que aparece quando ela pega

    def ao_coletar(self, jogo):
        """O que acontece quando ela pega o item (a bolsa e a mensagem o jogo já cuida)."""
        jogo.sons.tocar("coletar")

    def __repr__(self):
        return f"{type(self).__name__}({self.nome!r}, {self.pontos} pts)"


class Documento(Coletavel):
    """Item COMUM (1 ponto): aparece nas três mansões."""


class ItemExclusivo(Coletavel):
    """Item EXCLUSIVO (2 ou 3 pontos): só existe naquela mansão."""


class ItemRaro(Coletavel):
    """Item RARO (10 pontos): fica no cofre. Vale muito, mas faz a desconfiança subir."""

    def ao_coletar(self, jogo):                         # sobrescreve o método da mãe
        jogo.sons.tocar("raro")
        if not jogo.imortal and not jogo.modo_flagras:  # (na fase 3B não tem barra, tem os flagras)
            jogo.desconfianca += DESCONFIANCA_ITEM_RARO
            jogo.sons.tocar("flagrado")


# Dicionário que liga o "tipo" escrito nos dados à CLASSE certa
CLASSES = {"comum": Documento, "exclusivo": ItemExclusivo, "raro": ItemRaro}


def criar_coletavel(dados):
    """Cria o objeto da classe certa para o dicionário do item."""
    return CLASSES[dados["tipo"]](dados)
