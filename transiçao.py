import pygame


class Transicao:
    def __init__(self, largura, altura, duracao=0.5, espera=0.15):
        self.largura = largura
        self.altura = altura
        self.duracao = duracao      
        self.espera = espera        
        self.estado = None         
        self.tempo = 0.0
        self.tipo = "escada"
        self.escuro = pygame.Surface((largura, altura))
        self.escuro.fill((0, 0, 0))

    @property
    def ativa(self):
        return self.estado is not None

    def iniciar(self, tipo):
        """tipo: 'porta' (elevador) ou 'escada' (fade preto)."""
        if self.ativa:
            return
        self.tipo = tipo
        self.estado = "fechando"
        self.tempo = 0.0

    def atualizar(self, dt):
        """Avança a animação. Devolve True no instante em que a tela fecha por completo."""
        if not self.ativa:
            return False
        self.tempo += dt
        if self.estado == "fechando" and self.tempo >= self.duracao:
            self.estado = "espera"
            self.tempo = 0.0
            return True                      
        if self.estado == "espera" and self.tempo >= self.espera:
            self.estado = "abrindo"
            self.tempo = 0.0
        elif self.estado == "abrindo" and self.tempo >= self.duracao:
            self.estado = None
        return False

    def _fechamento(self):
        """0 = tudo aberto/claro, 1 = tudo fechado/escuro."""
        if self.estado == "fechando":
            return min(1.0, self.tempo / self.duracao)
        if self.estado == "espera":
            return 1.0
        if self.estado == "abrindo":
            return 1.0 - min(1.0, self.tempo / self.duracao)
        return 0.0

    def desenhar(self, tela, area=None):
        p = self._fechamento()
        if p <= 0:
            return
        if self.tipo == "porta":
            if area is None:                
                return
            meia = int(area.width / 2 * p)   
            esquerda = pygame.Rect(area.left, area.top, meia, area.height)
            direita = pygame.Rect(area.right - meia, area.top, meia, area.height)
            for folha in (esquerda, direita):
                pygame.draw.rect(tela, (150, 152, 160), folha)        
                pygame.draw.rect(tela, (90, 92, 100), folha, 2)       
            if meia > 6:                                              
                pygame.draw.line(tela, (200, 202, 210), (esquerda.right - 5, area.top + 3),
                                    (esquerda.right - 5, area.bottom - 3), 2)
                pygame.draw.line(tela, (200, 202, 210), (direita.left + 5, area.top + 3),
                                    (direita.left + 5, area.bottom - 3), 2)
        else:
            self.escuro.set_alpha(int(255 * p))
            tela.blit(self.escuro, (0, 0))