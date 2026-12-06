
import pygame


class CameraSala:


    def __init__(self, largura_tela, altura_tela, largura_mapa, altura_mapa,
                 salas, suavidade=8):
        self.largura_tela = largura_tela
        self.altura_tela = altura_tela
        self.visao_total = False    
        self.mapa = pygame.Rect(0, 0, largura_mapa, altura_mapa)
        self.salas = salas                    
        self.suavidade = suavidade              
        self.sala_atual = None
        self.primeira = True
        self.vx, self.vy = 0.0, 0.0             
        self.vw, self.vh = float(largura_mapa), float(altura_mapa)

    def _sala_da(self, alvo):
        for nome, rect in self.salas:
            if rect.collidepoint(alvo.center):
                return rect
        return None

    def seguir(self, alvo, dt=1 / 60):
        sala = self._sala_da(alvo)
        if sala is not None:
            self.sala_atual = sala 
                        
        if self.visao_total:
            destino = self.mapa
        else:
            destino = self.sala_atual or self.mapa

        if self.primeira:                       
            self.vx, self.vy, self.vw, self.vh = destino.x, destino.y, destino.w, destino.h
            self.primeira = False
            return
        f = min(1.0, self.suavidade * dt)
        self.vx += (destino.x - self.vx) * f
        self.vy += (destino.y - self.vy) * f
        self.vw += (destino.w - self.vw) * f
        self.vh += (destino.h - self.vh) * f

    @property
    def escala(self):
        return min(self.largura_tela / self.vw, self.altura_tela / self.vh)

    def _margem(self):
        e = self.escala
        return ((self.largura_tela - self.vw * e) / 2, (self.altura_tela - self.vh * e) / 2)

    def aplicar(self, rect):
        e = self.escala
        ox, oy = self._margem()
        return pygame.Rect(round((rect.x - self.vx) * e + ox), round((rect.y - self.vy) * e + oy),
            max(1, round(rect.w * e)), max(1, round(rect.h * e)))

    def desenhar(self, tela, imagem):
        corte = pygame.Rect(round(self.vx), round(self.vy), round(self.vw), round(self.vh)).clip(self.mapa)
        if corte.w <= 0 or corte.h <= 0:
            return None
        destino = self.aplicar(corte)
        pedaco = pygame.transform.scale(imagem.subsurface(corte), destino.size)
        tela.blit(pedaco, destino.topleft)
        return destino




class Camera:
    def __init__(self, largura_tela, altura_tela, largura_mapa, altura_mapa):
        self.x = 0
        self.y = 0
        self.largura_tela = largura_tela
        self.altura_tela = altura_tela
        self.largura_mapa = largura_mapa
        self.altura_mapa = altura_mapa

    def seguir(self, alvo):
        self.x = alvo.centerx - self.largura_tela // 2
        self.y = alvo.centery - self.altura_tela // 2

        self.x = max(0, min(self.x, self.largura_mapa - self.largura_tela))
        self.y = max(0, min(self.y, self.altura_mapa - self.altura_tela))

    def aplicar(self, rect):
        return rect.move(-self.x, -self.y)

    
    