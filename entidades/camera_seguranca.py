import pygame
from dados.dados_fases import (
    DESCONFIANCA,
    FATOR_TEMPO_CAMERA_DESLIGADA,
    TEMPO_VASCULHAR_PADRAO,
)


class CameraSeguranca:
    """Câmera de vigilância com ciclo liga/desliga proporcional ao tempo de vasculhar."""

    def __init__(self, dados_camera, esconderijos=None):
        self.rect = dados_camera["rect"]
        self.posicao = dados_camera["posicao"]
        self.tempo_ligada = float(dados_camera.get("intervalo", 3.0))

        tempo_busca_ref = self._calcular_tempo_busca_referencia(esconderijos or [])
        self.tempo_desligada = tempo_busca_ref * FATOR_TEMPO_CAMERA_DESLIGADA
        self.ciclo = self.tempo_ligada + self.tempo_desligada

        # Deslocamento inicial para as câmeras da sala não piscarem todas juntas
        px, py = self.posicao
        self.tempo_acumulado = ((px * 7 + py * 3) % 100) / 100.0 * self.ciclo
        self.ligada = True

    def _calcular_tempo_busca_referencia(self, esconderijos):
        tempos = [
            float(e.get("tempo_busca", TEMPO_VASCULHAR_PADRAO))
            for e in esconderijos
            if self.rect.colliderect(e["rect"].inflate(24, 24))
        ]
        return max(tempos) if tempos else TEMPO_VASCULHAR_PADRAO

    def atualizar(self, dt):
        self.tempo_acumulado = (self.tempo_acumulado + dt) % self.ciclo
        self.ligada = self.tempo_acumulado < self.tempo_ligada

    def detectar(self, rect_jogadora, vasculhando):
        """Só detecta quando estiver ligada, a jogadora estiver vasculhando e dentro da área."""
        if not self.ligada or not vasculhando:
            return False
        return self.rect.colliderect(rect_jogadora)

    def taxa_desconfianca(self):
        return DESCONFIANCA.get("camera", 18)

    def desenhar(self, tela, camera_sala):
        if not self.ligada:
            return
        area_tela = camera_sala.aplicar(self.rect)
        superficie = pygame.Surface(area_tela.size, pygame.SRCALPHA)
        superficie.fill((255, 40, 40, 38))
        tela.blit(superficie, area_tela.topleft)

        lente = camera_sala.aplicar(
            pygame.Rect(self.posicao[0], self.posicao[1], 1, 1)
        ).topleft
        raio = max(3, round(6 * camera_sala.escala))
        pygame.draw.circle(tela, (255, 40, 40), lente, raio)