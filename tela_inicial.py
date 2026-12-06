# tela_inicial.py
# A TELA INICIAL da Operação Bilionário: a arte de fundo + o menu Jogar / Opções / Créditos / Sair.
#   - setas ↑ ↓ (ou W S) escolhem, ENTER / E / ESPAÇO confirmam, e o mouse também funciona
#   - o botão escolhido acende em vermelho, com as setinhas brancas balançando dos lados
#   - Opções: som e tela cheia · Créditos: a equipe (lista CREDITOS em dados/dados_fases.py)
#
# Uso (o jogar.py já faz isso):
#     menu = TelaInicial()
#     acao = menu.tecla(k)          # ou menu.mouse(evento)  ->  "jogar", "opcoes", "creditos", "sair" ou None
#     menu.atualizar(dt); menu.desenhar(tela)
#
# A arte sai do ferramentas/preparar_tela_inicial.py (fundo sem as setas + as letras de cada botão).

import math
import os

import pygame

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "imagens")

# (id, texto, retângulo do botão na tela de 1280 x 720)
BOTOES = [
    ("jogar", "Jogar", (92, 365, 224, 57)),
    ("opcoes", "Opções", (92, 437, 224, 52)),
    ("creditos", "Créditos", (92, 506, 224, 53)),
    ("sair", "Sair", (92, 576, 224, 52)),
]
VERMELHO = (214, 26, 34)
VERMELHO_CLARO = (255, 70, 70)
VERMELHO_ESCURO = (120, 10, 16)
FUNDO_BOTAO = (22, 18, 24)
BRANCO = (250, 250, 250)


def _carregar(nome):
    caminho = os.path.join(PASTA, nome)
    if not os.path.exists(caminho):
        return None
    img = pygame.image.load(caminho)
    return img.convert_alpha() if pygame.display.get_surface() else img


def _cantos(tela, r, cor):
    """Os enfeites em pixel art nos quatro cantos do botão (iguais aos da arte)."""
    p = 3                                                    # tamanho do "pixel"
    for (cx, cy, sx, sy) in ((r.left + 5, r.top + 5, 1, 1), (r.right - 6, r.top + 5, -1, 1),
                             (r.left + 5, r.bottom - 6, 1, -1), (r.right - 6, r.bottom - 6, -1, -1)):
        for (dx, dy) in ((0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (0, 2), (0, 3), (2, 2)):
            x = cx + sx * dx * p - (p - 1 if sx < 0 else 0)
            y = cy + sy * dy * p - (p - 1 if sy < 0 else 0)
            pygame.draw.rect(tela, cor, (x, y, p, p))


def _seta(tela, x, y, direcao, tam=15):
    """Setinha branca em pixel art (direcao +1 aponta para a direita, -1 para a esquerda)."""
    p = 3
    for linha in range(-tam // p, tam // p + 1):
        comprimento = tam // p - abs(linha) + 1
        for c in range(comprimento):
            px = x + direcao * c * p - (p if direcao < 0 else 0)
            pygame.draw.rect(tela, (0, 0, 0), (px + 2, y + linha * p + 2, p, p))     # sombra
    for linha in range(-tam // p, tam // p + 1):
        comprimento = tam // p - abs(linha) + 1
        for c in range(comprimento):
            px = x + direcao * c * p - (p if direcao < 0 else 0)
            pygame.draw.rect(tela, BRANCO, (px, y + linha * p, p, p))


class TelaInicial:
    def __init__(self):
        self.fundo = _carregar("tela_inicial.png")
        self.letras = {bid: _carregar(f"menu_{bid}.png") for bid, _, _ in BOTOES}
        self.fonte = pygame.font.Font(None, 40)
        self.fonte_peq = pygame.font.Font(None, 22)
        self.escolhido = 0
        self.tempo = 0.0
        self.brilho = 0.0                                    # piscada rápida ao confirmar
        self._fundo_cache = None

    # ------------------------------------------------------------------ geometria
    def _escala(self, tela):
        w, h = tela.get_size()
        return w / 1280, h / 720

    def retangulo(self, tela, i):
        ex, ey = self._escala(tela)
        x, y, w, h = BOTOES[i][2]
        return pygame.Rect(round(x * ex), round(y * ey), round(w * ex), round(h * ey))

    # ------------------------------------------------------------------ entrada
    def tecla(self, k):
        if k in (pygame.K_UP, pygame.K_w):
            self.escolhido = (self.escolhido - 1) % len(BOTOES)
            return "mover"
        if k in (pygame.K_DOWN, pygame.K_s):
            self.escolhido = (self.escolhido + 1) % len(BOTOES)
            return "mover"
        if k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_e, pygame.K_SPACE):
            self.brilho = 1.0
            return BOTOES[self.escolhido][0]
        if k == pygame.K_ESCAPE:
            return "sair"
        return None

    def mouse(self, evento, tela):
        if evento.type not in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            return None
        for i in range(len(BOTOES)):
            if self.retangulo(tela, i).inflate(30, 6).collidepoint(evento.pos):
                mudou = i != self.escolhido
                self.escolhido = i
                if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                    self.brilho = 1.0
                    return BOTOES[i][0]
                return "mover" if mudou else None
        return None

    def atualizar(self, dt):
        self.tempo += dt
        self.brilho = max(0.0, self.brilho - dt * 4)

    # ------------------------------------------------------------------ desenho
    def desenhar_fundo(self, tela, escurecer=0):
        if self.fundo is None:
            tela.fill((8, 10, 18))
            titulo = self.fonte.render("OPERAÇÃO BILIONÁRIO", True, (230, 190, 70))
            tela.blit(titulo, titulo.get_rect(center=(tela.get_width() // 2, 120)))
        else:
            if self._fundo_cache is None or self._fundo_cache.get_size() != tela.get_size():
                self._fundo_cache = pygame.transform.smoothscale(self.fundo, tela.get_size()) \
                    if self.fundo.get_size() != tela.get_size() else self.fundo
            tela.blit(self._fundo_cache, (0, 0))
        if escurecer:
            veu = pygame.Surface(tela.get_size(), pygame.SRCALPHA)
            veu.fill((0, 0, 0, escurecer))
            tela.blit(veu, (0, 0))

    def desenhar_botao(self, tela, i, ativo):
        bid, texto, _ = BOTOES[i]
        r = self.retangulo(tela, i)
        if ativo:
            pulso = 0.5 + 0.5 * math.sin(self.tempo * 4)
            cor = tuple(min(255, int(c + 25 * pulso + 60 * self.brilho)) for c in VERMELHO)
            pygame.draw.rect(tela, (0, 0, 0), r.move(0, 4))                         # sombra
            pygame.draw.rect(tela, cor, r)
            pygame.draw.rect(tela, VERMELHO_ESCURO, r, 3)
            pygame.draw.rect(tela, VERMELHO_CLARO, r.inflate(-8, -8), 2)
            _cantos(tela, r, (255, 150, 150))
        else:
            pygame.draw.rect(tela, (0, 0, 0), r.move(0, 3))
            pygame.draw.rect(tela, FUNDO_BOTAO, r)
            pygame.draw.rect(tela, VERMELHO, r, 3)
            _cantos(tela, r, VERMELHO)
        letras = self.letras.get(bid)
        if letras is None:
            letras = self.fonte.render(texto, True, BRANCO)
        if ativo:
            sombra = letras.copy()
            sombra.fill((90, 0, 0, 255), special_flags=pygame.BLEND_RGBA_MULT)
            tela.blit(sombra, sombra.get_rect(center=(r.centerx + 2, r.centery + 3)))
        tela.blit(letras, letras.get_rect(center=r.center))
        if ativo:                                                                    # setinhas balançando
            d = int(4 * math.sin(self.tempo * 6))
            _seta(tela, r.left - 20 + d, r.centery, +1)
            _seta(tela, r.right + 20 - d, r.centery, -1)

    def desenhar(self, tela):
        self.desenhar_fundo(tela)
        for i in range(len(BOTOES)):
            self.desenhar_botao(tela, i, i == self.escolhido)
        dica = self.fonte_peq.render("↑ ↓ escolher  ·  ENTER confirmar  ·  ou use o mouse", True, (215, 215, 225))
        pos = dica.get_rect(midbottom=(tela.get_width() // 2, tela.get_height() - 10))
        fundo = pos.inflate(18, 8)
        veu = pygame.Surface(fundo.size, pygame.SRCALPHA)
        veu.fill((0, 0, 0, 140))
        tela.blit(veu, fundo)
        tela.blit(dica, pos)


class TelaOpcoes:
    """Opções: som ligado/desligado, tela cheia e voltar."""
    ITENS = ["som", "tela_cheia", "voltar"]

    def __init__(self, menu):
        self.menu = menu
        self.escolhido = 0
        self.fonte = pygame.font.Font(None, 54)
        self.fonte_media = pygame.font.Font(None, 36)
        self.fonte_peq = pygame.font.Font(None, 22)
        self.rects = []

    def tecla(self, k):
        if k in (pygame.K_UP, pygame.K_w):
            self.escolhido = (self.escolhido - 1) % len(self.ITENS)
            return "mover"
        if k in (pygame.K_DOWN, pygame.K_s):
            self.escolhido = (self.escolhido + 1) % len(self.ITENS)
            return "mover"
        if k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_e, pygame.K_SPACE,
                 pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d):
            return self.ITENS[self.escolhido]
        if k == pygame.K_ESCAPE:
            return "voltar"
        return None

    def mouse(self, evento, tela):
        if evento.type not in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            return None
        for i, r in enumerate(self.rects):
            if r.collidepoint(evento.pos):
                mudou = i != self.escolhido
                self.escolhido = i
                if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                    return self.ITENS[i]
                return "mover" if mudou else None
        return None

    def desenhar(self, tela, som_ligado, tela_cheia):
        self.menu.desenhar_fundo(tela, escurecer=170)
        w, h = tela.get_size()
        caixa = pygame.Rect(0, 0, 560, 380)
        caixa.center = (w // 2, h // 2)
        _painel_vermelho(tela, caixa)
        titulo = self.fonte.render("OPÇÕES", True, BRANCO)
        tela.blit(titulo, titulo.get_rect(midtop=(caixa.centerx, caixa.y + 26)))
        valores = {"som": ("Som", "LIGADO" if som_ligado else "DESLIGADO"),
                   "tela_cheia": ("Tela cheia", "SIM" if tela_cheia else "NÃO"),
                   "voltar": ("Voltar", None)}
        self.rects = []
        for i, item in enumerate(self.ITENS):
            r = pygame.Rect(0, 0, 420, 58)
            r.midtop = (caixa.centerx, caixa.y + 100 + i * 78)
            self.rects.append(r)
            ativo = i == self.escolhido
            pygame.draw.rect(tela, VERMELHO if ativo else FUNDO_BOTAO, r)
            pygame.draw.rect(tela, VERMELHO_CLARO if ativo else VERMELHO, r, 3)
            _cantos(tela, r, (255, 150, 150) if ativo else VERMELHO)
            nome, valor = valores[item]
            if valor is None:
                img = self.fonte_media.render(nome, True, BRANCO)
                tela.blit(img, img.get_rect(center=r.center))
            else:
                img = self.fonte_media.render(nome, True, BRANCO)
                tela.blit(img, img.get_rect(midleft=(r.x + 26, r.centery)))
                cor = (140, 255, 150) if valor in ("LIGADO", "SIM") else (255, 200, 200)
                img = self.fonte_media.render(valor, True, cor)
                tela.blit(img, img.get_rect(midright=(r.right - 26, r.centery)))
            if ativo:
                d = int(4 * math.sin(self.menu.tempo * 6))
                _seta(tela, r.left - 20 + d, r.centery, +1)
                _seta(tela, r.right + 20 - d, r.centery, -1)
        dica = self.fonte_peq.render("ENTER muda  ·  ESC volta", True, (190, 190, 205))
        tela.blit(dica, dica.get_rect(midbottom=(caixa.centerx, caixa.bottom - 14)))


class TelaCreditos:
    """Créditos: a equipe e os recursos usados."""

    def __init__(self, menu, equipe, extras):
        self.menu = menu
        self.equipe = equipe
        self.extras = extras
        self.fonte = pygame.font.Font(None, 54)
        self.fonte_nome = pygame.font.Font(None, 34)
        self.fonte_papel = pygame.font.Font(None, 24)
        self.fonte_peq = pygame.font.Font(None, 20)

    def tecla(self, k):
        if k in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_e, pygame.K_SPACE):
            return "voltar"
        return None

    def mouse(self, evento, tela):
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            return "voltar"
        return None

    def desenhar(self, tela):
        self.menu.desenhar_fundo(tela, escurecer=180)
        w, h = tela.get_size()
        caixa = pygame.Rect(0, 0, 760, 30 + 118 + 74 * ((len(self.equipe) + 1) // 2) + 40 + 22 * len(self.extras) + 30)
        caixa.center = (w // 2, h // 2)
        _painel_vermelho(tela, caixa)
        titulo = self.fonte.render("CRÉDITOS", True, BRANCO)
        tela.blit(titulo, titulo.get_rect(midtop=(caixa.centerx, caixa.y + 24)))
        sub = self.fonte_papel.render("Operação Bilionário · Introdução à Programação 2026.2", True, (255, 170, 170))
        tela.blit(sub, sub.get_rect(midtop=(caixa.centerx, caixa.y + 72)))
        colunas = 2
        larg = (caixa.width - 80) // colunas
        for i, (nome, papel) in enumerate(self.equipe):
            cx = caixa.x + 40 + (i % colunas) * larg + larg // 2
            y = caixa.y + 118 + (i // colunas) * 74
            img = self.fonte_nome.render(nome, True, BRANCO)
            tela.blit(img, img.get_rect(midtop=(cx, y)))
            img = self.fonte_papel.render(papel, True, (200, 200, 214))
            tela.blit(img, img.get_rect(midtop=(cx, y + 30)))
        y = caixa.bottom - 40 - 22 * len(self.extras)
        pygame.draw.line(tela, VERMELHO, (caixa.x + 60, y - 14), (caixa.right - 60, y - 14), 2)
        for linha in self.extras:
            img = self.fonte_peq.render(linha, True, (170, 172, 190))
            tela.blit(img, img.get_rect(midtop=(caixa.centerx, y)))
            y += 22
        dica = self.fonte_peq.render("ENTER ou ESC para voltar", True, (190, 190, 205))
        tela.blit(dica, dica.get_rect(midbottom=(caixa.centerx, caixa.bottom - 10)))


def _painel_vermelho(tela, caixa):
    veu = pygame.Surface(caixa.size, pygame.SRCALPHA)
    veu.fill((14, 10, 16, 235))
    tela.blit(veu, caixa)
    pygame.draw.rect(tela, VERMELHO, caixa, 4)
    pygame.draw.rect(tela, VERMELHO_ESCURO, caixa.inflate(-12, -12), 2)
    _cantos(tela, caixa.inflate(-6, -6), VERMELHO)
