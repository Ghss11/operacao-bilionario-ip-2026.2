
import pygame


class CameraSala:

    def __init__(self, largura_tela, altura_tela, largura_mapa, altura_mapa,
                 salas, suavidade=8, limites=None):
        self.largura_tela = largura_tela
        self.altura_tela = altura_tela
        self.visao_total = False
        self.mapa = pygame.Rect(0, 0, largura_mapa, altura_mapa)
        self.salas = salas
        self.limites = limites or {}      # {nome_da_sala: pygame.Rect}
        self.suavidade = suavidade
        self.sala_atual = None
        self.nome_atual = None
        self.primeira = True
        self._centro = (0, 0)
        self.penumbra = 200
        self.lx, self.ly = 0.0, 0.0
        self.lw, self.lh = float(largura_mapa), float(altura_mapa)
        self._sombra = None
        self.vx, self.vy = 0.0, 0.0
        self.vw, self.vh = float(largura_mapa), float(altura_mapa)

    def _sala_da(self, alvo):
        for nome, rect in self.salas:
            if rect.collidepoint(alvo.center):
                return nome, rect
        return None, None

    def _limite_atual(self):
        if self.visao_total:
            return self.mapa
        return self.limites.get(self.nome_atual, self.mapa)

    def _enquadrar(self, sala):
        lim = self.limites.get(self.nome_atual)
        proporcao = self.largura_tela / self.altura_tela

        if lim is not None:
            # maior janela 4:3 que cabe inteira dentro do limite
            if lim.w / lim.h > proporcao:
                h = float(lim.h)
                w = h * proporcao
            else:
                w = float(lim.w)
                h = w / proporcao

            # acompanha a jogadora, sem sair do limite
            cx, cy = self._centro
            x = max(lim.x, min(cx - w / 2, lim.right - w))
            y = max(lim.y, min(cy - h / 2, lim.bottom - h))
            return x, y, w, h

        # salas normais: comportamento de sempre
        w, h = float(sala.w), float(sala.h)
        if w / h < proporcao:
            w = h * proporcao
        else:
            h = w / proporcao
        f = min(1.0, self.mapa.w / w, self.mapa.h / h)
        w *= f
        h *= f
        x = sala.centerx - w / 2
        y = sala.centery - h / 2
        x = max(self.mapa.x, min(x, self.mapa.right - w))
        y = max(self.mapa.y, min(y, self.mapa.bottom - h))
        return x, y, w, h

    def seguir(self, alvo, dt=1 / 60):
        self._centro = alvo.center
        nome, sala = self._sala_da(alvo)
        if sala is not None:
            self.nome_atual = nome
            self.sala_atual = self.limites.get(nome, sala)

        if self.visao_total or self.sala_atual is None:
            m = self.mapa
            dx, dy, dw, dh = m.x, m.y, m.w, m.h
            luz = m
        else:
            dx, dy, dw, dh = self._enquadrar(self.sala_atual)
            luz = self.sala_atual

        if self.primeira:
            self.vx, self.vy, self.vw, self.vh = dx, dy, dw, dh
            self.lx, self.ly, self.lw, self.lh = luz.x, luz.y, luz.w, luz.h
            self.primeira = False
            return
        f = min(1.0, self.suavidade * dt)
        self.vx += (dx - self.vx) * f
        self.vy += (dy - self.vy) * f
        self.vw += (dw - self.vw) * f
        self.vh += (dh - self.vh) * f
        self.lx += (luz.x - self.lx) * f
        self.ly += (luz.y - self.ly) * f
        self.lw += (luz.w - self.lw) * f
        self.lh += (luz.h - self.lh) * f

    @property
    def escala(self):
        return min(self.largura_tela / self.vw, self.altura_tela / self.vh)

    def escurecer(self, tela, area):
        if not area or self.penumbra <= 0:
            return
        if self._sombra is None or self._sombra.get_size() != tela.get_size():
            self._sombra = pygame.Surface(tela.get_size(), pygame.SRCALPHA)
        self._sombra.fill((0, 0, 0, self.penumbra))

        luz = self.aplicar(pygame.Rect(round(self.lx), round(self.ly),
                                       round(self.lw), round(self.lh))).clip(area)
        faixas = (
            pygame.Rect(area.x, area.y, area.w, luz.y - area.y),
            pygame.Rect(area.x, luz.bottom, area.w, area.bottom - luz.bottom),
            pygame.Rect(area.x, luz.y, luz.x - area.x, luz.h),
            pygame.Rect(luz.right, luz.y, area.right - luz.right, luz.h),
        )
        for r in faixas:
            if r.w > 0 and r.h > 0:
                tela.blit(self._sombra, r.topleft, area=pygame.Rect(0, 0, r.w, r.h))

    def _margem(self):
        e = self.escala
        return ((self.largura_tela - self.vw * e) / 2,
                (self.altura_tela - self.vh * e) / 2)

    def aplicar(self, rect):
        e = self.escala
        ox, oy = self._margem()
        return pygame.Rect(round((rect.x - self.vx) * e + ox),
                           round((rect.y - self.vy) * e + oy),
                           max(1, round(rect.w * e)),
                           max(1, round(rect.h * e)))

    def desenhar(self, tela, imagem):
        corte = pygame.Rect(round(self.vx), round(self.vy),
                            round(self.vw), round(self.vh)).clip(self._limite_atual())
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

    
    