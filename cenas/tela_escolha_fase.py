# cenas/tela_escolha_fase.py
# Tela de ESCOLHA DE FASE: mostra as imagens das mansões para a jogadora escolher a próxima.
#
#   terminou a fase 1  ->  aparecem a mansão 1 e a 2   (rejogar a 1 ou avançar para a 2)
#   terminou a fase 2  ->  aparecem as 3 mansões       (escolher qualquer uma)
#   terminou a fase 3  ->  aparecem as 3 mansões       (rejogar qualquer uma)
#
# Como chamar (por exemplo, na tela de resultado da fase, quando a jogadora aperta ENTER):
#
#   from cenas.tela_escolha_fase import TelaEscolhaFase
#   self.jogo.trocar_cena(TelaEscolhaFase(
#       self.jogo,
#       fase_concluida=1,                  # 1, 2 ou 3: a fase que ela acabou de passar
#       estrelas={0: 3, 1: 2},             # (opcional) se omitir, lê as estrelas salvas em recordes.json
#       ao_escolher=self.iniciar_fase,     # função que recebe o ÍNDICE da mansão (0, 1 ou 2)
#   ))
#
# As estrelas de cada mansão vêm do arquivo recordes.json (veja recordes.py); a cena da fase só
# precisa chamar recordes.registrar(indice, estrelas) quando a fase termina.
#
# O índice é a posição em FASES (dados/dados_fases.py): 0 = Braian, 1 = Marcos, 2 = Jesen.
# Teclas: setas ou A/D escolhem · ENTER ou ESPAÇO confirma · mouse: passar e clicar · ESC volta ao menu.
# As imagens ficam em assets/imagens/mansoes/ (geradas por ferramentas/gerar_mansoes.py).
#
# No jogo completo (teste.py) ela aparece depois de "Próxima Fase" e com TAB na rua. Extras usados lá:
#   mostrar_todas=True   mostra as 3 mansões (as que ainda não abriram aparecem com cadeado)
#   bloqueadas={2: "..."} índice da mansão -> texto de por que está trancada
#   titulo / subtitulo   textos do topo · ao_voltar: função chamada no ESC · fundo: função que pinta o fundo
#   largura / altura     tamanho da janela (o jogo completo usa 1280 x 720)

import math
import os

import pygame

import config
import recordes
from cenas.cena import Cena
from dados.dados_fases import FASES

PASTA_IMAGENS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "imagens", "mansoes")

# Uma entrada por mansão: índice da fase em FASES e nome do arquivo da imagem.
MANSOES = [
    {"fase": 0, "imagem": "coinbaixa.png"},
    {"fase": 1, "imagem": "mita.png"},
    {"fase": 2, "imagem": "nvidro.png"},
]

# Tamanho e posição dos cartões
LARGURA_CARTAO = 280
ALTURA_CARTAO = 372
ESPACO = 30                 # espaço entre os cartões
TOPO_CARTAO = 150
MARGEM_IMAGEM = 10
TAM_IMAGEM = (LARGURA_CARTAO - 2 * MARGEM_IMAGEM, 226)

COR_CARTAO = (34, 40, 72)
COR_TEXTO_SUAVE = (170, 176, 205)
COR_ESTRELA = (255, 205, 60)
COR_ESTRELA_VAZIA = (70, 76, 110)


def desenhar_estrela(tela, centro, raio, cor):
    """Estrela de 5 pontas (polígono de 10 vértices alternando raio externo e interno)."""
    pontos = []
    for i in range(10):
        angulo = -math.pi / 2 + i * math.pi / 5
        r = raio if i % 2 == 0 else raio * 0.45
        pontos.append((centro[0] + r * math.cos(angulo), centro[1] + r * math.sin(angulo)))
    pygame.draw.polygon(tela, cor, pontos)


def desenhar_cadeado(tela, cx, cy, t=1.0):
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


class TelaEscolhaFase(Cena):
    def __init__(self, jogo, fase_concluida=1, estrelas=None, ao_escolher=None, sons=None,
                 mostrar_todas=False, bloqueadas=None, titulo=None, subtitulo=None, ao_voltar=None,
                 fundo=None, largura=config.LARGURA, altura=config.ALTURA, teclas_extras=None, rodape=None):
        super().__init__(jogo)
        self.teclas_extras = teclas_extras or {}      # tecla -> função (ex.: R = ir para a rua)
        self.rodape = rodape
        self.largura, self.altura = largura, altura
        self.bloqueadas = bloqueadas or {}
        self.titulo, self.subtitulo = titulo, subtitulo
        self.ao_voltar = ao_voltar
        self.fundo = fundo
        self.fase_concluida = max(1, min(fase_concluida, len(MANSOES)))
        # Sem 'estrelas' passadas, lê o melhor resultado de cada fase do arquivo recordes.json.
        self.estrelas = estrelas if estrelas is not None else recordes.carregar()
        self.ao_escolher = ao_escolher
        self.sons = sons

        # Quantas mansões aparecem: a concluída + a próxima (no mínimo 2, no máximo 3).
        self.quantidade = len(MANSOES) if mostrar_todas else min(self.fase_concluida + 1, len(MANSOES))
        # Já começa em cima da mansão nova; se ela passou de tudo (ou se a nova está trancada), na primeira.
        self.selecionada = self.fase_concluida if self.fase_concluida < self.quantidade else 0
        if self.selecionada in self.bloqueadas:
            self.selecionada = 0

        self.fonte_titulo = pygame.font.Font(None, 56)
        self.fonte_sub = pygame.font.Font(None, 30)
        self.fonte_empresa = pygame.font.Font(None, 34)
        self.fonte_nome = pygame.font.Font(None, 26)
        self.fonte_tag = pygame.font.Font(None, 22)
        self.fonte_dica = pygame.font.Font(None, 24)
        self.fonte_trava = pygame.font.Font(None, 21)

        self.imagens = [self._carregar_imagem(m) for m in MANSOES[:self.quantidade]]
        self.cartoes = self._calcular_cartoes()
        self.elevacao = [0.0] * self.quantidade     # quanto cada cartão está "levantado" (animação)
        self.tempo = 0.0
        self.aviso = ""
        self.tempo_aviso = 0.0

    # ---------- preparação ----------

    def _carregar_imagem(self, mansao):
        """Carrega a imagem da mansão; se o arquivo não existir, desenha um bloco colorido no lugar."""
        caminho = os.path.join(PASTA_IMAGENS, mansao["imagem"])
        try:
            img = pygame.image.load(caminho).convert_alpha()
            if img.get_size() != TAM_IMAGEM:
                img = pygame.transform.smoothscale(img, TAM_IMAGEM)
            return img
        except (pygame.error, FileNotFoundError):
            img = pygame.Surface(TAM_IMAGEM, pygame.SRCALPHA)
            pygame.draw.rect(img, FASES[mansao["fase"]]["cor_hud"], img.get_rect(), border_radius=14)
            return img

    def _calcular_cartoes(self):
        """Retângulos dos cartões, centralizados na janela (2 ou 3 cartões)."""
        total = self.quantidade * LARGURA_CARTAO + (self.quantidade - 1) * ESPACO
        x = (self.largura - total) // 2
        return [pygame.Rect(x + i * (LARGURA_CARTAO + ESPACO), TOPO_CARTAO, LARGURA_CARTAO, ALTURA_CARTAO)
                for i in range(self.quantidade)]

    # ---------- ações ----------

    def _tocar(self, nome):
        if self.sons:
            self.sons.tocar(nome)

    def _mover(self, passo):
        self.selecionada = (self.selecionada + passo) % self.quantidade
        self._tocar("clique")

    def _confirmar(self):
        indice_fase = MANSOES[self.selecionada]["fase"]
        if self.selecionada in self.bloqueadas:          # mansão ainda trancada
            self._tocar("vazio")
            self.aviso = self.bloqueadas[self.selecionada]
            self.tempo_aviso = 3.0
            return
        self._tocar("clique")
        if self.ao_escolher:
            self.ao_escolher(indice_fase)
        else:
            # Ainda não há cena da fase ligada: só mostra um aviso (útil para testar a tela).
            nome = FASES[indice_fase]["titulo"]
            self.aviso = f"Você escolheu: {nome} (a cena da fase ainda não está ligada aqui)"
            self.tempo_aviso = 3.0

    def _cartao_sob_o_mouse(self, posicao):
        for i, rect in enumerate(self.cartoes):
            if rect.collidepoint(posicao):
                return i
        return None

    # ---------- loop da cena ----------

    def tratar_eventos(self, eventos):
        for evento in eventos:
            if evento.type == pygame.KEYDOWN:
                if evento.key in (pygame.K_LEFT, pygame.K_a):
                    self._mover(-1)
                elif evento.key in (pygame.K_RIGHT, pygame.K_d):
                    self._mover(1)
                elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    self._confirmar()
                elif evento.key in self.teclas_extras:
                    self.teclas_extras[evento.key]()
                elif evento.key == pygame.K_ESCAPE:
                    if self.ao_voltar:
                        self.ao_voltar()
                    else:
                        self.jogo.ir_para_menu()
            elif evento.type == pygame.MOUSEMOTION:
                i = self._cartao_sob_o_mouse(evento.pos)
                if i is not None and i != self.selecionada:
                    self.selecionada = i
                    self._tocar("clique")
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                i = self._cartao_sob_o_mouse(evento.pos)
                if i is not None:
                    self.selecionada = i
                    self._confirmar()

    def atualizar(self, dt):
        self.tempo += dt
        # Cada cartão sobe até 10 px se estiver selecionado e desce se não estiver (suave).
        for i in range(self.quantidade):
            alvo = 10.0 if i == self.selecionada else 0.0
            self.elevacao[i] += (alvo - self.elevacao[i]) * min(1.0, dt * 14)
        if self.tempo_aviso > 0:
            self.tempo_aviso -= dt

    # ---------- desenho ----------

    def _texto(self, tela, texto, fonte, cor, centro):
        img = fonte.render(texto, True, cor)
        tela.blit(img, img.get_rect(center=centro))

    def _tag(self, tela, texto, cor_fundo, cor_texto, canto):
        """Etiqueta arredondada (REJOGAR / PRÓXIMA) no canto da imagem."""
        img = self.fonte_tag.render(texto, True, cor_texto)
        rect = img.get_rect(topleft=canto).inflate(16, 8)
        pygame.draw.rect(tela, cor_fundo, rect, border_radius=8)
        tela.blit(img, img.get_rect(center=rect.center))

    def _desenhar_cartao(self, tela, i):
        mansao = MANSOES[i]
        fase = FASES[mansao["fase"]]
        cor = fase["cor_hud"]
        selecionado = (i == self.selecionada)

        rect = self.cartoes[i].move(0, -round(self.elevacao[i]))
        pygame.draw.rect(tela, COR_CARTAO, rect, border_radius=18)

        # imagem da mansão
        rect_img = pygame.Rect(rect.x + MARGEM_IMAGEM, rect.y + MARGEM_IMAGEM, *TAM_IMAGEM)
        tela.blit(self.imagens[i], rect_img)

        trancada = i in self.bloqueadas
        if trancada:                                   # imagem escurecida + cadeado + o que falta
            veu = pygame.Surface(TAM_IMAGEM, pygame.SRCALPHA)
            veu.fill((8, 10, 22, 175))
            tela.blit(veu, rect_img)
            desenhar_cadeado(tela, rect_img.centerx, rect_img.centery - 4, 2.2)

        # etiqueta: a mansão nova é "PRÓXIMA"; as que ela já passou são "REJOGAR"
        eh_nova = (mansao["fase"] == self.fase_concluida)
        if trancada:
            self._tag(tela, "TRANCADA", (150, 24, 30), config.BRANCO, (rect_img.x + 8, rect_img.y + 8))
        elif eh_nova:
            self._tag(tela, "PRÓXIMA", config.DOURADO, config.PRETO, (rect_img.x + 8, rect_img.y + 8))
        else:
            self._tag(tela, "REJOGAR", (60, 66, 100), config.BRANCO, (rect_img.x + 8, rect_img.y + 8))

        # textos
        meio = rect.centerx
        self._texto(tela, fase["empresa"], self.fonte_empresa, cor, (meio, rect.y + 258))
        self._texto(tela, fase["titulo"], self.fonte_nome, config.BRANCO, (meio, rect.y + 286))

        # estrelas conquistadas: acesas = ganhas, apagadas = faltam; embaixo, o número por extenso
        jogada = mansao["fase"] in self.estrelas
        ganhas = self.estrelas.get(mansao["fase"], 0)
        for k in range(3):
            centro = (meio + (k - 1) * 34, rect.y + 320)
            desenhar_estrela(tela, centro, 13, COR_ESTRELA if k < ganhas else COR_ESTRELA_VAZIA)
        if trancada:
            texto = self.bloqueadas[i]
            cor_texto = (255, 150, 150)
            img = self.fonte_trava.render(texto, True, cor_texto)
            if img.get_width() > rect.w - 16:
                img = pygame.transform.smoothscale(img, (rect.w - 16, img.get_height()))
            tela.blit(img, img.get_rect(center=(meio, rect.y + 350)))
            texto = None
        elif jogada:
            texto = f"{ganhas} de 3 estrelas"
            cor_texto = COR_ESTRELA if ganhas > 0 else COR_TEXTO_SUAVE
        else:
            texto, cor_texto = "ainda não jogada", COR_TEXTO_SUAVE
        if texto:
            self._texto(tela, texto, self.fonte_tag, cor_texto, (meio, rect.y + 350))

        # borda colorida e brilho no cartão selecionado; os outros ficam um pouco escurecidos
        if selecionado:
            pulso = 3 + round(1.5 * math.sin(self.tempo * 5))
            pygame.draw.rect(tela, cor, rect.inflate(pulso * 2, pulso * 2), width=4, border_radius=22)
        else:
            sombra = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.rect(sombra, (0, 0, 0, 90), sombra.get_rect(), border_radius=18)
            tela.blit(sombra, rect)

    def desenhar(self, tela):
        if self.fundo:
            self.fundo(tela)
        else:
            tela.fill(config.AZUL_ESCURO)

        # título e subtítulo mudam conforme a fase que ela acabou de passar
        meio = self.largura // 2
        self._texto(tela, self.titulo or f"Fase {self.fase_concluida} concluída!", self.fonte_titulo,
                    config.DOURADO, (meio, 60))
        if self.subtitulo:
            sub = self.subtitulo
        elif self.fase_concluida >= len(MANSOES):
            sub = "Escolha uma mansão para jogar de novo"
        elif self.fase_concluida == 1:
            sub = "Jogar de novo a primeira mansão ou avançar para a segunda?"
        else:
            sub = "Escolha em qual mansão você vai jogar"
        self._texto(tela, sub, self.fonte_sub, config.BRANCO, (meio, 105))

        for i in range(self.quantidade):
            self._desenhar_cartao(tela, i)

        if self.tempo_aviso > 0:
            self._texto(tela, self.aviso, self.fonte_dica, config.DOURADO, (meio, self.altura - 64))
        voltar = "voltar" if self.ao_voltar else "menu"
        rodape = self.rodape or f"A/D ou setas: escolher     ENTER: confirmar     ESC: {voltar}"
        self._texto(tela, rodape, self.fonte_dica, COR_TEXTO_SUAVE, (meio, self.altura - 30))
