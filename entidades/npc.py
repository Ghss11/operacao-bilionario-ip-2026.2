import math
import random
import pygame
from dados.dados_fases import ALCANCE_VISAO, DESCONFIANCA, FALAS, VELOCIDADE_NPC


class NPC:
    """Classe base para guardas, familiares e robôs que seguem rotas de patrulha."""

    def __init__(self, quem, pontos, animacao=None, visao_360=False):
        self.quem = quem
        self.pontos = list(pontos)
        self.anim = animacao
        self.visao_360 = visao_360

        self.rect = pygame.Rect(0, 0, 22, 14)
        self.x = float(self.pontos[0][0])
        self.y = float(self.pontos[0][1])
        self.rect.center = (round(self.x), round(self.y))

        self.fechada = len(self.pontos) > 2 and self.pontos[0] == self.pontos[-1]
        self.alvo = 1 if len(self.pontos) > 1 else 0
        self.sentido = 1
        self.velocidade = VELOCIDADE_NPC.get(quem, 60)
        self.alcance_visao = ALCANCE_VISAO.get(quem, 200)

        # Vetor unitário da direção frontal do NPC (usado no cone de 180°)
        self.frente = (0.0, 1.0)
        self.direcao = "baixo"
        self.quadro = 0
        self.tempo_anim = 0.0

        self.fala = ""
        self.tempo_fala = 0.0
        self.espera_fala = random.uniform(2.0, 5.0)
        self._atualizar_orientacao_inicial()

    def _atualizar_orientacao_inicial(self):
        if len(self.pontos) > 1:
            vx = self.pontos[1][0] - self.pontos[0][0]
            vy = self.pontos[1][1] - self.pontos[0][1]
            dist = math.hypot(vx, vy)
            if dist > 0:
                self.frente = (vx / dist, vy / dist)
                self._definir_direcao_sprite(vx, vy)

    def _definir_direcao_sprite(self, dx, dy):
        if abs(dx) > abs(dy):
            self.direcao = "direita" if dx > 0 else "esquerda"
        elif dy != 0:
            self.direcao = "baixo" if dy > 0 else "cima"

    def _animar(self, dt, dx, dy):
        if dx != 0 or dy != 0:
            dist = math.hypot(dx, dy)
            if dist > 0:
                self.frente = (dx / dist, dy / dist)
            self._definir_direcao_sprite(dx, dy)
            self.tempo_anim += dt
            self.quadro = 1 + int(self.tempo_anim * 10) % 8
        else:
            self.tempo_anim = 0.0
            self.quadro = 0

    def atualizar(self, dt):
        if len(self.pontos) >= 2:
            tx, ty = self.pontos[self.alvo]
            vx, vy = tx - self.x, ty - self.y
            dist = math.hypot(vx, vy)
            passo = self.velocidade * dt

            if dist <= passo:
                self.x, self.y = float(tx), float(ty)
                self._proximo_alvo()
                self._animar(dt, vx, vy)
            else:
                self.x += (vx / dist) * passo
                self.y += (vy / dist) * passo
                self._animar(dt, vx, vy)

            self.rect.center = (round(self.x), round(self.y))

        if self.tempo_fala > 0:
            self.tempo_fala -= dt

    def _proximo_alvo(self):
        if len(self.pontos) < 2:
            return
        if self.fechada:
            self.alvo = (self.alvo + 1) % len(self.pontos)
            return
        if not 0 <= self.alvo + self.sentido < len(self.pontos):
            self.sentido *= -1
        self.alvo += self.sentido

    def _no_campo_de_visao(self, ponto_alvo):
        dx = ponto_alvo[0] - self.rect.centerx
        dy = ponto_alvo[1] - self.rect.centery
        dist = math.hypot(dx, dy)
        if dist >= self.alcance_visao:
            return False
        if self.visao_360 or dist == 0:
            return True
        # Produto escalar >= 0 garante exatamente o semicírculo frontal de 180°
        return (dx * self.frente[0] + dy * self.frente[1]) >= 0

    def detectar(self, rect_jogadora, vasculhando, sala_jogadora=None, sala_npc=None):
        """Avalia visão (180° frontal ou 360° no robô) e só acusa detecção se estiver vasculhando."""
        mesma_sala = (sala_jogadora == sala_npc) or (
            math.dist(self.rect.center, rect_jogadora.center) < 90
        )
        if not mesma_sala:
            return False
        return vasculhando and self._no_campo_de_visao(rect_jogadora.center)

    def taxa_desconfianca(self):
        return DESCONFIANCA.get(self.quem, 24)

    def falar(self, texto):
        self.fala = texto
        self.tempo_fala = 3.5

    def atualizar_fala_ambiente(self, dt, rect_jogadora, npcs_fase):
        dist = math.dist(self.rect.center, rect_jogadora.center)
        if dist < 320:
            self.espera_fala -= dt
            if self.espera_fala <= 0 and self.tempo_fala <= 0:
                chave = npcs_fase.get(self.quem) if self.quem == "marido" else self.quem
                lista = FALAS.get(chave, FALAS["seguranca"])
                self.falar(random.choice(lista))
                self.espera_fala = random.uniform(6.0, 10.0)

    def desenhar(self, tela, camera_sala):
        if self.anim is not None:
            img = self.anim.imagem(self.direcao, self.quadro)
            pos_mapa = img.get_rect(midbottom=(self.rect.centerx, self.rect.bottom + 4))
            destino = camera_sala.aplicar(pos_mapa)
            tela.blit(pygame.transform.scale(img, destino.size), destino.topleft)
        else:
            destino = camera_sala.aplicar(self.rect.inflate(10, 18))
            cor = (120, 130, 145) if self.visao_360 else (235, 175, 45)
            pygame.draw.ellipse(tela, cor, destino)

    def desenhar_campo_visao(self, tela, camera_sala):
        """Desenha o raio/semicírculo de 180° (ou 360° no robô) no modo depuração (F1)."""
        centro_tela = camera_sala.aplicar(
            pygame.Rect(self.rect.centerx, self.rect.centery, 1, 1)
        ).topleft
        raio = max(8, round(self.alcance_visao * camera_sala.escala))
        sup = pygame.Surface((raio * 2, raio * 2), pygame.SRCALPHA)

        if self.visao_360:
            pygame.draw.circle(sup, (255, 200, 60, 45), (raio, raio), raio)
        else:
            ang_central = math.atan2(self.frente[1], self.frente[0])
            pontos = [(raio, raio)]
            for passo in range(-90, 95, 10):
                ang = ang_central + math.radians(passo)
                pontos.append((raio + math.cos(ang) * raio, raio + math.sin(ang) * raio))
            pygame.draw.polygon(sup, (255, 140, 40, 50), pontos)

        tela.blit(sup, (centro_tela[0] - raio, centro_tela[1] - raio))


class Seguranca(NPC):
    """Guarda com visão estritamente frontal de 180°."""

    def __init__(self, pontos, animacao=None):
        super().__init__("seguranca", pontos, animacao=animacao, visao_360=False)


class Marido(NPC):
    """Dono da mansão (ou esposa na Fase 3A) com visão frontal de 180°."""

    def __init__(self, quem, pontos, animacao=None):
        super().__init__(quem, pontos, animacao=animacao, visao_360=False)


class RoboAspirador(NPC):
    """Robô aspirador: único NPC que mantém sensor omnidirecional de 360°."""

    def __init__(self, pontos, animacao=None):
        super().__init__("robo", pontos, animacao=animacao, visao_360=True)


def criar_npc(quem, pontos, animacao=None):
    """Fábrica POO que instancia a subclasse correta a partir da patrulha do .tmj."""
    if quem == "robo":
        return RoboAspirador(pontos, animacao=animacao)
    if quem == "seguranca":
        return Seguranca(pontos, animacao=animacao)
    return Marido(quem, pontos, animacao=animacao)