# entregas.py
# Caixa de correio, bolsa, relógio da fase e flagras (parte do Gabriel).
#
#   Bolsa        o que ela pega fica guardado aqui até ser ENTREGUE na caixa de correio da rua
#   Cronometro   conta o tempo de jogo da mansão e diz quantas estrelas ela perde por demorar
#   desenhar_caixa_correio   a caixa de correio desenhada no mapa (bandeirinha levantada = tem entrega)
#   painel_bolsa / painel_tempo / painel_flagras   os painéis do HUD
#
# As regras (tempos, tecla, número de flagras) ficam em dados/dados_fases.py.

import math

import pygame

from dados.dados_fases import TEMPO_ESTRELAS, LIMITES_TEMPO, FLAGRAS_MAXIMO, TECLA_ENTREGA

BRANCO = (255, 255, 255)
CINZA = (160, 166, 186)
VERDE = (90, 220, 120)
AMARELO = (255, 205, 60)
LARANJA = (255, 150, 60)
VERMELHO = (230, 50, 56)
FUNDO = (14, 16, 26)


def formatar_tempo(segundos):
    """125.4 -> "02:05"."""
    segundos = max(0, int(segundos))
    return f"{segundos // 60:02d}:{segundos % 60:02d}"


class Bolsa:
    """Os itens que ela já pegou mas ainda não entregou."""

    def __init__(self):
        self.itens = []

    def guardar(self, item):
        self.itens.append(item)

    def esvaziar(self):
        """Tira tudo da bolsa (na hora da entrega) e devolve a lista."""
        entregues, self.itens = self.itens, []
        return entregues

    def __len__(self):
        return len(self.itens)


class Cronometro:
    """Relógio da mansão. Cada limite de tempo que ela passa custa 1 estrela (6, 8 e 10 minutos)."""

    def __init__(self, numero_fase):
        self.limites = sorted(TEMPO_ESTRELAS.get(str(numero_fase), LIMITES_TEMPO))
        self.tempo = 0.0

    def atualizar(self, dt):
        self.tempo += dt

    def penalidade(self):
        """Quantas estrelas ela perde pelo tempo: 0, 1, 2 ou 3 (quantos limites já passaram)."""
        return sum(1 for limite in self.limites if self.tempo > limite)

    def estrelas_finais(self, estrelas_dos_itens):
        return max(0, estrelas_dos_itens - self.penalidade())

    def proximo_limite(self):
        """O próximo tempo que, se passar, custa uma estrela (ou None se já passou de todos)."""
        return next((limite for limite in self.limites if self.tempo <= limite), None)


# ============================================================================ desenho
def _texto(tela, fonte, texto, cor, pos, largura_max):
    """Escreve o texto em pos (canto de cima à esquerda); se não couber, encolhe para caber."""
    img = fonte.render(texto, True, cor)
    if img.get_width() > largura_max:
        img = pygame.transform.smoothscale(img, (largura_max, img.get_height()))
    tela.blit(img, pos)


def _painel(tela, rect, alfa=205, borda=(90, 96, 120)):
    fundo = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(fundo, FUNDO + (alfa,), fundo.get_rect(), border_radius=10)
    tela.blit(fundo, rect.topleft)
    pygame.draw.rect(tela, borda, rect, 1, border_radius=10)


def desenhar_caixa_correio(tela, rect, bandeira=False, tempo=0.0, destaque=False):
    """Caixa de correio azul em cima de um poste. rect = área da caixa na tela."""
    w, h = max(rect.w, 18), max(rect.h, 18)
    base = pygame.Rect(0, 0, w, h)
    base.midbottom = rect.midbottom
    if destaque:                                          # brilho quando ela tem coisa para entregar
        brilho = pygame.Surface((w * 2, h * 2), pygame.SRCALPHA)
        alfa = int(70 + 60 * (math.sin(tempo * 5) + 1) / 2)
        pygame.draw.ellipse(brilho, (255, 215, 80, alfa), brilho.get_rect())
        tela.blit(brilho, brilho.get_rect(center=base.center))
    poste = pygame.Rect(0, 0, max(3, w // 7), int(h * 0.45))
    poste.midbottom = base.midbottom
    pygame.draw.rect(tela, (70, 58, 48), poste)
    caixa = pygame.Rect(0, 0, int(w * 0.9), int(h * 0.55))
    caixa.midbottom = (base.centerx, poste.top + 2)
    pygame.draw.rect(tela, (16, 20, 34), caixa.inflate(4, 4), border_radius=max(3, w // 4))
    pygame.draw.rect(tela, (40, 96, 200), caixa, border_radius=max(3, w // 4))
    pygame.draw.rect(tela, (110, 160, 240), (caixa.x + 3, caixa.y + 3, caixa.w - 6, max(2, caixa.h // 5)),
                     border_radius=2)
    abertura = pygame.Rect(0, 0, int(caixa.w * 0.5), max(2, caixa.h // 8))
    abertura.center = (caixa.centerx - caixa.w // 10, caixa.centery + caixa.h // 8)
    pygame.draw.rect(tela, (12, 16, 28), abertura, border_radius=2)
    haste_x = caixa.right - max(2, w // 10)
    if bandeira:                                          # bandeirinha levantada
        pygame.draw.line(tela, (40, 40, 40), (haste_x, caixa.centery), (haste_x, caixa.y - h // 3), 2)
        pygame.draw.polygon(tela, VERMELHO, [(haste_x, caixa.y - h // 3), (haste_x + w // 3, caixa.y - h // 4),
                                             (haste_x, caixa.y - h // 7)])
    else:                                                 # bandeirinha abaixada
        pygame.draw.line(tela, (40, 40, 40), (haste_x, caixa.centery), (haste_x + w // 4, caixa.centery), 2)
        pygame.draw.rect(tela, (150, 40, 44), (haste_x + w // 6, caixa.centery - 2, w // 7 + 2, 5))


def destacar_caixa_rua(tela, rect, tempo, fonte, texto):
    """Na rua, com a bolsa cheia: brilho na caixa de correio certa + seta pulando + 'F: ENTREGAR'.
    rect = a caixa de correio na tela."""
    alfa = int(90 + 70 * (math.sin(tempo * 5) + 1) / 2)
    brilho = pygame.Surface((rect.w + 60, rect.h + 40), pygame.SRCALPHA)
    pygame.draw.ellipse(brilho, (255, 215, 80, alfa // 2), brilho.get_rect())
    pygame.draw.ellipse(brilho, (255, 235, 150, alfa), brilho.get_rect(), 3)
    tela.blit(brilho, brilho.get_rect(center=rect.center))
    pulo = int(7 * math.sin(tempo * 6))
    ponta = (rect.centerx, rect.top - 10 + pulo)
    seta = [(ponta[0] - 13, ponta[1] - 16), (ponta[0] + 13, ponta[1] - 16), ponta]
    pygame.draw.polygon(tela, (0, 0, 0), [(x + 2, y + 3) for x, y in seta])
    pygame.draw.polygon(tela, AMARELO, seta)
    pygame.draw.rect(tela, AMARELO, (ponta[0] - 5, ponta[1] - 30, 10, 15))
    img = fonte.render(texto, True, (20, 16, 8))
    etiqueta = img.get_rect(midbottom=(ponta[0], ponta[1] - 34)).inflate(16, 8)
    pygame.draw.rect(tela, (0, 0, 0), etiqueta.move(2, 3), border_radius=8)
    pygame.draw.rect(tela, AMARELO, etiqueta, border_radius=8)
    tela.blit(img, img.get_rect(center=etiqueta.center))


def desenhar_porta_saida(tela, r, escala, tempo, fonte):
    """Porta de saída numa parede lateral (vista de cima) + placa verde 'SAÍDA' e tapete na frente.
    r = a porta na tela (o retângulo da parede onde ela fica)."""
    e = escala
    tapete = pygame.Rect(r.right, r.y + round(8 * e), round(26 * e), r.h - round(16 * e))
    pygame.draw.rect(tela, (90, 30, 30), tapete, border_radius=max(1, round(3 * e)))
    pygame.draw.rect(tela, (170, 120, 60), tapete.inflate(-round(6 * e), -round(6 * e)), max(1, round(e)),
                     border_radius=max(1, round(2 * e)))
    porta = r.inflate(0, -round(6 * e))
    pygame.draw.rect(tela, (20, 16, 14), porta.inflate(round(4 * e), round(4 * e)))           # batente
    pygame.draw.rect(tela, (40, 110, 60), porta)
    meio = porta.centery
    pygame.draw.line(tela, (20, 60, 34), (porta.x, meio), (porta.right - 1, meio), max(1, round(2 * e)))
    for y in (porta.y + porta.h // 4, porta.y + 3 * porta.h // 4):                             # maçanetas
        pygame.draw.circle(tela, (240, 200, 90), (porta.right - round(5 * e), y), max(2, round(3 * e)))
    # placa SAÍDA acesa (pisca de leve)
    img = fonte.render("SAÍDA", True, (230, 255, 230))
    placa = img.get_rect(midleft=(r.right + round(6 * e), r.y - round(14 * e))).inflate(26, 8)
    brilho = int(40 + 30 * (math.sin(tempo * 4) + 1) / 2)
    luz = pygame.Surface(placa.inflate(16, 16).size, pygame.SRCALPHA)
    pygame.draw.rect(luz, (80, 255, 120, brilho), luz.get_rect(), border_radius=10)
    tela.blit(luz, placa.inflate(16, 16))
    pygame.draw.rect(tela, (0, 0, 0), placa.move(2, 2), border_radius=5)
    pygame.draw.rect(tela, (24, 150, 64), placa, border_radius=5)
    pygame.draw.rect(tela, (200, 255, 210), placa, 2, border_radius=5)
    seta_x, seta_y = placa.x + 11, placa.centery
    pygame.draw.polygon(tela, (230, 255, 230), [(seta_x - 6, seta_y), (seta_x + 2, seta_y - 6), (seta_x + 2, seta_y + 6)])
    tela.blit(img, img.get_rect(midleft=(placa.x + 20, placa.centery + 1)))


def painel_bolsa(tela, fonte, fonte_peq, quantidade, x, y, pisca=0.0):
    """Painel 'BOLSA: N itens · F na caixa de correio'. (x, y) = canto de cima à direita."""
    caixa = pygame.Rect(0, 0, 266, 46)
    caixa.topright = (x, y)
    cor_borda = AMARELO if quantidade else (90, 96, 120)
    if pisca > 0:
        cor_borda = BRANCO
    _painel(tela, caixa, borda=cor_borda)
    # desenho da bolsa
    corpo = pygame.Rect(caixa.x + 12, caixa.y + 16, 22, 18)
    pygame.draw.arc(tela, (200, 150, 90), (corpo.x + 4, corpo.y - 9, 14, 16), 0, math.pi, 3)
    pygame.draw.rect(tela, (170, 110, 60), corpo, border_radius=4)
    pygame.draw.rect(tela, (230, 170, 100), (corpo.x + 2, corpo.y + 2, corpo.w - 4, 4), border_radius=2)
    texto = f"BOLSA: {quantidade} {'item' if quantidade == 1 else 'itens'}"
    _texto(tela, fonte, texto, BRANCO if quantidade else CINZA, (caixa.x + 44, caixa.y + 6), caixa.w - 54)
    sub = f"Entregue no correio da rua ({TECLA_ENTREGA})" if quantidade else "Revistar: segure ESPAÇO"
    _texto(tela, fonte_peq, sub, AMARELO if quantidade else CINZA, (caixa.x + 44, caixa.y + 26), caixa.w - 54)
    return caixa


def painel_entregues(tela, fonte, fonte_peq, achados, total, estrelas, x, y):
    """Na rua: 'ENTREGUES 4/10' + as estrelas que ela teria se encerrasse agora. (x, y) = canto de cima à direita."""
    from hud import estrela_hud                         # (o desenho de estrela do HUD do Josiel)
    caixa = pygame.Rect(0, 0, 266, 46)
    caixa.topright = (x, y)
    _painel(tela, caixa, borda=AMARELO if achados else (90, 96, 120))
    _texto(tela, fonte, f"ENTREGUES: {achados}/{total}", BRANCO, (caixa.x + 12, caixa.y + 6), 170)
    _texto(tela, fonte_peq, f"Encerrar agora: {estrelas} {'estrela' if estrelas == 1 else 'estrelas'}",
           AMARELO if estrelas else CINZA, (caixa.x + 12, caixa.y + 26), 180)
    for k in range(3):
        estrela_hud(tela, caixa.right - 62 + k * 22, caixa.centery, 9, k < estrelas)
    return caixa


def painel_tempo(tela, fonte, fonte_peq, cronometro, x, y, relogio=0.0):
    """Painel do relógio. (x, y) = canto de cima à direita."""
    caixa = pygame.Rect(0, 0, 266, 46)
    caixa.topright = (x, y)
    pen = cronometro.penalidade()
    cor = (VERDE, AMARELO, LARANJA, VERMELHO)[min(pen, 3)]
    limite = cronometro.proximo_limite()
    alerta = limite is not None and limite - cronometro.tempo < 30          # faltam menos de 30 s
    borda = cor if not alerta or int(relogio * 3) % 2 == 0 else BRANCO
    _painel(tela, caixa, borda=borda)
    # relogiozinho
    centro = (caixa.x + 23, caixa.centery)
    pygame.draw.circle(tela, cor, centro, 12, 2)
    ang = -math.pi / 2 + 2 * math.pi * (cronometro.tempo % 60) / 60
    pygame.draw.line(tela, BRANCO, centro, (centro[0] + 8 * math.cos(ang), centro[1] + 8 * math.sin(ang)), 2)
    pygame.draw.line(tela, BRANCO, centro, (centro[0], centro[1] - 6), 2)
    _texto(tela, fonte, "TEMPO " + formatar_tempo(cronometro.tempo), BRANCO, (caixa.x + 44, caixa.y + 6), caixa.w - 54)
    if limite is None:
        sub = f"Demorou demais: -{pen} estrelas"
    elif pen == 0:
        sub = "Sem perder estrela até " + formatar_tempo(limite)
    else:
        sub = f"-{pen} {'estrela' if pen == 1 else 'estrelas'} · outra às " + formatar_tempo(limite)
    _texto(tela, fonte_peq, sub, cor, (caixa.x + 44, caixa.y + 26), caixa.w - 54)
    return caixa


def painel_flagras(tela, fonte, fonte_peq, flagras, x, y, pisca=0.0, relogio=0.0):
    """Fase 3B: no lugar da barra de desconfiança. (x, y) = canto de cima à direita."""
    caixa = pygame.Rect(0, 0, 266, 54)
    caixa.topright = (x, y)
    perigo = flagras >= FLAGRAS_MAXIMO - 1
    borda = VERMELHO if (pisca > 0 or (perigo and int(relogio * 3) % 2 == 0)) else (90, 96, 120)
    _painel(tela, caixa, borda=borda)
    tela.blit(fonte_peq.render("FLAGRAS (contam pro Jesen)", True, BRANCO), (caixa.x + 12, caixa.y + 7))
    contagem = fonte_peq.render(f"{flagras}/{FLAGRAS_MAXIMO}", True, VERMELHO if flagras else CINZA)
    tela.blit(contagem, contagem.get_rect(topright=(caixa.right - 10, caixa.y + 7)))
    for i in range(FLAGRAS_MAXIMO):                       # um olho para cada flagra
        cx = caixa.x + 26 + i * 48
        cy = caixa.y + 36
        aceso = i < flagras
        cor = VERMELHO if aceso else (70, 74, 92)
        pygame.draw.ellipse(tela, cor, (cx - 15, cy - 8, 30, 16), 0 if aceso else 2)
        pygame.draw.circle(tela, BRANCO if aceso else (70, 74, 92), (cx, cy), 4)
    if perigo and int(relogio * 3) % 2 == 0:
        img = fonte.render("MAIS UM E ELES CONTAM!", True, VERMELHO)
        tela.blit(img, img.get_rect(midtop=(caixa.centerx, caixa.bottom + 4)))
    return caixa
