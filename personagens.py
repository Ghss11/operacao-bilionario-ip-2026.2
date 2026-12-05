import math
import os
import random
from enum import Enum

import pygame

PASTA_SPRITES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sprites")
TAMANHO_QUADRO = 64
QUADROS_POR_LINHA = 9
QUADROS_DE_ANDAR = 8
LINHA_INICIAL_FOLHA_COMPLETA = 8
QUADROS_POR_SEGUNDO = 10

TAMANHO_HITBOX = (22, 14)
AJUSTE_PES = 4

VELOCIDADE_JOGADORA = 170
VELOCIDADE_NPC_PADRAO = 60
FATOR_DIAGONAL = 0.7071

DURACAO_FALA = 3.5
ESPERA_FALA_MIN = 2
ESPERA_FALA_MAX = 5


class Direcao(Enum):
    CIMA = 0
    ESQUERDA = 1
    BAIXO = 2
    DIREITA = 3


class Acao(Enum):
    PARADO = 0
    ANDANDO = 1


class FolhaSprites:

    def __init__(self, nome_arquivo, cor_reserva=(235, 80, 170)):
        self.quadros = {}
        self.bolinha = None

        caminho = os.path.join(PASTA_SPRITES, nome_arquivo + ".png") if nome_arquivo else None
        if caminho and os.path.exists(caminho):
            self._recortar(pygame.image.load(caminho).convert_alpha())
        else:
            if nome_arquivo:
                print("Sprite não encontrado (vou usar uma bolinha):", nome_arquivo)
            self.bolinha = self._criar_bolinha(cor_reserva)

    def _recortar(self, folha):
        altura = folha.get_height()
        primeira_linha = 0 if altura <= 4 * TAMANHO_QUADRO else LINHA_INICIAL_FOLHA_COMPLETA

        for direcao in Direcao:
            linha = primeira_linha + direcao.value
            self.quadros[direcao] = [
                folha.subsurface(pygame.Rect(coluna * TAMANHO_QUADRO, linha * TAMANHO_QUADRO,
                                             TAMANHO_QUADRO, TAMANHO_QUADRO))
                for coluna in range(QUADROS_POR_LINHA)
            ]

    @staticmethod
    def _criar_bolinha(cor):
        bolinha = pygame.Surface((34, 34), pygame.SRCALPHA)
        pygame.draw.circle(bolinha, cor, (17, 17), 16)
        pygame.draw.circle(bolinha, (255, 255, 255), (17, 17), 16, 3)
        return bolinha

    def imagem(self, direcao, quadro):
        if self.bolinha is not None:
            return self.bolinha
        return self.quadros[direcao][quadro]


class Personagem:

    def __init__(self, x, y, folha):
        self.rect = pygame.Rect((0, 0), TAMANHO_HITBOX)
        self.rect.center = (int(x), int(y))

        self.folha = folha
        self.direcao = Direcao.BAIXO
        self.acao = Acao.PARADO
        self.tempo_animacao = 0.0

    def atualizar_animacao(self, dt, dx, dy):
        self._virar(dx, dy)

        if dx or dy:
            self.acao = Acao.ANDANDO
            self.tempo_animacao += dt
        else:
            self.acao = Acao.PARADO
            self.tempo_animacao = 0.0

    def _virar(self, dx, dy):
        if abs(dx) > abs(dy):
            self.direcao = Direcao.DIREITA if dx > 0 else Direcao.ESQUERDA
        elif dy != 0:
            self.direcao = Direcao.BAIXO if dy > 0 else Direcao.CIMA

    @property
    def quadro(self):
        if self.acao == Acao.PARADO:
            return 0
        return 1 + int(self.tempo_animacao * QUADROS_POR_SEGUNDO) % QUADROS_DE_ANDAR

    def desenhar(self, tela, camera):
        imagem = self.folha.imagem(self.direcao, self.quadro)
        escala = camera.escala
        pes = camera.aplicar(self.rect)

        tamanho = (round(imagem.get_width() * escala), round(imagem.get_height() * escala))
        imagem = pygame.transform.scale(imagem, tamanho)

        posicao = imagem.get_rect(midbottom=(pes.centerx, pes.bottom + round(AJUSTE_PES * escala)))
        tela.blit(imagem, posicao)


class Jogadora(Personagem):

    def mover(self, dt, teclas, paredes):
        dx, dy = self._ler_teclado(teclas)
        self.atualizar_animacao(dt, dx, dy)

        passo = VELOCIDADE_JOGADORA * dt * (FATOR_DIAGONAL if dx and dy else 1)

        self._andar_x(round(dx * passo), paredes)
        self._andar_y(round(dy * passo), paredes)

    @staticmethod
    def _ler_teclado(teclas):
        direita = teclas[pygame.K_d] or teclas[pygame.K_RIGHT]
        esquerda = teclas[pygame.K_a] or teclas[pygame.K_LEFT]
        baixo = teclas[pygame.K_s] or teclas[pygame.K_DOWN]
        cima = teclas[pygame.K_w] or teclas[pygame.K_UP]
        return int(direita) - int(esquerda), int(baixo) - int(cima)

    def _andar_x(self, deslocamento, paredes):
        self.rect.x += deslocamento
        for parede in paredes:
            if self.rect.colliderect(parede):
                if deslocamento > 0:
                    self.rect.right = parede.left
                elif deslocamento < 0:
                    self.rect.left = parede.right

    def _andar_y(self, deslocamento, paredes):
        self.rect.y += deslocamento
        for parede in paredes:
            if self.rect.colliderect(parede):
                if deslocamento > 0:
                    self.rect.bottom = parede.top
                elif deslocamento < 0:
                    self.rect.top = parede.bottom


class NPC(Personagem):

    def __init__(self, quem, pontos, folha, velocidade=VELOCIDADE_NPC_PADRAO):
        super().__init__(pontos[0][0], pontos[0][1], folha)
        self.quem = quem
        self.pontos = pontos
        self.velocidade = velocidade

        self.x, self.y = float(pontos[0][0]), float(pontos[0][1])

        self.rota_fechada = len(pontos) > 2 and pontos[0] == pontos[-1]
        self.alvo = 1 if len(pontos) > 1 else 0
        self.sentido = 1

        self.fala = ""
        self.tempo_fala = 0.0
        self.espera_fala = random.uniform(ESPERA_FALA_MIN, ESPERA_FALA_MAX)

    def atualizar(self, dt):
        alvo_x, alvo_y = self.pontos[self.alvo]
        vx, vy = alvo_x - self.x, alvo_y - self.y
        distancia = math.hypot(vx, vy)
        passo = self.velocidade * dt

        if distancia <= passo:
            self.x, self.y = alvo_x, alvo_y
            self._escolher_proximo_alvo()
        else:
            self.x += vx / distancia * passo
            self.y += vy / distancia * passo

        self.atualizar_animacao(dt, vx, vy)
        self.rect.center = (round(self.x), round(self.y))

        if self.tempo_fala > 0:
            self.tempo_fala -= dt

    def _escolher_proximo_alvo(self):
        if len(self.pontos) < 2:
            return

        if self.rota_fechada:
            self.alvo = (self.alvo + 1) % len(self.pontos)
            return

        if not 0 <= self.alvo + self.sentido < len(self.pontos):
            self.sentido *= -1
        self.alvo += self.sentido

    @property
    def falando(self):
        return self.tempo_fala > 0

    def falar(self, texto):
        self.fala = texto
        self.tempo_fala = DURACAO_FALA
