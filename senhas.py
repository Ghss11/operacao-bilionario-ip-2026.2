# senhas.py
# Sistema de SENHAS da Operação Bilionário (parte do Gabriel):
#   - os COFRES (esconderijos do tipo "cofre" no mapa) só abrem com a senha DELES: cada cofre tem a sua,
#     e a pista diz de qual cofre ela é; errar faz barulho (a desconfiança sobe)
#   - a SALA SECRETA (objeto "passagem" do mapa: o quadro da cozinha do Jesen) tem um leitor facial:
#       infiltrada (3A): a facial dela está cadastrada, então a passagem abre direto
#       esposa (3B):     "FACIAL NEGADA. DIGITE A SENHA." Se errar, AUTODESTRUIÇÃO: as provas
#                        são destruídas e é derrota na hora
#   - as senhas estão escritas em PISTAS (papéis) escondidas em gavetas e armários
#
# Classes e funções:
#   Fechadura           guarda a senha, se já foi descoberta e se já foi aberta
#   TecladoSenha        o painel de segurança onde a jogadora digita (teclado OU mouse)
#   ScannerFacial       a animação do leitor facial (o laser passando pelo rosto)
#   desenhar_caderninho o bloquinho com as senhas que ela já achou
#   desenhar_alarme_autodestruicao / desenhar_faixa_autodestruicao   a tela vermelha e a faixa da derrota

import math
import random

import pygame

from dados.dados_fases import DIGITOS_SENHA, PISTAS

VERDE_LCD = (90, 255, 140)
VERMELHO = (230, 40, 46)
AMARELO = (255, 205, 60)
BRANCO = (255, 255, 255)
CINZA = (150, 156, 176)


def gerar_senha(digitos=DIGITOS_SENHA):
    """Sorteia uma senha só de números, como texto (ex.: "0471")."""
    senha = ""
    for _ in range(digitos):
        senha += str(random.randint(0, 9))
    return senha


class Fechadura:
    """Uma coisa trancada por senha: um cofre ou a porta da sala secreta."""

    def __init__(self, tipo, nome, senha=None, precisa_senha=True):
        self.tipo = tipo                  # "cofre" ou "sala"
        self.nome = nome                  # aparece no caderninho e no teclado
        self.senha = senha or gerar_senha()
        self.precisa_senha = precisa_senha  # False: abre pela facial (não tem pista nem caderninho)
        self.descoberta = False           # a jogadora já achou a pista com a senha?
        self.aberta = False
        nome_na_frase = nome[:1].lower() + nome[1:]          # "Cofre de parede" -> "cofre de parede"
        self.texto_pista = random.choice(PISTAS[tipo]).replace("{senha}", self.formatada()) \
            .replace("{cofre}", nome_na_frase)

    def formatada(self):
        """ "0471" -> "0 4 7 1" (mais fácil de ler na tela)."""
        return " ".join(self.senha)

    def tentar(self, codigo):
        """Devolve True se o código bate com a senha (e abre a fechadura)."""
        if codigo == self.senha:
            self.aberta = True
            return True
        return False


# ============================================================================ painel de digitar a senha
TECLAS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "C", "0", "OK"]


class TecladoSenha:
    """Painel de segurança: visor verde + teclado numérico 3x4.
    A cena manda as teclas (tecla) e os cliques (mouse) e desenha por cima do jogo.
    perigo=True: errar a senha não tem segunda chance (autodestruição)."""

    def __init__(self, fechadura, titulo, subtitulo="", perigo=False):
        self.fechadura = fechadura
        self.titulo = titulo
        self.subtitulo = subtitulo
        self.perigo = perigo
        self.digitado = ""
        self.erro = 0.0                   # tempo que o "ERRO" fica no visor (e o painel treme)
        self.apertada = None              # tecla acesa no painel [rótulo, tempo]
        self.resultado = None             # None (digitando), "certa", "errada" ou "fechou"
        self.tempo = 0.0
        self.caixa = pygame.Rect(0, 0, 470, 560)
        self.botoes = []                  # [(rótulo, Rect)] — calculado ao desenhar (para o mouse)
        self.fonte = pygame.font.Font(None, 34)
        self.fonte_visor = pygame.font.Font(None, 74)
        self.fonte_tecla = pygame.font.Font(None, 40)
        self.fonte_peq = pygame.font.Font(None, 22)

    @property
    def aberto(self):
        return self.resultado not in ("certa", "fechou")

    # ------------------------------------------------------------------ entrada
    def tecla(self, evento):
        """Trata uma tecla do teclado. Devolve "certa", "errada", "fechou" ou None."""
        k = evento.key
        if k == pygame.K_ESCAPE:
            return self._apertar("ESC")
        if k == pygame.K_BACKSPACE:
            return self._apertar("C")
        if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            return self._apertar("OK")
        numero = self.numero_da_tecla(evento)
        return self._apertar(numero) if numero is not None else None

    def mouse(self, evento):
        """Clique com o botão esquerdo numa tecla do painel.
        Devolve o mesmo que tecla(), ou "fora" se o clique não pegou em nenhuma tecla."""
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for rotulo, r in self.botoes:
                if r.collidepoint(evento.pos):
                    return self._apertar(rotulo)
        return "fora"

    @staticmethod
    def numero_da_tecla(evento):
        if getattr(evento, "unicode", "") and evento.unicode.isdigit():
            return evento.unicode
        teclado_numerico = {pygame.K_KP0: "0", pygame.K_KP1: "1", pygame.K_KP2: "2", pygame.K_KP3: "3",
                            pygame.K_KP4: "4", pygame.K_KP5: "5", pygame.K_KP6: "6", pygame.K_KP7: "7",
                            pygame.K_KP8: "8", pygame.K_KP9: "9"}
        return teclado_numerico.get(evento.key)

    def _apertar(self, rotulo):
        self.resultado = None
        self.apertada = [rotulo, 0.15]
        n = len(self.fechadura.senha)
        if rotulo == "ESC":
            self.resultado = "fechou"
        elif rotulo == "C":
            self.digitado = self.digitado[:-1]
        elif rotulo == "OK":
            if len(self.digitado) == n:
                self.resultado = self.conferir()
        elif len(self.digitado) < n:
            self.digitado += rotulo
            if len(self.digitado) == n:                  # completou: confere sozinho
                self.resultado = self.conferir()
        return self.resultado

    def conferir(self):
        if self.fechadura.tentar(self.digitado):
            return "certa"
        self.digitado = ""
        self.erro = 1.2
        return "errada"

    def atualizar(self, dt):
        self.tempo += dt
        if self.erro > 0:
            self.erro -= dt
        if self.apertada:
            self.apertada[1] -= dt
            if self.apertada[1] <= 0:
                self.apertada = None

    # ------------------------------------------------------------------ desenho
    def desenhar(self, tela, cor_destaque=(240, 190, 50)):
        largura, altura = tela.get_size()
        escuro = pygame.Surface((largura, altura), pygame.SRCALPHA)
        escuro.fill((0, 0, 0, 170))
        tela.blit(escuro, (0, 0))

        caixa = self.caixa
        caixa.center = (largura // 2, altura // 2)
        if self.erro > 0:                                 # treme quando erra
            caixa.x += int(7 * math.sin(self.erro * 60))
        # corpo de metal escuro com parafusos
        pygame.draw.rect(tela, (0, 0, 0), caixa.move(0, 6), border_radius=22)
        pygame.draw.rect(tela, (38, 42, 54), caixa, border_radius=22)
        pygame.draw.rect(tela, (24, 27, 36), caixa.inflate(-18, -18), border_radius=16)
        borda = VERMELHO if (self.erro > 0 or self.perigo) else cor_destaque
        pygame.draw.rect(tela, borda, caixa, 3, border_radius=22)
        for px, py in ((caixa.x + 16, caixa.y + 16), (caixa.right - 16, caixa.y + 16),
                       (caixa.x + 16, caixa.bottom - 16), (caixa.right - 16, caixa.bottom - 16)):
            pygame.draw.circle(tela, (90, 96, 112), (px, py), 5)
            pygame.draw.line(tela, (40, 44, 56), (px - 3, py), (px + 3, py), 2)

        titulo = self.fonte.render(self.titulo, True, BRANCO)
        tela.blit(titulo, titulo.get_rect(midtop=(caixa.centerx, caixa.y + 28)))
        if self.subtitulo:
            sub = self.fonte_peq.render(self.subtitulo, True, (255, 150, 150) if self.perigo else CINZA)
            tela.blit(sub, sub.get_rect(midtop=(caixa.centerx, caixa.y + 60)))

        # visor (LCD verde)
        visor = pygame.Rect(0, 0, 380, 92)
        visor.midtop = (caixa.centerx, caixa.y + 88)
        pygame.draw.rect(tela, (6, 20, 12), visor, border_radius=10)
        pygame.draw.rect(tela, (30, 70, 44), visor, 2, border_radius=10)
        for y in range(visor.y + 4, visor.bottom - 4, 4):    # linhas de LCD
            pygame.draw.line(tela, (10, 28, 18), (visor.x + 6, y), (visor.right - 6, y))
        if self.erro > 0:
            img = self.fonte_visor.render("ERRO", True, (255, 80, 80))
            tela.blit(img, img.get_rect(center=visor.center))
        else:
            n = len(self.fechadura.senha)
            espaco = 70
            x0 = visor.centerx - (n - 1) * espaco // 2
            for i in range(n):
                if i < len(self.digitado):
                    img = self.fonte_visor.render(self.digitado[i], True, VERDE_LCD)
                    tela.blit(img, img.get_rect(center=(x0 + i * espaco, visor.centery + 2)))
                else:
                    piscar = i == len(self.digitado) and int(self.tempo * 2.5) % 2 == 0
                    cor = VERDE_LCD if piscar else (30, 80, 50)
                    pygame.draw.rect(tela, cor, (x0 + i * espaco - 18, visor.centery + 20, 36, 6), border_radius=2)

        # LEDs de status
        led_y = visor.bottom + 18
        acesos = [(255, 80, 80) if self.erro > 0 else (70, 30, 30),
                  AMARELO if self.digitado else (70, 60, 30),
                  (70, 40, 40) if self.perigo else (30, 70, 40)]
        for k, cor in enumerate(acesos):
            pygame.draw.circle(tela, cor, (caixa.centerx - 30 + k * 30, led_y), 6)

        # teclado 3x4
        self.botoes = []
        tam_w, tam_h, gap = 104, 56, 12
        topo = led_y + 20
        x0 = caixa.centerx - (3 * tam_w + 2 * gap) // 2
        for i, rotulo in enumerate(TECLAS):
            r = pygame.Rect(x0 + (i % 3) * (tam_w + gap), topo + (i // 3) * (tam_h + gap), tam_w, tam_h)
            self.botoes.append((rotulo, r))
            acesa = self.apertada and self.apertada[0] == rotulo
            if rotulo == "OK":
                cor, cor_txt = ((60, 200, 110) if acesa else (36, 120, 70)), BRANCO
            elif rotulo == "C":
                cor, cor_txt = ((220, 90, 70) if acesa else (120, 50, 44)), BRANCO
            else:
                cor, cor_txt = ((120, 126, 150) if acesa else (62, 67, 84)), BRANCO
            afundar = 3 if acesa else 0
            pygame.draw.rect(tela, (12, 13, 18), r.move(0, 4), border_radius=10)
            pygame.draw.rect(tela, cor, r.move(0, afundar), border_radius=10)
            pygame.draw.rect(tela, tuple(min(255, c + 40) for c in cor), r.move(0, afundar), 2, border_radius=10)
            img = self.fonte_tecla.render(rotulo, True, cor_txt)
            tela.blit(img, img.get_rect(center=r.move(0, afundar).center))

        # rodapé: situação da senha + aviso de perigo
        rodape = topo + 4 * tam_h + 3 * gap + 16
        if self.erro > 0:
            msg, cor = "SENHA ERRADA! Fez barulho...", (255, 110, 110)
        elif self.perigo:
            msg, cor = "ATENÇÃO: senha errada = AUTODESTRUIÇÃO", (255, 110, 110)
        elif self.fechadura.descoberta:
            msg, cor = "No caderninho: " + self.fechadura.formatada(), (130, 255, 150)
        else:
            msg, cor = "Sem a senha? Procure nas gavetas!", (255, 215, 120)
        img = self.fonte_peq.render(msg, True, cor)
        tela.blit(img, img.get_rect(midtop=(caixa.centerx, rodape)))
        if self.perigo and self.fechadura.descoberta and self.erro <= 0:
            img = self.fonte_peq.render("No caderninho: " + self.fechadura.formatada(), True, (130, 255, 150))
            tela.blit(img, img.get_rect(midtop=(caixa.centerx, rodape + 20)))
        dica = self.fonte_peq.render("números ou mouse · C apaga · ESC sai", True, CINZA)
        tela.blit(dica, dica.get_rect(midbottom=(caixa.centerx, caixa.bottom - 16)))


# ============================================================================ leitor facial
class ScannerFacial:
    """Animação do leitor facial do quadro: um laser sobe e desce pelo rosto da jogadora
    e depois mostra RECONHECIDA (verde) ou NEGADA (vermelho)."""
    TEMPO_LEITURA = 1.3
    TEMPO_RESULTADO = 1.0

    def __init__(self, reconhece):
        self.reconhece = reconhece
        self.tempo = 0.0
        self.fonte = pygame.font.Font(None, 30)

    @property
    def lendo(self):
        return self.tempo < self.TEMPO_LEITURA

    @property
    def terminou(self):
        return self.tempo >= self.TEMPO_LEITURA + self.TEMPO_RESULTADO

    def atualizar(self, dt):
        self.tempo += dt

    def desenhar(self, tela, alvo):
        """alvo: retângulo (na tela) em volta da jogadora."""
        if self.lendo:
            cor = (80, 200, 255)
            texto = "ESCANEANDO" + "." * (1 + int(self.tempo * 4) % 3)
        else:
            cor = (90, 255, 140) if self.reconhece else (255, 70, 70)
            texto = "FACIAL RECONHECIDA" if self.reconhece else "FACIAL NEGADA"
        # moldura de mira nos cantos
        r = alvo.inflate(36, 30)
        t = max(12, r.w // 4)
        for (x, y, dx, dy) in ((r.left, r.top, 1, 1), (r.right, r.top, -1, 1),
                               (r.left, r.bottom, 1, -1), (r.right, r.bottom, -1, -1)):
            pygame.draw.line(tela, cor, (x, y), (x + dx * t, y), 4)
            pygame.draw.line(tela, cor, (x, y), (x, y + dy * t), 4)
        if self.lendo:                                    # o laser sobe e desce
            fracao = (math.sin(self.tempo * 7) + 1) / 2
            y = r.top + int(fracao * r.h)
            brilho = pygame.Surface((r.w, 14), pygame.SRCALPHA)
            brilho.fill(cor + (60,))
            tela.blit(brilho, (r.x, y - 7))
            pygame.draw.line(tela, cor, (r.x, y), (r.right, y), 2)
        else:
            veu = pygame.Surface(r.size, pygame.SRCALPHA)
            veu.fill(cor + (45,))
            tela.blit(veu, r.topleft)
        img = self.fonte.render(texto, True, cor)
        etiqueta = img.get_rect(midbottom=(r.centerx, r.top - 8)).inflate(16, 8)
        etiqueta.clamp_ip(tela.get_rect())
        pygame.draw.rect(tela, (10, 12, 18), etiqueta, border_radius=6)
        pygame.draw.rect(tela, cor, etiqueta, 2, border_radius=6)
        tela.blit(img, img.get_rect(center=etiqueta.center))


# ============================================================================ caderninho
def desenhar_caderninho(tela, fechaduras, fonte, x, y_baixo, mostrar_todas=False):
    """Bloquinho de papel com as senhas que a jogadora já descobriu (F1 mostra todas).
    x, y_baixo: canto de baixo à esquerda do bloquinho."""
    linhas = []
    for f in fechaduras:
        if not f.precisa_senha:
            continue
        if f.aberta:
            linhas.append((f.nome, "aberto", (40, 140, 60)))
        elif f.descoberta or mostrar_todas:
            linhas.append((f.nome, f.formatada(), (30, 40, 120)))
        else:
            linhas.append((f.nome, "? ? ? ?", (150, 140, 120)))
    if not linhas:
        return
    altura_linha = 24
    largura = max([230] + [fonte.size(nome + ":")[0] + fonte.size(valor)[0] + 60 for nome, valor, _ in linhas])
    caixa = pygame.Rect(x, y_baixo - (34 + altura_linha * len(linhas) + 8), largura, 34 + altura_linha * len(linhas) + 8)
    pygame.draw.rect(tela, (0, 0, 0), caixa.move(3, 4), border_radius=6)
    pygame.draw.rect(tela, (250, 242, 205), caixa, border_radius=6)
    pygame.draw.rect(tela, (196, 60, 60), (caixa.x, caixa.y, caixa.w, 8), border_top_left_radius=6,
                     border_top_right_radius=6)
    for k in range((largura - 8) // 37):                  # espiral do bloquinho
        pygame.draw.circle(tela, (90, 90, 100), (caixa.x + 22 + k * 37, caixa.y + 4), 4, 2)
    pygame.draw.line(tela, (230, 140, 140), (caixa.x + 26, caixa.y + 10), (caixa.x + 26, caixa.bottom - 4), 1)
    titulo = fonte.render("CADERNINHO DE SENHAS", True, (120, 40, 40))
    tela.blit(titulo, (caixa.x + 34, caixa.y + 14))
    y = caixa.y + 36
    for nome, valor, cor in linhas:
        pygame.draw.line(tela, (190, 205, 235), (caixa.x + 6, y + altura_linha - 4), (caixa.right - 6, y + altura_linha - 4))
        img = fonte.render(nome + ":", True, (60, 60, 70))
        tela.blit(img, (caixa.x + 34, y + 2))
        img = fonte.render(valor, True, cor)
        tela.blit(img, img.get_rect(topright=(caixa.right - 12, y + 2)))
        y += altura_linha


# ============================================================================ autodestruição
DURACAO_AUTODESTRUICAO = 3.3


def _faixa_listrada(tela, r, deslocamento=0):
    """Faixa de perigo (listras amarelas e pretas inclinadas)."""
    pygame.draw.rect(tela, (20, 18, 14), r)
    passo = 34
    x = r.x - r.h - passo + int(deslocamento) % passo
    while x < r.right:
        pygame.draw.polygon(tela, AMARELO, [(x, r.bottom), (x + r.h, r.y), (x + r.h + passo // 2, r.y),
                                            (x + passo // 2, r.bottom)])
        x += passo


def desenhar_alarme_autodestruicao(tela, tempo, fonte_grande, fonte):
    """Na mansão, logo depois de errar a senha da sala secreta: tela piscando em vermelho e contagem 3, 2, 1."""
    w, h = tela.get_size()
    pulso = (math.sin(tempo * 14) + 1) / 2
    veu = pygame.Surface((w, h), pygame.SRCALPHA)
    veu.fill((200, 0, 0, int(70 + 90 * pulso)))
    tela.blit(veu, (0, 0))
    _faixa_listrada(tela, pygame.Rect(0, 0, w, 36), tempo * 120)
    _faixa_listrada(tela, pygame.Rect(0, h - 36, w, 36), -tempo * 120)
    caixa = pygame.Rect(0, 0, 760, 230)
    caixa.center = (w // 2, h // 2)
    pygame.draw.rect(tela, (12, 6, 8), caixa, border_radius=16)
    pygame.draw.rect(tela, (255, 60, 60), caixa, 4, border_radius=16)
    img = fonte_grande.render("AUTODESTRUIÇÃO ATIVADA", True, (255, 70, 70))
    tela.blit(img, img.get_rect(midtop=(caixa.centerx, caixa.y + 26)))
    restante = max(1, math.ceil(DURACAO_AUTODESTRUICAO - 0.3 - tempo))
    num = fonte_grande.render(str(restante) if tempo < DURACAO_AUTODESTRUICAO - 0.3 else "BOOM", True, AMARELO)
    num = pygame.transform.smoothscale(num, (num.get_width() * 2, num.get_height() * 2))
    tela.blit(num, num.get_rect(center=(caixa.centerx, caixa.centery + 18)))
    img = fonte.render("Senha errada. Apagando todas as provas...", True, (255, 200, 200))
    tela.blit(img, img.get_rect(midbottom=(caixa.centerx, caixa.bottom - 18)))


def desenhar_faixa_autodestruicao(tela, tempo, fonte_titulo, fonte, titulo="AUTODESTRUIÇÃO!",
                                  subtitulo="As provas foram destruídas."):
    """Na tela de DERROTA: cobre o título da arte com o motivo da derrota
    (também usada nos flagras da fase 3B, com outro título)."""
    texto_titulo, texto_sub = titulo, subtitulo
    caixa = pygame.Rect(0, 0, 660, 214)
    caixa.midtop = (tela.get_width() // 2, 14)
    pygame.draw.rect(tela, (0, 0, 0), caixa.move(0, 8), border_radius=14)
    pygame.draw.rect(tela, (16, 8, 10), caixa, border_radius=14)
    faixa_cima = pygame.Rect(caixa.x + 10, caixa.y + 10, caixa.w - 20, 18)
    faixa_baixo = pygame.Rect(caixa.x + 10, caixa.bottom - 28, caixa.w - 20, 18)
    _faixa_listrada(tela, faixa_cima, tempo * 40)
    _faixa_listrada(tela, faixa_baixo, -tempo * 40)
    pygame.draw.rect(tela, VERMELHO, caixa, 4, border_radius=14)
    brilho = 0.75 + 0.25 * math.sin(tempo * 5)
    cor = (255, int(70 * brilho), int(60 * brilho))
    titulo = fonte_titulo.render(texto_titulo, True, cor)
    sombra = fonte_titulo.render(texto_titulo, True, (90, 0, 0))
    largura_max = caixa.w - 60                            # cabe sempre dentro da faixa
    if titulo.get_width() > largura_max:
        fator = largura_max / titulo.get_width()
        tamanho = (largura_max, round(titulo.get_height() * fator))
        titulo = pygame.transform.smoothscale(titulo, tamanho)
        sombra = pygame.transform.smoothscale(sombra, tamanho)
    centro = (caixa.centerx, caixa.y + 88)
    tela.blit(sombra, sombra.get_rect(center=(centro[0] + 4, centro[1] + 5)))
    tela.blit(titulo, titulo.get_rect(center=centro))
    sub = fonte.render(texto_sub, True, BRANCO)
    if sub.get_width() > caixa.w - 40:
        sub = pygame.transform.smoothscale(sub, (caixa.w - 40, sub.get_height()))
    tela.blit(sub, sub.get_rect(center=(caixa.centerx, caixa.y + 150)))
