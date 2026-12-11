# teste.py
# OPERAÇÃO BILIONÁRIO: o jogo completo (também roda com:  python main.py)
#   Do Miguel:  personagens.py (FolhaSprites, Jogadora), mapas e sprites.
#   Da Madi:    mapa.py (Andar, passagens), camera.py (CameraSala: enquadra a sala no formato
#               da tela, escurece as salas vizinhas e segue a jogadora nos corredores),
#               transiçao.py (porta do elevador / escurecer na escada) e depuraçao.py (F1).
#   Do Tiago:   entidades/ (NPCs com visão de 180°, robô com 360°, câmeras que ligam e desligam
#               e o gerenciador da desconfiança: a barra só sobe se ela for flagrada vasculhando).
#   Do Josiel:  hud.py, sons.py, tela_inicial.py (menus com a arte do grupo), dados/dados_fases.py,
#               a Rua dos Bilionários, as estrelas e as mansões trancadas.
#   Do Gabriel: coletaveis.py (Coletavel -> Documento, ItemExclusivo, ItemRaro) e a coleta (itens
#               sorteados nos esconderijos e no chão), senhas.py (cofres com
#               senha, leitor facial da sala secreta, autodestruição e pistas) e entregas.py
#               (bolsa + caixa de correio, relógio que tira estrelas e os flagras da fase 3B).
#   Do Felipe:  cenas/tela_escolha_fase.py (escolha de mansão com estrelas) e recordes.py
#               (as estrelas ficam salvas em recordes.json, mesmo fechando o jogo).
#
# Rodar (na pasta do projeto):  python main.py   (ou  python teste.py)
#
# Tela inicial:  ↑ ↓ / mouse escolher · ENTER confirmar
# Na rua:        WASD/setas andar · E entrar na mansão · TAB escolher mansão · ESC/P pausa
#                no meio da missão: F na caixa de correio da frente da mansão entrega a bolsa e ela pode
#                voltar pela porta (E); de bolsa vazia, F (duas vezes) encerra a mansão
# Na mansão:     WASD/setas · ESPAÇO (segurar) revistar · E/Q elevador ou escada
#                ESPAÇO no cofre: digitar a senha DAQUELE cofre · E no quadro da cozinha do Jesen: leitor facial
#                E na porta de saída do térreo: sair para a rua · ESC/P pausa · I tarefas · M som
# Apresentação:  F1 depurar · F2 próxima mansão (passa as trancadas) · F3 reinicia · F4 imortal · F11 tela cheia
#
# ESTRELAS: entregou 1/3 dos itens = 1 estrela, 2/3 = 2, todos = 3. O relógio tira 1 estrela aos 6 min,
#           outra aos 8 e outra aos 10 (dados/dados_fases.py, LIMITES_TEMPO).
# A Mansão do Marcos abre com 1 estrela no Braian, e a do Jesen com 1 no Marcos.

import json
import math
import os
import random

import pygame

pygame.init()
LARGURA, ALTURA = 1280, 720
tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("Operação Bilionário")

from mapa import Andar
from camera import CameraSala
from transiçao import Transicao
from depuraçao import desenhar_colisores
from personagens import FolhaSprites, Jogadora, Direcao
from entidades import CameraSeguranca, GerenciadorDesconfianca, criar_npc
from dados.dados_fases import (FASES, MANSOES, RUA, VAZIO, FALAS, CREDITOS, CREDITOS_EXTRAS,
                               ESTRELAS_PARA_LIBERAR, DESCONFIANCA_SENHA_ERRADA, ACESSO_SALA_SECRETA,
                               FALA_FACIAL_OK, FALA_FACIAL_NEGADA, ITENS_SALA_SECRETA, FRASE_PEGA,
                               FASES_COM_FLAGRAS, FLAGRAS_MAXIMO, ESPERA_ENTRE_FLAGRAS, FALAS_FLAGRA, TECLA_ENTREGA,
                               COFRE_DO_RARO)
from entregas import (Bolsa, Cronometro, destacar_caixa_rua, desenhar_porta_saida, painel_bolsa, painel_entregues, painel_tempo, painel_flagras,
                      formatar_tempo)
from senhas import (Fechadura, TecladoSenha, ScannerFacial, desenhar_caderninho, desenhar_alarme_autodestruicao,
                    desenhar_faixa_autodestruicao, DURACAO_AUTODESTRUICAO)
import recordes
from coletaveis import criar_coletavel
from cenas.tela_escolha_fase import TelaEscolhaFase
import hud as H
from hud import HUD
from sons import Sons
from tela_inicial import TelaArte, TelaOpcoes, TelaCreditos

PASTA = os.path.dirname(os.path.abspath(__file__))
FPS = 60
MENUS = ("titulo", "opcoes", "creditos", "pausa", "fase_concluida", "derrota", "missao_concluida",
         "vitoria_esposa", "derrota_esposa")
TEMPO_MOSTRANDO_ENTREGA = 1.4                            # na rua: o tempo de ver a entrega antes do placar
ESCADAS_ENTRE = [{"jesen_subsolo", "jesen_terreo"}]      # entre esses andares é escada (fade preto)


def texto_estrelas(n):
    """1 -> "1 estrela", 2 -> "2 estrelas"."""
    return f"{n} {'estrela' if n == 1 else 'estrelas'}"


def caminho(*partes):
    return os.path.join(PASTA, *partes)


# ============================================================================ funções do teste do Miguel
def tipo_transicao(fase, nome_origem, nome_destino, andar_origem):
    """Escada (fade), porta de elevador ou o visual que o mapa pedir."""
    if {nome_origem, nome_destino} in ESCADAS_ENTRE:
        return "escada"
    if fase.get("fase_jesen"):
        return "porta"
    return andar_origem.visual_elevador


def ponto_de_entrada(andar):
    if andar.inicio:
        return andar.inicio
    if andar.elevador:
        return andar.elevador.center
    return (andar.imagem.get_width() // 2, andar.imagem.get_height() // 2)


PROPORCAO_CORREDOR = 6.0     # sala deitada 6x mais larga que alta = corredor (ex.: Ala residencial)


def ativar_andar(andar):
    """Câmera da Madi. Nos corredores compridos ela segue a jogadora em vez de mostrar tudo
    (a Madi fez isso para o corredor do Jesen; aqui vale para todo corredor desse formato)."""
    limites = {}
    for nome, rect in andar.salas:
        if rect.w / rect.h > PROPORCAO_CORREDOR:
            limites[nome] = rect.copy()
    return CameraSala(LARGURA, ALTURA, *andar.imagem.get_size(), andar.salas, limites=limites)


class AnimacaoFolha:
    """Adaptador: os NPCs do Tiago pedem a imagem com a direção em texto ("baixo"),
    e a FolhaSprites do Miguel usa o Enum Direcao. Esta classe traduz um para o outro."""

    def __init__(self, folha_sprites):
        self.folha = folha_sprites

    def imagem(self, direcao, quadro):
        return self.folha.imagem(Direcao[direcao.upper()], quadro)


class CameraRua:
    """Câmera simples para a rua: segue a jogadora sem zoom (mesmos métodos da CameraSala)."""
    escala = 1.0

    def __init__(self, largura_mapa, altura_mapa):
        self.mapa = pygame.Rect(0, 0, largura_mapa, altura_mapa)
        self.x = self.y = 0
        self.visao_total = False

    def seguir(self, alvo, dt=1 / 60):
        self.x = min(max(alvo.centerx - LARGURA // 2, 0), max(self.mapa.w - LARGURA, 0))
        self.y = min(max(alvo.centery - ALTURA // 2, 0), max(self.mapa.h - ALTURA, 0))

    def aplicar(self, rect):
        return pygame.Rect(rect).move(-self.x, -self.y)

    def desenhar(self, tela, imagem):
        tela.blit(imagem, (-self.x, -self.y))
        return None


# ============================================================================ itens
_cache_chao = {}


def icone_no_chao(dados, tamanho):
    """Item caído no chão: brilho na cor do item + o ícone em pixel art."""
    chave = (dados["nome"], tamanho)
    if chave not in _cache_chao:
        s = pygame.Surface((30, 30), pygame.SRCALPHA)
        brilho = H.cor_visivel(dados["cor"], (240, 190, 50))
        pygame.draw.ellipse(s, (0, 0, 0, 110), (4, 22, 22, 7))
        pygame.draw.circle(s, brilho + (70,), (15, 14), 14)
        pygame.draw.circle(s, brilho + (140,), (15, 14), 10)
        pygame.draw.circle(s, (255, 255, 255, 200), (15, 14), 14, 1)
        icone = H.icone(dados, 24)
        s.blit(icone, icone.get_rect(center=(15, 14)))
        _cache_chao[chave] = pygame.transform.smoothscale(s, (tamanho, tamanho))
    return _cache_chao[chave]


def cadeado(tela, cx, cy, t=1.0):
    """Cadeado dourado (mansão trancada)."""
    corpo = pygame.Rect(0, 0, int(16 * t), int(13 * t))
    corpo.midtop = (cx, cy - int(2 * t))
    alca = pygame.Rect(0, 0, int(11 * t), int(14 * t))
    alca.midbottom = (cx, corpo.y + int(5 * t))
    pygame.draw.ellipse(tela, (30, 30, 34), alca.inflate(4, 4), max(2, int(4 * t)))
    pygame.draw.ellipse(tela, (200, 200, 210), alca, max(2, int(3 * t)))
    pygame.draw.rect(tela, (30, 30, 34), corpo.inflate(4, 4), border_radius=int(3 * t))
    pygame.draw.rect(tela, (240, 190, 50), corpo, border_radius=int(3 * t))
    pygame.draw.circle(tela, (60, 40, 10), (cx, corpo.centery - 1), max(2, int(2 * t)))
    pygame.draw.line(tela, (60, 40, 10), (cx, corpo.centery), (cx, corpo.centery + int(4 * t)), max(1, int(2 * t)))


def folha(nome):
    """Sprite de um personagem: procura em sprites/ e, se não tiver, em assets/imagens/sprites/."""
    if nome and not os.path.exists(caminho("sprites", nome + ".png")) and \
            os.path.exists(caminho("assets", "imagens", "sprites", nome + ".png")):
        nome = os.path.join("..", "assets", "imagens", "sprites", nome)
    return FolhaSprites(nome)


# ============================================================================ o jogo
class Jogo:
    def __init__(self):
        self.tela = tela
        self.relogio = pygame.time.Clock()
        self.fonte = pygame.font.Font(None, 24)
        self.fonte_peq = pygame.font.Font(None, 20)
        self.fonte_peq_negrito = pygame.font.Font(None, 22)
        self.fonte_peq_negrito.set_bold(True)
        self.fonte_grande = pygame.font.Font(None, 44)
        self.fonte_depurar = pygame.font.Font(None, 18)
        arq = caminho("sprites", "revistado.png")
        self.revistado = pygame.image.load(arq).convert_alpha() if os.path.exists(arq) else None
        self.hud = HUD()
        self.sons = Sons()
        self.transicao = Transicao(LARGURA, ALTURA)
        self.pendente = None
        self.rodando = True
        self.depurar = False
        self.imortal = False
        self.tela_cheia = False
        self.melhores = recordes.carregar()   # índice da fase -> melhor nº de estrelas (salvo no arquivo)
        self.concluidas = {porta for porta, m in MANSOES.items() if any(f in self.melhores for f in m["fases"])}
        self.missao_mostrada = len(self.concluidas) == len(MANSOES)   # (mansões de onde ela já saiu)
        self.motivo_derrota = "pega"
        self.tempo_menus = 0.0
        self.selecao = None
        self.fonte_titulo_derrota = pygame.font.Font(None, 104)
        self.resultado = None
        self.indice_fase = 0
        self.porta_atual = "braian"
        self.estado = "jogando"
        self.telas = {"titulo": TelaArte("inicial", esc="sair"), "pausa": TelaArte("pausa", esc="continuar"),
                      "fase_concluida": TelaArte("fase_concluida"), "derrota": TelaArte("derrota"),
                      "missao_concluida": TelaArte("missao_concluida"),
                      # fase 3B (esposa do Jesen): vitória e autodestruição com a arte própria
                      "vitoria_esposa": TelaArte("vitoria_esposa", tema="verde"),
                      "derrota_esposa": TelaArte("derrota_esposa")}
        self.opcoes = TelaOpcoes(self.telas["titulo"])
        self.creditos = TelaCreditos(self.telas["titulo"], CREDITOS, CREDITOS_EXTRAS)
        self.telas["opcoes"], self.telas["creditos"] = self.opcoes, self.creditos
        self.entrega_pendente = False      # na rua NO MEIO da missão (saiu pela porta; pode entregar e voltar)
        self.tempo_entregando = 0.0        # > 0: encerrou a mansão no correio (mostra e depois o placar)
        self.confirmar_fim = 0.0           # F no correio de bolsa vazia: precisa apertar de novo para encerrar
        self.carregar_rua()
        self.ir_para_titulo()

    # ================================================================== telas (menus)
    def ir_para_titulo(self):
        self.entrega_pendente = False                   # (largou a mansão pelo menu de pausa)
        self.tempo_entregando = 0.0
        self.abrir_tela("titulo")
        self.sons.iniciar_trilha()

    def abrir_tela(self, nome):
        self.modo = nome
        if isinstance(self.telas[nome], TelaArte):
            self.telas[nome].abrir()

    def pausar(self):
        self.modo_pausado = self.modo
        self.abrir_tela("pausa")

    def abrir_opcoes(self, de_onde):
        self.volta_opcoes = de_onde
        self.opcoes.menu = self.telas[de_onde]
        self.modo = "opcoes"

    def acao_menu(self, acao):
        if acao is None:
            return
        if acao == "mover":
            self.sons.tocar("clique")
            return
        self.sons.tocar("atalho")
        if acao == "sair" and self.modo != "opcoes":
            self.rodando = False
        elif acao == "menu":
            self.ir_para_titulo()
        elif self.modo == "titulo":
            if acao == "jogar":                         # JOGAR abre a escolha de mansão (Felipe)
                self.abrir_selecao("Escolha a mansão", "Qual bilionário vai ser investigado hoje?",
                                   de_onde="titulo")
            elif acao == "opcoes":
                self.abrir_opcoes("titulo")
            elif acao == "creditos":
                self.modo = "creditos"
        elif self.modo == "pausa":
            if acao == "continuar":
                self.modo = self.modo_pausado
            elif acao == "opcoes":
                self.abrir_opcoes("pausa")
        elif self.modo == "opcoes":
            if acao == "som":
                self.sons.alternar_mudo()
            elif acao == "tela_cheia":
                self.alternar_tela_cheia()
            elif acao == "voltar":
                self.modo = self.volta_opcoes
        elif self.modo == "creditos":
            self.modo = "titulo"
        elif self.modo == "fase_concluida" and acao == "proxima":
            self.abrir_selecao()
        elif self.modo in ("derrota", "derrota_esposa") and acao == "tentar":
            self.comecar_fase(self.indice_fase, self.porta_atual)
        elif self.modo in ("missao_concluida", "vitoria_esposa") and acao == "jogar_novamente":
            # NÃO zera nada: as mansões continuam abertas e as estrelas continuam salvas
            self.abrir_selecao("Escolha a mansão", "Todas as mansões estão abertas: jogue qualquer uma de novo",
                               de_onde="fase")

    def alternar_tela_cheia(self):
        self.tela_cheia = not self.tela_cheia
        modo = (pygame.FULLSCREEN | pygame.SCALED) if self.tela_cheia else 0
        try:
            self.tela = pygame.display.set_mode((LARGURA, ALTURA), modo)
        except pygame.error:                            # (o computador não aceitou: continua em janela)
            self.tela_cheia = False
            self.tela = pygame.display.set_mode((LARGURA, ALTURA))
            self.hud.avisar("Este computador não deixou abrir em tela cheia.", 3.0)

    # ================================================================== RUA
    def carregar_rua(self):
        arquivo = caminho("assets", "mapas", RUA["mapa"])
        self.rua = Andar(arquivo)
        with open(arquivo + ".tmj", encoding="utf-8") as f:
            dados = json.load(f)
        self.portas = []
        for camada in dados["layers"]:
            for o in camada.get("objects", []):
                if (o.get("type") or o.get("class")) == "porta":
                    props = {p["name"]: p["value"] for p in o.get("properties", [])}
                    self.portas.append({"id": props["mansao"], "rect": pygame.Rect(o["x"], o["y"], o["width"], o["height"])})
        self.caixas_rua = dict(self.rua.entregas)       # mansão -> caixa de correio da calçada
        self.jogadora_rua = Jogadora(*self.rua.inicio, folha(RUA["sprite"]))
        self.camera_rua = CameraRua(*self.rua.imagem.get_size())

    def ir_para_rua(self, porta_id=None):
        self.modo = "rua"
        self.hud.fechar_resultado()
        self.hud.mudar_andar("Rua dos Bilionários")
        if porta_id:                                    # volta na frente da porta da mansão
            porta = next(p for p in self.portas if p["id"] == porta_id)
            self.jogadora_rua.rect.midtop = (porta["rect"].centerx, porta["rect"].bottom + 6)
            self.jogadora_rua.direcao = Direcao.BAIXO
        self.sons.iniciar_trilha()

    def porta_perto(self):
        area = self.jogadora_rua.rect.inflate(20, 20)
        return next((p for p in self.portas if area.colliderect(p["rect"])), None)

    def caixa_perto(self):
        """A caixa de correio da rua em que ela está encostada (id da mansão) ou None."""
        area = self.jogadora_rua.rect.inflate(60, 50)
        return next((m for m, r in self.caixas_rua.items() if area.colliderect(r)), None)

    def sair_para_a_rua(self):
        """E na porta do térreo: vai para a rua, na frente da mansão, levando a bolsa.
        A missão NÃO acaba: a mansão continua do jeito que estava e dá para voltar pela mesma porta."""
        self.entrega_pendente = True
        self.confirmar_fim = 0.0
        self.ir_para_rua(self.porta_atual)
        self.sons.tocar("elevador")
        titulo = MANSOES[self.porta_atual]["titulo"].replace("Mansão do ", "")
        if len(self.bolsa):
            self.hud.avisar(f"Leve a bolsa até a caixa de correio do {titulo} e aperte {TECLA_ENTREGA}!", 4.0)
        else:
            self.hud.avisar(f"Bolsa vazia. {TECLA_ENTREGA} na caixa de correio do {titulo} encerra a mansão; "
                            "E na porta volta para dentro.", 4.0)

    def estrelas_agora(self):
        """Quantas estrelas ela leva se encerrar a mansão agora (itens entregues e relógio)."""
        return self.cronometro.estrelas_finais(H.estrelas_por_itens(self.achados(), self.total_itens))

    def voltar_para_dentro(self):
        """E na porta da mesma mansão: volta para dentro, na porta de saída, e continua a missão."""
        self.entrega_pendente = False
        self.confirmar_fim = 0.0
        self.modo = "mansao"
        if self.nome_andar != self.fase["andar_inicial"]:
            self.trocar_andar(self.fase["andar_inicial"])
        self.posicionar(self.andar.saida.center if self.andar.saida else ponto_de_entrada(self.andar))
        self.hud.mudar_andar(self.titulo_andar())
        self.confirmar_saida = 0.0
        self.sons.tocar("elevador")

    def entregar_na_rua(self):
        """F na caixa de correio certa.
        Com itens na bolsa: entrega tudo (conta no HUD) e a missão CONTINUA: ela pode voltar para dentro.
        De bolsa vazia: encerra a mansão (pede confirmação: F de novo). Entregou tudo: encerra sozinho."""
        if not len(self.bolsa):
            if self.confirmar_fim <= 0:
                n = self.estrelas_agora()
                self.hud.avisar(f"Encerrar a mansão agora com {n} {'estrela' if n == 1 else 'estrelas'}? "
                                f"Aperte {TECLA_ENTREGA} de novo. (E na porta volta para dentro)", 4.0)
                self.confirmar_fim = 4.0
                self.sons.tocar("clique")
                return
            self.encerrar_mansao()
            return
        caixa = self.caixas_rua[self.porta_atual]
        origem = self.camera_rua.aplicar(caixa).center
        entregues = self.bolsa.esvaziar()
        for item in entregues:
            self.coletados[item.nome] += 1
            self.hud.item_coletado(self.dados_itens[item.nome], origem=origem, silencioso=True)
        self.sons.tocar("raro" if any(i.tipo == "raro" for i in entregues) else "coletar")
        n = len(entregues)
        if self.achados() >= self.total_itens:          # entregou tudo: missão cumprida
            self.hud.avisar(f"Entregou {n} {'item' if n == 1 else 'itens'}: TODAS as provas entregues!", 3.0)
            self.encerrar_mansao()
            return
        self.confirmar_fim = 0.0
        self.hud.avisar(f"Entregou {n} {'item' if n == 1 else 'itens'}! ({self.achados()}/{self.total_itens}) "
                        f"E na porta: voltar para a missão · {TECLA_ENTREGA} de novo: encerrar.", 4.0)

    def encerrar_mansao(self):
        """Termina a mansão no correio: mostra a caixa por um instante e depois o placar."""
        self.entrega_pendente = False
        self.confirmar_fim = 0.0
        self.tempo_entregando = TEMPO_MOSTRANDO_ENTREGA

    def estrelas_da_mansao(self, porta_id):
        return max(self.melhores.get(i, 0) for i in MANSOES[porta_id]["fases"])

    def proxima_porta(self, porta):
        portas = list(MANSOES)
        return portas[(portas.index(porta) + 1) % len(portas)]

    def anterior(self, porta):
        portas = list(MANSOES)
        i = portas.index(porta)
        return portas[i - 1] if i > 0 else None

    def liberada(self, porta):
        ant = self.anterior(porta)
        return ant is None or self.estrelas_da_mansao(ant) >= ESTRELAS_PARA_LIBERAR

    def aviso_trancada(self, porta):
        return f"Trancada! Faça {texto_estrelas(ESTRELAS_PARA_LIBERAR)} na {MANSOES[self.anterior(porta)]['titulo']}"

    def entrar(self, porta_id):
        fases = MANSOES[porta_id]["fases"]
        if len(fases) > 1:                              # na porta do Jesen: escolher a personagem
            self.modo = "escolha"
            self.escolha = {"porta": porta_id, "fases": fases, "indice": 0,
                            "sprites": [folha(FASES[i]["jogadora"]).imagem(Direcao.BAIXO, 0) for i in fases]}
            return
        self.comecar_fase(fases[0], porta_id)

    def proxima_mansao(self):
        porta = self.proxima_porta(self.porta_atual)
        if not self.liberada(porta):                    # ainda trancada: volta na porta desta
            self.ir_para_rua(self.porta_atual)
            self.hud.avisar(self.aviso_trancada(porta), 4.0)
            return
        self.ir_para_rua(porta)
        self.entrar(porta)

    # ================================================================== ESCOLHA DE MANSÃO (tela do Felipe)
    def abrir_selecao(self, titulo=None, subtitulo=None, de_onde="fase"):
        """Tela do Felipe com as 3 mansões: estrelas de cada uma e cadeado nas que ainda não abriram.
        Abre no JOGAR do menu, depois de cada mansão concluída e com TAB na rua.
        de_onde: para onde o ESC volta ("titulo", "rua" ou "fase" = depois de uma mansão -> menu)."""
        self.entrega_pendente = False
        self.tempo_entregando = 0.0
        self.selecao_de_onde = de_onde
        portas = list(MANSOES)
        estrelas, bloqueadas = {}, {}
        for i, porta in enumerate(portas):
            if any(f in self.melhores for f in MANSOES[porta]["fases"]):
                estrelas[i] = self.estrelas_da_mansao(porta)
            if not self.liberada(porta):
                ant = MANSOES[self.anterior(porta)]["titulo"].replace("Mansão do ", "")
                bloqueadas[i] = f"Faça {texto_estrelas(ESTRELAS_PARA_LIBERAR)} no {ant}"
        if self.modo in ("fase_concluida", "vitoria_esposa", "missao_concluida"):
            concluida = portas.index(self.porta_atual) + 1      # "PRÓXIMA" na mansão seguinte
        else:
            concluida = next((i for i, p in enumerate(portas) if p not in self.concluidas), len(portas))
            concluida = max(1, concluida)
        voltar = "menu" if de_onde in ("titulo", "fase") else "rua"
        self.selecao = TelaEscolhaFase(self, fase_concluida=concluida, estrelas=estrelas, sons=self.sons,
                                       ao_escolher=self.escolheu_mansao, ao_voltar=self.voltar_da_selecao,
                                       mostrar_todas=True, bloqueadas=bloqueadas, titulo=titulo, subtitulo=subtitulo,
                                       fundo=lambda t: self.telas["titulo"].desenhar_fundo(t, escurecer=228),
                                       largura=LARGURA, altura=ALTURA,
                                       teclas_extras={pygame.K_r: self.ir_da_selecao_para_rua},
                                       rodape=f"A/D ou setas: escolher     ENTER: jogar     R: passear na rua     ESC: {voltar}")
        self.modo = "selecao"

    def escolheu_mansao(self, indice):
        porta = list(MANSOES)[indice]
        self.selecao = None
        self.ir_para_rua(porta)
        self.escolha_da_selecao = True                  # (ESC na escolha de personagem volta para a seleção)
        self.entrar(porta)

    def voltar_da_selecao(self):
        self.selecao = None
        if self.selecao_de_onde == "rua":
            self.ir_para_rua(self.porta_atual)
        else:
            self.ir_para_titulo()

    def ir_da_selecao_para_rua(self):
        self.selecao = None
        self.sons.tocar("clique")
        self.ir_para_rua(self.porta_atual)

    def ir_para_menu(self):                             # (a tela do Felipe chama isto no ESC, se não tiver ao_voltar)
        self.selecao = None
        self.ir_para_titulo()

    def atualizar_rua(self, dt):
        if self.tempo_entregando > 0:                   # acabou de entregar: espera um pouco e mostra o placar
            self.tempo_entregando -= dt
            if self.tempo_entregando <= 0:
                self.tempo_entregando = 0.0
                self.sair_da_mansao()
                return
        elif self.modo == "rua" and self.entrega_pendente:
            self.cronometro.atualizar(dt)               # o relógio continua na rua (a missão não acabou)
            self.pisca_bolsa = max(0.0, self.pisca_bolsa - dt)
            self.confirmar_fim = max(0.0, self.confirmar_fim - dt)
        if self.modo == "rua" and self.tempo_entregando <= 0:
            self.jogadora_rua.mover(dt, pygame.key.get_pressed(), self.rua.paredes)
            p = self.porta_perto()
            caixa = self.caixa_perto()
            minha = MANSOES[self.porta_atual]["titulo"].replace("Mansão do ", "")
            if self.entrega_pendente and caixa == self.porta_atual:
                n = len(self.bolsa)
                if n:
                    self.hud.dica(TECLA_ENTREGA, f"Entregar {n} {'item' if n == 1 else 'itens'} (a missão continua)")
                else:
                    e = self.estrelas_agora()
                    self.hud.dica(TECLA_ENTREGA, f"Encerrar a mansão com {e} {'estrela' if e == 1 else 'estrelas'}")
            elif self.entrega_pendente and caixa:
                self.hud.dica(TECLA_ENTREGA, f"Essa caixa não é a sua: use a caixa do {minha}")
            elif self.entrega_pendente and p and p["id"] == self.porta_atual:
                self.hud.dica("E", f"Voltar para a missão na {MANSOES[p['id']]['titulo']}")
            elif self.entrega_pendente and p:
                self.hud.dica("E", f"Você está no meio da missão na {MANSOES[self.porta_atual]['titulo']}")
            elif p and not self.liberada(p["id"]):
                self.hud.dica("E", self.aviso_trancada(p["id"]))
            elif p:
                n = self.estrelas_da_mansao(p["id"])
                self.hud.dica("E", f"Entrar: {MANSOES[p['id']]['titulo']}  ({n}/3 estrelas)")
        self.camera_rua.seguir(self.jogadora_rua.rect)
        self.hud.desconfianca = 0
        self.hud.atualizar(dt)
        self.sons.atualizar_trilha(dt, 0)

    def desenhar_rua(self):
        cam = self.camera_rua
        self.tela.fill((10, 10, 14))
        cam.desenhar(self.tela, self.rua.imagem)
        for p in self.portas:                            # estrelas (ou cadeado) em cima de cada porta
            r = cam.aplicar(p["rect"])
            cx, cy = r.centerx, r.top - 100
            fundo = pygame.Rect(0, 0, 96, 30)
            fundo.center = (cx, cy)
            if self.liberada(p["id"]):
                H.painel(self.tela, fundo, 200, raio=15)
                H.fileira_estrelas(self.tela, cx, cy, self.estrelas_da_mansao(p["id"]), r=10)
            else:
                fundo.width = 190
                fundo.center = (cx, cy)
                H.painel(self.tela, fundo, 215, borda=(214, 26, 34, 255), raio=15)
                cadeado(self.tela, fundo.x + 18, cy, 1.0)
                ant = MANSOES[self.anterior(p["id"])]["titulo"].replace("Mansão do ", "")
                img = self.fonte_peq.render(f"{ESTRELAS_PARA_LIBERAR}       no {ant}", True, (255, 255, 255))
                pos = img.get_rect(midleft=(fundo.x + 36, cy + 1))
                self.tela.blit(img, pos)
                H.estrela_hud(self.tela, pos.x + 22, cy, 8, True)
                veu = pygame.Surface((r.width, 100), pygame.SRCALPHA)
                veu.fill((0, 0, 0, 120))
                self.tela.blit(veu, (r.x, r.y - 100))
                cadeado(self.tela, r.centerx, r.y - 48, 1.8)
        self.jogadora_rua.desenhar(self.tela, cam)
        levando = self.entrega_pendente or self.tempo_entregando > 0
        if levando and self.porta_atual in self.caixas_rua:      # a caixa de correio certa, piscando
            r = cam.aplicar(self.caixas_rua[self.porta_atual])
            if self.tempo_entregando > 0:
                texto = "ENTREGUE!"
            elif len(self.bolsa):
                texto = f"{TECLA_ENTREGA}: ENTREGAR AQUI"
            else:
                texto = f"{TECLA_ENTREGA}: ENCERRAR A MANSÃO"
            destacar_caixa_rua(self.tela, r, self.tempo_menus, self.fonte_peq_negrito, texto)
        total = sum(self.melhores.values())
        maximo = 3 * sum(len(m["fases"]) for m in MANSOES.values())
        self.hud.desenhar_rua(self.tela, "Rua dos Bilionários", total, maximo)
        if levando:                                     # relógio e bolsa da mansão que ela acabou de sair
            painel_tempo(self.tela, self.fonte_peq_negrito, self.fonte_peq, self.cronometro, LARGURA - 10, 10,
                         self.tempo_menus)
            painel_bolsa(self.tela, self.fonte_peq_negrito, self.fonte_peq, len(self.bolsa), LARGURA - 10, 64,
                         self.pisca_bolsa)
            painel_entregues(self.tela, self.fonte_peq_negrito, self.fonte_peq, self.achados(), self.total_itens,
                             self.estrelas_agora(), LARGURA - 10, 118)
        if self.modo == "escolha":
            self.desenhar_escolha()
        if self.entrega_pendente:
            self.faixa_de_ajuda(f"WASD andar · {TECLA_ENTREGA} na caixa de correio: entregar (de bolsa vazia: "
                                "encerrar) · E na porta: voltar para a missão · ESC pausa")
        else:
            self.faixa_de_ajuda("WASD andar · E entrar · TAB mansões · F2 próxima mansão · M som · ESC pausa")

    def desenhar_escolha(self):
        """Na porta do Jesen: com qual personagem jogar."""
        escuro = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        escuro.fill((0, 0, 0, 170))
        self.tela.blit(escuro, (0, 0))
        e = self.escolha
        caixa = pygame.Rect(0, 0, 260 * len(e["fases"]) + 40, 360)
        caixa.center = (LARGURA // 2, ALTURA // 2)
        H.painel(self.tela, caixa, 235, borda=(118, 210, 30, 255), raio=16)
        titulo = self.fonte_grande.render(MANSOES[e["porta"]]["titulo"], True, (255, 255, 255))
        self.tela.blit(titulo, titulo.get_rect(midtop=(caixa.centerx, caixa.y + 18)))
        sub = self.fonte.render("Com quem você quer entrar?", True, (190, 196, 214))
        self.tela.blit(sub, sub.get_rect(midtop=(caixa.centerx, caixa.y + 58)))
        for k, indice in enumerate(e["fases"]):
            fase = FASES[indice]
            r = pygame.Rect(caixa.x + 20 + k * 260, caixa.y + 92, 240, 220)
            escolhido = k == e["indice"]
            pygame.draw.rect(self.tela, (40, 46, 62) if escolhido else (26, 30, 42), r, border_radius=12)
            pygame.draw.rect(self.tela, fase["cor_hud"] if escolhido else (80, 86, 106), r, 3 if escolhido else 1, border_radius=12)
            img = e["sprites"][k]
            img = pygame.transform.scale(img, (img.get_width() * 2, img.get_height() * 2))
            self.tela.blit(img, img.get_rect(midtop=(r.centerx, r.y - 6)))
            nome = self.fonte_grande.render(fase["subtitulo"].capitalize(), True, fase["cor_hud"])
            self.tela.blit(nome, nome.get_rect(midtop=(r.centerx, r.y + 116)))
            acesso = ACESSO_SALA_SECRETA.get(fase.get("fase_jesen"))
            if acesso:
                linha = "Sala secreta: tem a facial" if acesso == "facial" else "Sala secreta: precisa da senha"
                img = self.fonte_peq.render(linha, True, (190, 196, 214))
                self.tela.blit(img, img.get_rect(midtop=(r.centerx, r.y + 156)))
            H.fileira_estrelas(self.tela, r.centerx, r.y + 196, self.melhores.get(indice, 0), r=9)
            self.tela.blit(self.fonte_peq.render(str(k + 1), True, (150, 156, 176)), (r.x + 10, r.y + 8))
        dica = self.fonte_peq.render("A/D ou setas ou 1/2: escolher · ENTER entrar · ESC voltar", True, (150, 156, 176))
        self.tela.blit(dica, dica.get_rect(midbottom=(caixa.centerx, caixa.bottom - 14)))

    # ================================================================== MANSÃO
    def comecar_fase(self, indice, porta_id):
        self.indice_fase = indice
        self.porta_atual = porta_id
        self.modo = "mansao"
        self.carregar_fase()
        self.sons.tocar("elevador")

    def carregar_fase(self):
        self.fase = dict(FASES[self.indice_fase])
        self.andares = {}
        for nome in self.fase["andares"]:
            arquivo = caminho("mapas", nome)
            if os.path.exists(arquivo + ".png") and os.path.exists(arquivo + ".tmj"):
                self.andares[nome] = Andar(arquivo)
            else:
                print("Andar não encontrado:", nome)
        self.ordem = [n for n in self.fase["andares"] if n in self.andares]
        self.nome_andar = self.fase["andar_inicial"]
        self.andar = self.andares[self.nome_andar]
        self.camera = ativar_andar(self.andar)
        self.preparar_cofres()                            # (antes das câmeras, que usam os móveis)
        self.jogadora = Jogadora(*ponto_de_entrada(self.andar), folha(self.fase["jogadora"]))
        self.posicionar(ponto_de_entrada(self.andar))
        self.gerente = GerenciadorDesconfianca()          # barra de desconfiança (Tiago)
        self.criar_npcs()
        self.criar_cameras()
        self.preparar_passagens()
        self.sortear_itens()
        self.criar_fechaduras()
        self.coletados = {d["nome"]: 0 for d in self.fase["itens"]}
        self.dados_itens = {d["nome"]: d for d in self.fase["itens"]}
        self.busca = None                 # [andar, índice do esconderijo, progresso]
        self.teclado = None               # janela de digitar senha (quando aberta)
        self.scanner = None               # leitor facial do quadro (quando lendo)
        self.fala_jogadora = None         # [texto, tempo] balão em cima da jogadora
        self.fala_quadro = None           # [texto, tempo] balão do leitor do quadro
        self.tempo_auto = 0.0             # contagem da autodestruição
        self.bolsa = Bolsa()              # o que ela pegou e ainda não entregou na caixa de correio
        self.cronometro = Cronometro(self.fase["numero"])
        self.modo_flagras = self.fase.get("fase_jesen") in FASES_COM_FLAGRAS
        self.flagras = 0                  # fase 3B: quantas vezes os seguranças viram ela vasculhando
        self.espera_flagra = {}           # quem já contou: id -> segundos até poder contar de novo
        self.pisca_flagra = 0.0
        self.pisca_bolsa = 0.0
        self.confirmar_saida = 0.0        # (não usado mais: sair pela porta sempre leva para a rua)
        self.confirmar_fim = 0.0
        self.entrega_pendente = False     # (na rua, levando a bolsa para o correio)
        self.tempo_entregando = 0.0
        self.pendente = None
        self.transicao = Transicao(LARGURA, ALTURA)
        self.estado = "jogando"           # jogando / perdeu
        self.tempo_pega = 0.0
        self.motivo_pega = "pega"
        self.estrelas_antes = 0
        self.alertou = False
        fase_hud = dict(self.fase, mensagem_final="Tudo entregue no correio!")
        self.hud.iniciar_fase(fase_hud)
        self.hud.mostrar_desconfianca = not self.modo_flagras
        self.hud.mudar_andar(self.titulo_andar())
        self.sons.iniciar_trilha()

    @property
    def desconfianca(self):
        return self.gerente.nivel

    @desconfianca.setter
    def desconfianca(self, valor):
        self.gerente.nivel = max(0.0, min(100.0, valor))

    def criar_npcs(self):
        """NPCs do Tiago (Seguranca, Marido, RoboAspirador) com os sprites do Miguel."""
        self.npcs = {}
        fase_jesen = self.fase.get("fase_jesen")
        folhas = {quem: AnimacaoFolha(folha(arq)) for quem, arq in self.fase["npcs"].items()}
        for nome, andar in self.andares.items():
            lista = []
            rotas = andar.patrulhas_da_fase(fase_jesen) if fase_jesen else andar.patrulhas
            for pat in rotas:
                quem = pat["quem"]
                if quem not in self.fase["npcs"] and quem != "robo":
                    continue
                anim = folhas.get(quem) or AnimacaoFolha(folha("robo" if quem == "robo" else None))
                lista.append(criar_npc(quem, pat["pontos"], anim))
            self.npcs[nome] = lista

    def criar_cameras(self):
        """Câmeras de segurança do Tiago: cada andar tem as suas."""
        self.cameras = {}
        for nome, andar in self.andares.items():
            self.cameras[nome] = [CameraSeguranca(c, andar.esconderijos) for c in andar.cameras]

    def preparar_cofres(self):
        """Todo cofre guarda um item RARO. O raro da mansão vai para o cofre escolhido em COFRE_DO_RARO
        (no Jesen: o quadro da caveira); os outros "cofres" do mapa viram móveis comuns, sem senha."""
        cofres = [(nome, i) for nome, andar in self.andares.items()
                  for i, e in enumerate(andar.esconderijos) if e["tipo"] == "cofre"]
        raros = sum(d["quantidade"] for d in self.fase["itens"] if d["tipo"] == "raro")
        escolhido = COFRE_DO_RARO.get(str(self.fase["numero"]))
        cofres.sort(key=lambda c: self.andares[c[0]].esconderijos[c[1]]["nome"] != escolhido)   # o escolhido primeiro
        self.cofres = cofres[:raros]      # os cofres de verdade (um por item raro)
        for nome, i in cofres[raros:]:
            e = self.andares[nome].esconderijos[i]
            e["tipo"] = "armario"
            e["tempo_busca"] = min(e["tempo_busca"], 2.0)

    def sortear_itens(self):
        """Sorteia onde cada item fica: dentro de um esconderijo ou à vista no chão."""
        vagas = []
        for nome, andar in self.andares.items():
            vagas += [("esconderijo", nome, i) for i in range(len(andar.esconderijos))]
            vagas += [("chao", nome, rect) for rect in andar.itens_livres]
        itens = [criar_coletavel(d) for d in self.fase["itens"] for _ in range(d["quantidade"])]
        random.shuffle(vagas)
        self.conteudo, self.no_chao, self.revistados = {}, [], set()
        # O que o dono esconde na SALA SECRETA vai para os móveis de lá
        nome_secreto = ITENS_SALA_SECRETA.get(self.fase.get("fase_jesen"))
        na_secreta = [v for v in vagas if v[0] == "esconderijo" and self.na_sala_secreta(v[1], v[2])
                      and (v[1], v[2]) not in self.cofres]
        for item in [i for i in itens if i.nome == nome_secreto]:
            if na_secreta:
                vaga = na_secreta.pop()
                vagas.remove(vaga)
                itens.remove(item)
                self.conteudo[(vaga[1], vaga[2])] = item
        # Os itens RAROS vão para dentro dos cofres (cada um com a sua senha), na ordem dos cofres
        cofres = [("esconderijo", nome, i) for nome, i in self.cofres]
        for item in [i for i in itens if i.tipo == "raro"]:
            if cofres:
                vaga = cofres.pop(0)
                vagas.remove(vaga)
                itens.remove(item)
                self.conteudo[(vaga[1], vaga[2])] = item
        for item, vaga in zip(itens, vagas):
            if vaga[0] == "esconderijo":
                self.conteudo[(vaga[1], vaga[2])] = item
            else:
                self.no_chao.append((vaga[1], vaga[2], item))
        self.total_itens = sum(d["quantidade"] for d in self.fase["itens"])

    # ================================================================== SENHAS (cofres e sala secreta)
    def eh_cofre(self, nome_andar, i):
        return self.andares[nome_andar].esconderijos[i]["tipo"] == "cofre"

    def sala_secreta_da(self, andar, passagem):
        """A sala do outro lado da passagem: o nome dela vem depois do "->" no nome da passagem
        (ex.: "Passagem secreta (quadro da cozinha -> suíte)"). Se não achar, a sala colada nela."""
        destino = passagem.get("destino") or passagem["nome"].split("->")[-1].strip(" )")
        for nome, rect in andar.salas:
            if destino and destino.lower() in nome.lower():
                return nome, rect
        lado_de_cima = (passagem["rect"].centerx, passagem["rect"].top - 20)
        return next(((n, r) for n, r in andar.salas if r.collidepoint(lado_de_cima)), (None, None))

    def preparar_passagens(self):
        """Acha as passagens secretas de cada andar e a sala que fica do outro lado delas."""
        acesso = ACESSO_SALA_SECRETA.get(self.fase.get("fase_jesen"), "senha")
        self.passagens = []               # {andar, passagem, sala, rect da sala, acesso, fechadura}
        for nome, andar in self.andares.items():
            for p in andar.passagens:
                senha = p["senha"] if isinstance(p["senha"], str) and p["senha"].isdigit() else None
                sala, rect = self.sala_secreta_da(andar, p)
                self.passagens.append({"andar": nome, "passagem": p, "sala": sala, "rect_sala": rect,
                                       "acesso": acesso,
                                       "fechadura": Fechadura("sala", "Sala secreta", senha,
                                                              precisa_senha=acesso == "senha")})

    def na_sala_secreta(self, nome_andar, i):
        e = self.andares[nome_andar].esconderijos[i]
        return any(p["andar"] == nome_andar and p["rect_sala"] and p["rect_sala"].colliderect(e["rect"])
                   for p in self.passagens)

    def criar_fechaduras(self):
        """Uma senha para CADA cofre (+ a da sala secreta, quando ela precisa de senha).
        As senhas ficam em pistas (papéis) escondidas em esconderijos vazios fora da sala secreta,
        e cada pista diz de qual cofre ela é."""
        self.fechaduras_cofre = {}        # (andar, índice do esconderijo) -> Fechadura daquele cofre
        senhas_usadas = set()
        for nome, i in self.cofres:
            f = Fechadura("cofre", self.andares[nome].esconderijos[i]["nome"])
            while f.senha in senhas_usadas:            # dois cofres nunca com a mesma senha
                f = Fechadura("cofre", f.nome)
            senhas_usadas.add(f.senha)
            self.fechaduras_cofre[(nome, i)] = f
        livres = []
        for nome, andar in self.andares.items():
            for i, e in enumerate(andar.esconderijos):
                if (nome, i) not in self.conteudo and e["tipo"] != "cofre" and not self.na_sala_secreta(nome, i):
                    livres.append((nome, i))
        random.shuffle(livres)
        self.pistas = {}                  # (andar, índice do esconderijo) -> fechadura
        for f in self.fechaduras():
            if not f.precisa_senha:
                continue
            if livres:
                self.pistas[livres.pop()] = f
            else:
                f.descoberta = True       # sem lugar para a pista: a senha já vem anotada

    def fechaduras(self):
        return list(self.fechaduras_cofre.values()) + [p["fechadura"] for p in self.passagens]

    def bloqueios(self):
        """Passagens ainda trancadas funcionam como parede."""
        return [p["passagem"]["rect"] for p in self.passagens
                if p["andar"] == self.nome_andar and not p["fechadura"].aberta]

    def passagem_perto(self):
        area = self.jogadora.rect.inflate(40, 60)
        for p in self.passagens:
            if p["andar"] == self.nome_andar and not p["fechadura"].aberta and area.colliderect(p["passagem"]["rect"]):
                return p
        return None

    def cofre_trancado_perto(self):
        i = self.esconderijo_perto()
        f = self.fechaduras_cofre.get((self.nome_andar, i))
        if i is not None and f and not f.aberta:
            return i
        return None

    def abrir_teclado(self, fechadura, titulo, subtitulo, perigo=False):
        self.teclado = TecladoSenha(fechadura, titulo, subtitulo, perigo)
        self.busca = None
        self.sons.tocar("clique")

    def usar_quadro(self, p):
        """E no quadro: o leitor facial lê o rosto da jogadora (3A reconhece, 3B nega)."""
        self.scanner = ScannerFacial(reconhece=p["acesso"] == "facial")
        self.scanner.passagem = p
        self.busca = None
        self.sons.tocar("atalho")

    def fim_do_scanner(self):
        p = self.scanner.passagem
        reconheceu = self.scanner.reconhece
        self.scanner = None
        if reconheceu:                                  # infiltrada: entra direto
            p["fechadura"].aberta = True
            self.fala_jogadora = [FALA_FACIAL_OK, 4.5]
            self.hud.avisar("Facial reconhecida! A passagem abriu.", 3.0)
            self.sons.tocar("raro")
        else:                                           # esposa: senha, sem segunda chance
            self.fala_quadro = [FALA_FACIAL_NEGADA, 2.5]
            self.abrir_teclado(p["fechadura"], "Leitor do quadro: " + FALA_FACIAL_NEGADA.split(".")[0],
                               "Digite a senha da sala secreta", perigo=True)

    def resultado_do_teclado(self, resultado):
        if resultado in ("certa", "fechou"):
            perigo = self.teclado.perigo
            self.teclado = None
            if resultado == "certa":
                self.sons.tocar("raro")
                self.hud.avisar("Senha certa! A passagem abriu." if perigo else
                                "Senha certa! O cofre abriu: segure ESPAÇO para pegar.", 3.0)
        elif resultado == "errada":
            if self.teclado.perigo:                     # sala secreta: AUTODESTRUIÇÃO
                self.teclado = None
                self.iniciar_autodestruicao()
                return
            self.sons.tocar("vazio")
            if not self.imortal:
                self.desconfianca += DESCONFIANCA_SENHA_ERRADA
        elif resultado is None:
            self.sons.tocar("clique")

    def tecla_no_teclado(self, evento):
        self.resultado_do_teclado(self.teclado.tecla(evento))

    def mouse_no_teclado(self, evento):
        resultado = self.teclado.mouse(evento)
        if resultado != "fora":
            self.resultado_do_teclado(resultado)

    def iniciar_autodestruicao(self):
        self.estado = "autodestruicao"
        self.tempo_auto = 0.0
        self.alarmes_tocados = 0
        self.sons.tocar("flagrado")

    def achou_pista(self, nome_esconderijo, fechadura):
        fechadura.descoberta = True
        rotulo = "PISTA: SENHA DA SALA SECRETA" if fechadura.tipo == "sala" else "PISTA: SENHA DE UM COFRE"
        self.hud.mostrar_mensagem(nome_esconderijo, fechadura.texto_pista, cor=(255, 215, 80),
                                  rotulo=rotulo, icone="documento.png")
        self.hud.avisar("Senha anotada no caderninho!", 2.5)
        self.sons.tocar("coletar")

    def titulo_andar(self):
        return self.andar.titulo or self.nome_andar

    def achados(self):
        return sum(self.coletados.values())

    def sala_de(self, ponto):
        return next((nome for nome, rect in self.andar.salas if rect.collidepoint(ponto)), None)

    def no_elevador(self):
        return self.andar.elevador is not None and self.jogadora.rect.colliderect(self.andar.elevador)

    def na_saida(self):
        """Encostada na porta de saída do térreo? (nunca junto com a escada/elevador)"""
        if self.andar.saida is None or self.no_elevador():
            return False
        return self.jogadora.rect.colliderect(self.andar.saida.inflate(8, 8))

    def tentar_sair(self):
        """E na porta: sai para a rua (a missão continua). Lá ela entrega no correio e/ou encerra a mansão."""
        self.sair_para_a_rua()

    def posicionar(self, ponto):
        """Coloca a jogadora no ponto; se cair dentro de uma parede, procura o lugar livre mais perto."""
        r = self.jogadora.rect
        r.center = ponto
        paredes = self.andar.paredes
        limites = self.andar.imagem.get_rect()
        if r.collidelist(paredes) == -1:
            return
        for raio in range(6, 420, 6):
            for dx, dy in ((0, raio), (0, -raio), (raio, 0), (-raio, 0),
                           (raio, raio), (-raio, raio), (raio, -raio), (-raio, -raio)):
                r.center = (ponto[0] + dx, ponto[1] + dy)
                if r.collidelist(paredes) == -1 and limites.contains(r):
                    return
        r.center = ponto

    def usar_elevador(self, direcao):
        if self.transicao.ativa or not self.no_elevador():
            return
        i = self.ordem.index(self.nome_andar) + direcao
        if not 0 <= i < len(self.ordem):
            self.hud.avisar("Não tem andar para lá.")
            return
        destino = self.ordem[i]
        self.pendente = destino
        self.transicao.iniciar(tipo_transicao(self.fase, self.nome_andar, destino, self.andar))
        self.sons.tocar("elevador")

    def trocar_andar(self, destino):
        self.nome_andar = destino
        self.andar = self.andares[destino]
        self.camera = ativar_andar(self.andar)
        self.posicionar(self.andar.elevador.center if self.andar.elevador else ponto_de_entrada(self.andar))
        self.busca = None
        self.hud.mudar_andar(self.titulo_andar())

    def fala_de(self, quem):
        chave = self.fase["npcs"].get(quem) if quem == "marido" else quem
        return random.choice(FALAS.get(chave, FALAS["seguranca"]))

    def esconderijo_perto(self):
        area = self.jogadora.rect.inflate(56, 56)
        for i, e in enumerate(self.andar.esconderijos):
            if (self.nome_andar, i) not in self.revistados and area.colliderect(e["rect"]):
                return i
        return None

    def atualizar_busca(self, dt, teclas):
        i = self.esconderijo_perto()
        if i is None or not teclas[pygame.K_SPACE] or self.cofre_trancado_perto() is not None:
            self.busca = None             # cofre trancado: primeiro a senha (ESPAÇO abre o teclado)
            return False
        if self.busca is None or self.busca[1] != i:
            self.busca = [self.nome_andar, i, 0.0]
            self.sons.tocar("revistar")
        e = self.andar.esconderijos[i]
        self.busca[2] += dt / e["tempo_busca"]
        if self.busca[2] >= 1:
            self.revistados.add((self.nome_andar, i))
            item = self.conteudo.pop((self.nome_andar, i), None)
            pista = self.pistas.pop((self.nome_andar, i), None)
            if item:
                self.pegar(item)
            if pista:
                self.achou_pista(e["nome"], pista)
            if not item and not pista:
                self.hud.mostrar_mensagem(e["nome"], random.choice(VAZIO))
                self.sons.tocar("vazio")
            self.busca = None
        return True

    def pegar(self, item):
        """Achou um item: vai para a BOLSA. Só conta depois de entregar na caixa de correio."""
        self.bolsa.guardar(item)
        self.pisca_bolsa = 0.6
        dados = self.dados_itens[item.nome]
        self.hud.mostrar_mensagem(item.nome, item.mensagem, cor=item.cor, icone=dados.get("icone"),
                                  rotulo=f"NA BOLSA ({len(self.bolsa)}) · ENTREGUE NO CORREIO DA RUA")
        item.ao_coletar(self)                           # polimorfismo: o ItemRaro faz a desconfiança subir
        if len(self.bolsa) + self.achados() >= self.total_itens:
            self.hud.avisar("Pegou tudo! Saia pela porta do térreo (E) e entregue no correio da rua.", 4.5)

    def sair_da_mansao(self, pega=False, motivo="pega"):
        estrelas_itens = H.estrelas_por_itens(self.achados(), self.total_itens)
        estrelas = 0 if pega else self.cronometro.estrelas_finais(estrelas_itens)
        if not pega and estrelas == 0:                  # terminou sem nenhuma estrela: NÃO é vitória
            pega = True
            if self.achados() == 0:
                motivo = "sem_provas"                   # saiu sem entregar nada
            elif estrelas_itens == 0:
                motivo = "poucas_provas"                # entregou menos de 1/3 dos itens
            else:
                motivo = "tempo"                        # o relógio tirou todas as estrelas
        self.motivo_derrota = motivo
        recorde = self.melhores.get(self.indice_fase, 0)
        proxima = self.proxima_porta(self.porta_atual)
        tinha_proxima = self.liberada(proxima)
        self.melhores[self.indice_fase] = max(recorde, estrelas)
        if not pega:
            recordes.registrar(self.indice_fase, estrelas)     # salva no recordes.json (Felipe)
        tem_proxima = self.liberada(proxima)
        self.resultado = {"estrelas": estrelas, "achados": self.achados(), "total": self.total_itens,
                          "pontos": self.hud.pontos, "recorde": recorde, "tempo": self.cronometro.tempo,
                          "perdidas_tempo": min(estrelas_itens, self.cronometro.penalidade()),
                          "perdidos_bolsa": len(self.bolsa),
                          "liberou": MANSOES[proxima]["titulo"] if tem_proxima and not tinha_proxima else None,
                          "trancada": MANSOES[proxima]["titulo"] if not tem_proxima else None}
        self.sons.tocar("derrota" if pega else "vitoria")
        esposa_jesen = self.fase.get("fase_jesen") == "3b"
        if pega:                                        # a esposa do Jesen tem a tela da autodestruição
            self.abrir_tela("derrota_esposa" if esposa_jesen and motivo == "autodestruicao" else "derrota")
            return
        self.concluidas.add(self.porta_atual)
        if esposa_jesen:                                # vitória da esposa do Jesen: a arte própria
            self.missao_mostrada = self.missao_mostrada or len(self.concluidas) == len(MANSOES)
            self.abrir_tela("vitoria_esposa")
        elif len(self.concluidas) == len(MANSOES) and not self.missao_mostrada:
            self.missao_mostrada = True                 # saiu das 3 mansões: fim da missão!
            self.abrir_tela("missao_concluida")
        else:
            self.abrir_tela("fase_concluida")

    def atualizar_mansao(self, dt):
        if self.transicao.atualizar(dt) and self.pendente:      # a porta fechou: troca de andar
            self.trocar_andar(self.pendente)
            self.pendente = None
        for fala in (self.fala_jogadora, self.fala_quadro):
            if fala:
                fala[1] -= dt
        self.pisca_bolsa = max(0.0, self.pisca_bolsa - dt)
        self.pisca_flagra = max(0.0, self.pisca_flagra - dt)
        self.confirmar_saida = max(0.0, self.confirmar_saida - dt)
        for quem in list(self.espera_flagra):
            self.espera_flagra[quem] -= dt
        if self.estado == "jogando" and not self.hud.intro_ativa:
            self.cronometro.atualizar(dt)               # o relógio da mansão (pausa não conta)
        if self.fala_jogadora and self.fala_jogadora[1] <= 0:
            self.fala_jogadora = None
        if self.fala_quadro and self.fala_quadro[1] <= 0:
            self.fala_quadro = None
        if self.estado == "autodestruicao":             # errou a senha da sala secreta
            self.tempo_auto += dt
            if self.tempo_auto >= self.alarmes_tocados * 0.8:
                self.sons.tocar("alerta")
                self.alarmes_tocados += 1
            if self.tempo_auto >= DURACAO_AUTODESTRUICAO:
                self.sair_da_mansao(pega=True, motivo="autodestruicao")
                return
        elif self.teclado:                              # digitando senha: o jogo espera
            self.teclado.atualizar(dt)
        elif self.scanner:                              # leitor facial lendo: o jogo espera
            self.scanner.atualizar(dt)
            if self.scanner.terminou:
                self.fim_do_scanner()
        elif self.estado == "jogando" and not self.transicao.ativa and not self.hud.intro_ativa:
            self.atualizar_jogo(dt)
        if self.estado == "perdeu":                     # pega: mostra a derrota depois de um instante
            self.tempo_pega += dt
            if self.tempo_pega > (2.0 if self.motivo_pega == "flagras" else 1.2):
                self.sair_da_mansao(pega=True, motivo=self.motivo_pega)
                return
        elif self.estado == "jogando" and not self.transicao.ativa and not self.teclado and not self.scanner:
            i = self.esconderijo_perto()
            if self.na_saida():
                n = len(self.bolsa)
                if n:
                    self.hud.dica("E", f"Sair para a rua e entregar {n} {'item' if n == 1 else 'itens'} no correio")
                else:
                    self.hud.dica("E", "Sair para a rua (lá: voltar ou encerrar no correio)")
            elif self.passagem_perto():
                self.hud.dica("E", "Examinar o quadro... tem um leitor facial escondido!")
            elif self.cofre_trancado_perto() is not None:
                self.hud.dica("ESPAÇO", "Cofre trancado: digitar a senha (" + self.andar.esconderijos[i]["nome"] + ")")
            elif i is not None:
                self.hud.dica("ESPAÇO", "Revistar: " + self.andar.esconderijos[i]["nome"])
                if self.busca:
                    self.hud.busca(self.busca[2])
            elif self.no_elevador():
                self.hud.dica("E / Q", "Subir / descer")
        self.camera.visao_total = self.depurar
        self.camera.seguir(self.jogadora.rect, dt)
        if self.hud.estrelas > self.estrelas_antes:     # som de estrela nova
            self.sons.tocar("raro")
        self.estrelas_antes = self.hud.estrelas
        if self.desconfianca >= 75 and not self.alertou:
            self.sons.tocar("alerta")
            self.alertou = True
        elif self.desconfianca < 60:
            self.alertou = False
        self.hud.desconfianca = 0 if self.modo_flagras else self.desconfianca
        self.hud.atualizar(dt)
        self.sons.atualizar_trilha(dt, self.flagras * 20 if self.modo_flagras else self.desconfianca)

    def flagrar(self, quem, tipo):
        """Fase 3B: alguém viu ela vasculhando. Cada um só conta de novo depois de ESPERA_ENTRE_FLAGRAS."""
        if self.espera_flagra.get(id(quem), 0) > 0 or self.imortal:
            return
        self.espera_flagra[id(quem)] = ESPERA_ENTRE_FLAGRAS
        self.flagras += 1
        self.pisca_flagra = 0.8
        self.busca = None                               # levou um susto: parou de revistar
        fala = random.choice(FALAS_FLAGRA.get(tipo, FALAS_FLAGRA["seguranca"]))
        if tipo == "camera":
            self.hud.avisar(f"{fala} ({self.flagras}/{FLAGRAS_MAXIMO})", 2.5)
        else:
            quem.falar(fala)
            self.hud.avisar(f"Flagrada! ({self.flagras}/{FLAGRAS_MAXIMO})", 2.0)
        self.sons.tocar("flagrado")

    def atualizar_jogo(self, dt):
        teclas = pygame.key.get_pressed()
        vasculhando = self.atualizar_busca(dt, teclas)
        if not vasculhando:
            self.jogadora.mover(dt, teclas, self.andar.paredes + self.bloqueios())
        for registro in list(self.no_chao):             # itens à vista
            nome, rect, item = registro
            if nome == self.nome_andar and self.jogadora.rect.colliderect(rect.inflate(10, 10)):
                self.no_chao.remove(registro)
                self.pegar(item)
        # Armadilhas (Tiago): câmeras e NPCs só "flagram" se ela estiver VASCULHANDO
        aumento = 0.0
        for cam in self.cameras.get(self.nome_andar, []):
            cam.atualizar(dt)
            if cam.detectar(self.jogadora.rect, vasculhando):
                if self.modo_flagras:
                    self.flagrar(cam, "camera")
                else:
                    aumento += cam.taxa_desconfianca()
        sala_jogadora = self.sala_de(self.jogadora.rect.center)
        for npc in self.npcs.get(self.nome_andar, []):
            npc.atualizar(dt)
            if npc.detectar(self.jogadora.rect, vasculhando, sala_jogadora, self.sala_de(npc.rect.center)):
                if self.modo_flagras:
                    self.flagrar(npc, npc.quem)
                else:
                    aumento += npc.taxa_desconfianca()
                    if npc.tempo_fala <= 0:
                        npc.falar(self.fala_de(npc.quem))
            else:
                npc.atualizar_fala_ambiente(dt, self.jogadora.rect, self.fase["npcs"])
        if self.modo_flagras:                           # fase 3B: sem barra, só os flagras
            if self.flagras >= FLAGRAS_MAXIMO and self.estado == "jogando":
                self.estado = "perdeu"
                self.motivo_pega = "flagras"
                self.tempo_pega = 0.0
            return
        estourou = self.gerente.estourada                 # (item raro ou senha errada podem encher a barra)
        self.gerente.atualizar(dt, aumento, self.fase["velocidade_desconfianca"], self.imortal)
        if estourou or self.gerente.estourada:
            self.estado = "perdeu"
            self.motivo_pega = "pega"
            self.tempo_pega = 0.0

    def desenhar_mansao(self):
        cam = self.camera
        self.tela.fill((0, 0, 0))
        area = cam.desenhar(self.tela, self.andar.imagem)
        if area:
            self.tela.set_clip(area)
        e = cam.escala
        for c in self.cameras.get(self.nome_andar, []):  # áreas das câmeras ligadas (Tiago)
            c.desenhar(self.tela, cam)
        for p in self.passagens:                        # quadro da sala secreta
            if p["andar"] != self.nome_andar:
                continue
            r = cam.aplicar(p["passagem"]["rect"])
            if p["fechadura"].aberta:                   # aberta: vira uma passagem escura no lugar do quadro
                pygame.draw.rect(self.tela, (18, 14, 12), r)
                pygame.draw.rect(self.tela, (120, 90, 50), r, max(1, round(2 * e)))
            elif p["fechadura"].descoberta and p["fechadura"].precisa_senha:
                pygame.draw.rect(self.tela, (255, 215, 80), r, max(1, round(3 * e)), border_radius=4)
        if self.andar.saida is not None and getattr(self.andar, "visual_saida", None) == "porta_lateral":
            desenhar_porta_saida(self.tela, cam.aplicar(self.andar.saida), e, self.tempo_menus,
                                 self.fonte_peq_negrito)        # (Jesen: a porta na parede da sala "Saída")
        for nome, rect, item in self.no_chao:           # itens à vista
            if nome == self.nome_andar:
                r = cam.aplicar(rect)
                img = icone_no_chao(item.dados, max(12, round(30 * e)))
                self.tela.blit(img, img.get_rect(center=r.center))
        if self.revistado:                              # esconderijos já revistados
            for (nome, i) in self.revistados:
                if nome == self.nome_andar:
                    r = cam.aplicar(self.andar.esconderijos[i]["rect"])
                    img = pygame.transform.scale(self.revistado, (round(self.revistado.get_width() * e),
                                                                  round(self.revistado.get_height() * e)))
                    self.tela.blit(img, img.get_rect(midbottom=(r.centerx, r.y + round(20 * e))))
        pessoas = [self.jogadora] + self.npcs.get(self.nome_andar, [])
        for p in sorted(pessoas, key=lambda q: q.rect.bottom):     # quem está mais embaixo fica na frente
            p.desenhar(self.tela, cam)
        cam.escurecer(self.tela, area)                   # salas vizinhas na penumbra (Madi)
        for npc in self.npcs.get(self.nome_andar, []):
            if npc.tempo_fala > 0:
                r = cam.aplicar(npc.rect)
                self.balao(npc.fala, r.centerx, r.top - round(58 * e), y_abaixo=r.bottom)
        alvo = cam.aplicar(self.jogadora.rect)
        alvo = pygame.Rect(alvo.centerx - round(22 * e), alvo.bottom - round(64 * e), round(44 * e), round(66 * e))
        if self.scanner:
            self.scanner.desenhar(self.tela, alvo)
        if self.fala_jogadora:
            self.balao(self.fala_jogadora[0], alvo.centerx, alvo.top - 10, y_abaixo=alvo.bottom)
        if self.fala_quadro:
            for p in self.passagens:
                if p["andar"] == self.nome_andar:
                    r = cam.aplicar(p["passagem"]["rect"])
                    self.balao(self.fala_quadro[0], r.centerx, r.top - 6, cor=(255, 225, 225), borda=(200, 30, 40),
                               y_abaixo=r.bottom)
        if self.depurar:
            desenhar_colisores(self.tela, cam, self.andar, self.fase.get("fase_jesen") or self.fase["numero"],
                               self.jogadora.rect, self.fonte_depurar)
            for npc in self.npcs.get(self.nome_andar, []):
                npc.desenhar_campo_visao(self.tela, cam)
        area_elevador = cam.aplicar(self.andar.elevador) if self.andar.elevador else None
        self.transicao.desenhar(self.tela, area_elevador)
        self.tela.set_clip(None)
        self.hud.desenhar(self.tela)
        # painéis da direita: (flagras da 3B) · relógio · bolsa
        y = 96
        if self.modo_flagras:
            painel_flagras(self.tela, self.fonte_peq_negrito, self.fonte_peq, self.flagras, LARGURA - 10, 10,
                           self.pisca_flagra, self.tempo_menus)
        painel_tempo(self.tela, self.fonte_peq_negrito, self.fonte_peq, self.cronometro, LARGURA - 10, y,
                     self.tempo_menus)
        painel_bolsa(self.tela, self.fonte_peq_negrito, self.fonte_peq, len(self.bolsa), LARGURA - 10, y + 54,
                     self.pisca_bolsa)
        desenhar_caderninho(self.tela, self.fechaduras(), self.fonte_peq, 12, ALTURA - 32, self.depurar)
        self.faixa_de_ajuda("ESPAÇO revistar · E/Q escada · E na porta do térreo: sair e entregar no correio da rua"
                            " · ESC pausa · I tarefas · M som")
        if self.imortal:
            self.texto("IMORTAL", LARGURA - 90, ALTURA - 24, (120, 255, 140))
        if self.estado == "perdeu":
            escuro = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
            escuro.fill((0, 0, 0, 150))
            self.tela.blit(escuro, (0, 0))
            if self.motivo_pega == "flagras":
                frase = f"{FLAGRAS_MAXIMO} flagras: os seguranças contaram tudo pro Jesen!"
            else:
                frase = FRASE_PEGA.get(str(self.fase["numero"]), "Ei! O que você está fazendo aqui?")
            img = self.fonte_grande.render(frase, True, (255, 230, 150))
            self.tela.blit(img, img.get_rect(center=(LARGURA // 2, ALTURA // 2)))
        if self.teclado:
            self.teclado.desenhar(self.tela, self.fase["cor_hud"])
        if self.estado == "autodestruicao":
            desenhar_alarme_autodestruicao(self.tela, self.tempo_auto, self.fonte_grande, self.fonte)

    # ================================================================== telas de resultado
    def desenhar_menus(self):
        if self.modo == "opcoes":
            self.opcoes.desenhar(self.tela, not self.sons.mudo, self.tela_cheia)
        elif self.modo == "creditos":
            self.creditos.desenhar(self.tela)
        else:
            self.telas[self.modo].desenhar(self.tela, dica=self.modo == "titulo")
            if self.modo == "fase_concluida":
                self.desenhar_placar()
            elif self.modo == "vitoria_esposa":
                self.desenhar_placar(pygame.Rect(876, 368, 333, 104), borda=(214, 170, 66, 255))
            elif self.modo == "missao_concluida":
                self.desenhar_placar_final()
            elif self.modo == "derrota" and self.motivo_derrota == "autodestruicao":
                desenhar_faixa_autodestruicao(self.tela, self.tempo_menus, self.fonte_titulo_derrota, self.fonte_grande)
            elif self.modo == "derrota" and self.motivo_derrota == "flagras":
                desenhar_faixa_autodestruicao(self.tela, self.tempo_menus, self.fonte_titulo_derrota, self.fonte_grande,
                                              titulo="DEDURADA!",
                                              subtitulo=f"{FLAGRAS_MAXIMO} seguranças contaram tudo pro Jesen.")
            elif self.modo == "derrota" and self.motivo_derrota in ("sem_provas", "poucas_provas", "tempo"):
                desenhar_faixa_autodestruicao(self.tela, self.tempo_menus, self.fonte_titulo_derrota, self.fonte_grande,
                                              titulo="MISSÃO FRACASSADA", subtitulo=self.frase_fracasso())

    def frase_fracasso(self):
        """Por que a mansão terminou sem estrela nenhuma (aparece na faixa da derrota)."""
        r = self.resultado
        if self.motivo_derrota == "sem_provas":
            return "Você saiu sem entregar nenhuma prova."
        if self.motivo_derrota == "poucas_provas":
            falta = H.itens_para_estrela(1, r["total"])
            return f"Só {r['achados']} de {r['total']} itens: precisa de {falta} para ganhar 1 estrela."
        return f"Demorou demais ({formatar_tempo(r['tempo'])}): o relógio tirou todas as estrelas."

    def desenhar_placar(self, caixa=None, borda=(214, 26, 34, 255)):
        """Na fase concluída: as estrelas, os itens e os pontos da mansão."""
        r = self.resultado
        caixa = caixa or pygame.Rect(873, 372, 326, 104)
        H.painel(self.tela, caixa, 215, borda=borda, raio=10)
        H.fileira_estrelas(self.tela, caixa.centerx, caixa.y + 28, r["estrelas"], r=16)
        img = self.fonte.render(f"{r['achados']}/{r['total']} itens  ·  {r['pontos']} pts  ·  {formatar_tempo(r['tempo'])}",
                                True, (255, 255, 255))
        self.tela.blit(img, img.get_rect(midtop=(caixa.centerx, caixa.y + 54)))
        if r.get("perdidas_tempo"):
            n = r["perdidas_tempo"]
            extra, cor = f"Demorou: -{n} {'estrela' if n == 1 else 'estrelas'} pelo tempo", (255, 170, 120)
        elif r.get("perdidos_bolsa"):
            n = r["perdidos_bolsa"]
            extra, cor = f"{n} {'item ficou' if n == 1 else 'itens ficaram'} na bolsa sem entregar", (255, 170, 120)
        elif r.get("liberou"):
            extra, cor = f"{r['liberou']} liberada!", (120, 255, 140)
        elif r.get("trancada"):
            abre = "abre" if ESTRELAS_PARA_LIBERAR == 1 else "abrem"
            extra, cor = f"{texto_estrelas(ESTRELAS_PARA_LIBERAR)} {abre} a {r['trancada']}", (255, 170, 160)
        elif r["estrelas"] > r["recorde"]:
            extra, cor = "Novo recorde!", (255, 215, 80)
        elif r["estrelas"] < 3:
            falta = H.itens_para_estrela(r["estrelas"] + 1, r["total"]) - r["achados"]
            extra, cor = f"Faltaram {falta} itens para a próxima estrela", (200, 200, 214)
        else:
            extra, cor = "Mansão limpa!", (255, 215, 80)
        img = self.fonte_peq.render(extra, True, cor)
        self.tela.blit(img, img.get_rect(midtop=(caixa.centerx, caixa.y + 80)))

    def desenhar_placar_final(self):
        """Na missão concluída: o total de estrelas das 3 mansões."""
        total = sum(self.melhores.values())
        maximo = 3 * sum(len(m["fases"]) for m in MANSOES.values())
        caixa = pygame.Rect(0, 0, 250, 72)
        caixa.topright = (868, 618)
        H.painel(self.tela, caixa, 215, borda=(255, 190, 40, 255), raio=10)
        img = self.fonte_peq.render("ESTRELAS NA RUA", True, (255, 215, 80))
        self.tela.blit(img, img.get_rect(midtop=(caixa.centerx, caixa.y + 10)))
        img = self.fonte_grande.render(f"{total} / {maximo}", True, (255, 255, 255))
        pos = img.get_rect(center=(caixa.centerx + 16, caixa.y + 47))
        H.estrela_hud(self.tela, pos.left - 22, pos.centery, 14, True)
        self.tela.blit(img, pos)

    # ================================================================== ajudantes de desenho
    def faixa_de_ajuda(self, msg):
        """Linha de ajuda no rodapé, com uma faixa escura atrás para dar para ler em cima do mapa."""
        img = self.fonte_peq.render(msg, True, (190, 195, 215))
        faixa = pygame.Surface((img.get_width() + 20, 22), pygame.SRCALPHA)
        faixa.fill((0, 0, 0, 150))
        self.tela.blit(faixa, (2, ALTURA - 27))
        self.tela.blit(img, (12, ALTURA - 24))

    def texto(self, msg, x, y, cor=(255, 255, 255), fonte=None):
        img = (fonte or self.fonte_peq).render(msg, True, cor)
        self.tela.blit(img, (x, y))

    def balao(self, texto, x, y, cor=(255, 255, 255), borda=(30, 30, 40), y_abaixo=None):
        """Balão de fala com a ponta em (x, y). Perto do topo da tela (onde fica o HUD),
        se y_abaixo for dado, o balão vai para baixo da pessoa, com a ponta para cima."""
        palavras, linhas, atual = texto.split(), [], ""
        for p in palavras:
            teste = (atual + " " + p).strip()
            if len(teste) > 30:
                linhas.append(atual)
                atual = p
            else:
                atual = teste
        linhas.append(atual)
        imgs = [self.fonte_peq.render(l, True, (20, 20, 30)) for l in linhas]
        caixa = pygame.Rect(0, 0, max(i.get_width() for i in imgs) + 16, sum(i.get_height() for i in imgs) + 12)
        caixa.midbottom = (x, y)
        embaixo = y_abaixo is not None and caixa.top < 60
        if embaixo:
            caixa.midtop = (x, y_abaixo + 12)
        caixa.clamp_ip(pygame.Rect(0, 0, LARGURA, ALTURA))
        if embaixo:
            ponta = [(x - 7, caixa.top + 1), (x + 7, caixa.top + 1), (x, caixa.top - 9)]
        else:
            ponta = [(x - 7, caixa.bottom - 1), (x + 7, caixa.bottom - 1), (x, caixa.bottom + 9)]
        if caixa.left + 10 < x < caixa.right - 10 and 0 <= ponta[2][1] <= ALTURA:
            pygame.draw.polygon(self.tela, cor, ponta)
            pygame.draw.lines(self.tela, borda, False, [ponta[0], ponta[2], ponta[1]], 2)
        pygame.draw.rect(self.tela, cor, caixa, border_radius=8)
        pygame.draw.rect(self.tela, borda, caixa, 2, border_radius=8)
        yy = caixa.y + 6
        for img in imgs:
            self.tela.blit(img, (caixa.x + 8, yy))
            yy += img.get_height()

    # ================================================================== teclas
    def tratar_eventos(self):
        try:
            eventos = pygame.event.get()
        except SystemError:                             # bug do pygame 2.6.1 com controles
            return
        for e in eventos:
            if e.type == pygame.QUIT:
                self.rodando = False
            elif self.modo == "selecao" and e.type in (pygame.KEYDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                if e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                    self.alternar_tela_cheia()
                else:
                    self.selecao.tratar_eventos([e])            # tela do Felipe
            elif e.type == pygame.KEYDOWN:
                if self.modo == "mansao" and self.teclado:     # digitando senha
                    self.tecla_no_teclado(e)
                elif self.modo == "mansao" and (self.scanner or self.estado == "autodestruicao"):
                    pass                                        # leitor facial / autodestruição: espera
                else:
                    self.tecla(e.key)
            elif e.type == pygame.MOUSEBUTTONDOWN and self.modo == "mansao" and self.teclado:
                self.mouse_no_teclado(e)
            elif e.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN) and self.modo in MENUS:
                self.acao_menu(self.telas[self.modo].mouse(e, self.tela))

    def tecla(self, k):
        if k == pygame.K_F11:
            self.alternar_tela_cheia()
            return
        if self.modo in MENUS:
            self.acao_menu(self.telas[self.modo].tecla(k))
            return
        if k in (pygame.K_ESCAPE, pygame.K_p) and self.modo in ("rua", "mansao"):
            self.pausar()
            return
        if k == pygame.K_m:
            self.hud.avisar("Som desligado" if self.sons.alternar_mudo() else "Som ligado")
            return
        if k == pygame.K_F2:                            # apresentação: entra na próxima mansão
            proxima = (self.indice_fase + 1) % len(FASES) if self.modo != "rua" else self.indice_fase
            porta = next(pid for pid, m in MANSOES.items() if proxima in m["fases"])
            self.comecar_fase(proxima, porta)
            self.sons.tocar("atalho")
            return
        if self.modo == "rua" and self.tempo_entregando > 0:
            return                                      # acabou de entregar: espera o placar
        if self.modo == "rua" and self.entrega_pendente:
            minha = MANSOES[self.porta_atual]["titulo"].replace("Mansão do ", "")
            p = self.porta_perto()
            if k == pygame.K_f:
                caixa = self.caixa_perto()
                if caixa == self.porta_atual:
                    self.entregar_na_rua()
                elif caixa:
                    self.sons.tocar("vazio")
                    self.hud.avisar(f"Essa caixa não é a sua! Use a caixa de correio do {minha}.", 3.0)
                else:
                    self.hud.avisar(f"Chegue perto da caixa de correio do {minha}.", 2.5)
            elif k == pygame.K_e and p and p["id"] == self.porta_atual:
                self.voltar_para_dentro()
            elif k in (pygame.K_e, pygame.K_TAB):
                self.sons.tocar("vazio")
                self.hud.avisar(f"Você está no meio da missão: volte pela porta (E) ou encerre no correio do "
                                f"{minha} ({TECLA_ENTREGA}).", 3.0)
            return
        if self.modo == "rua":
            if k == pygame.K_TAB:
                self.abrir_selecao("Mansões da rua", "Escolha para onde ir (as trancadas abrem com estrelas)",
                                   de_onde="rua")
                self.sons.tocar("clique")
            elif k == pygame.K_e:
                self.escolha_da_selecao = False
                p = self.porta_perto()
                if p and not self.liberada(p["id"]):
                    self.sons.tocar("vazio")
                    self.hud.avisar(self.aviso_trancada(p["id"]), 3.0)
                elif p:
                    self.entrar(p["id"])
        elif self.modo == "escolha":
            e = self.escolha
            if k in (pygame.K_LEFT, pygame.K_a):
                e["indice"] = (e["indice"] - 1) % len(e["fases"])
                self.sons.tocar("clique")
            elif k in (pygame.K_RIGHT, pygame.K_d):
                e["indice"] = (e["indice"] + 1) % len(e["fases"])
                self.sons.tocar("clique")
            elif pygame.K_1 <= k <= pygame.K_9 and k - pygame.K_1 < len(e["fases"]):
                self.comecar_fase(e["fases"][k - pygame.K_1], e["porta"])
            elif k in (pygame.K_RETURN, pygame.K_e, pygame.K_SPACE):
                self.comecar_fase(e["fases"][e["indice"]], e["porta"])
            elif k == pygame.K_ESCAPE:
                if getattr(self, "escolha_da_selecao", False):
                    self.abrir_selecao("Escolha a mansão", "Qual bilionário vai ser investigado hoje?",
                                       de_onde="titulo")
                else:
                    self.modo = "rua"
        elif self.modo == "mansao":
            if self.hud.intro_ativa and k != pygame.K_F3:
                self.hud.pular_intro()
                return
            if k == pygame.K_F1:
                self.depurar = not self.depurar
            elif k == pygame.K_F3:
                self.carregar_fase()
                self.sons.tocar("atalho")
            elif k == pygame.K_F4:
                self.imortal = not self.imortal
                self.hud.avisar("Modo imortal " + ("LIGADO" if self.imortal else "desligado"))
            elif k == pygame.K_i:
                self.hud.alternar_lista()
            elif k == pygame.K_SPACE and self.estado == "jogando" and self.cofre_trancado_perto() is not None:
                i = self.cofre_trancado_perto()
                nome = self.andar.esconderijos[i]["nome"]
                self.abrir_teclado(self.fechaduras_cofre[(self.nome_andar, i)], nome,
                                   "Cada cofre tem a sua senha: procure a pista deste")
            elif k == pygame.K_f and self.estado == "jogando":
                self.hud.avisar("A caixa de correio fica na rua: saia pela porta do térreo (E) e entregue lá.", 3.0)
            elif k == pygame.K_e and self.estado == "jogando":
                p = self.passagem_perto()
                if self.na_saida() and not self.transicao.ativa:
                    self.tentar_sair()
                elif p and not self.transicao.ativa:
                    self.usar_quadro(p)
                else:
                    self.usar_elevador(+1)
            elif k == pygame.K_q and self.estado == "jogando":
                self.usar_elevador(-1)

    # ================================================================== laço principal
    def atualizar(self, dt):
        self.tempo_menus += dt
        if self.modo == "selecao":
            self.selecao.atualizar(dt)
            self.sons.atualizar_trilha(dt, 0)
        elif self.modo in MENUS:
            for t in self.telas.values():
                if isinstance(t, TelaArte):
                    t.atualizar(dt)
            self.sons.atualizar_trilha(dt, 0)
        elif self.modo in ("rua", "escolha"):
            self.atualizar_rua(dt)
        elif self.modo == "mansao":
            self.atualizar_mansao(dt)

    def desenhar(self):
        if self.modo == "selecao":
            self.selecao.desenhar(self.tela)
        elif self.modo in MENUS:
            self.desenhar_menus()
        elif self.modo in ("rua", "escolha"):
            self.desenhar_rua()
        else:
            self.desenhar_mansao()
        pygame.display.flip()

    def rodar(self):
        while self.rodando:
            dt = min(self.relogio.tick(FPS) / 1000, 0.05)
            self.tratar_eventos()
            self.atualizar(dt)
            self.desenhar()
        pygame.quit()


if __name__ == "__main__":
    Jogo().rodar()
