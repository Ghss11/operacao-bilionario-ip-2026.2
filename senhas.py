# senhas.py
# Sistema de SENHAS da Operação Bilionário (parte do Gabriel):
#   - os COFRES (esconderijos do tipo "cofre" no mapa) só abrem com a senha da mansão
#   - a SALA SECRETA (objeto "passagem" do mapa, ex.: o quadro da cozinha do Jesen)
#     fica fechada como uma parede até a jogadora digitar a senha certa
#   - as senhas estão escritas em PISTAS (papéis) escondidas em gavetas e armários
#
# Classes:
#   Fechadura     guarda a senha, se já foi descoberta e se já foi aberta
#   TecladoSenha  a janelinha onde a jogadora digita os números (teclado numérico)

import random

import pygame

from dados.dados_fases import DIGITOS_SENHA, PISTAS


def gerar_senha(digitos=DIGITOS_SENHA):
    """Sorteia uma senha só de números, como texto (ex.: "0471")."""
    senha = ""
    for _ in range(digitos):
        senha += str(random.randint(0, 9))
    return senha


class Fechadura:
    """Uma coisa trancada por senha: os cofres de uma mansão ou a porta da sala secreta."""

    def __init__(self, tipo, nome, senha=None):
        self.tipo = tipo                  # "cofre" ou "sala"
        self.nome = nome                  # aparece no caderninho e no teclado
        self.senha = senha or gerar_senha()
        self.descoberta = False           # a jogadora já achou a pista com a senha?
        self.aberta = False
        self.texto_pista = random.choice(PISTAS[tipo]).replace("{senha}", self.formatada())

    def formatada(self):
        """ "0471" -> "0 4 7 1" (mais fácil de ler na tela)."""
        return " ".join(self.senha)

    def tentar(self, codigo):
        """Devolve True se o código bate com a senha (e abre a fechadura)."""
        if codigo == self.senha:
            self.aberta = True
            return True
        return False


class TecladoSenha:
    """Janela de digitar senha. A cena manda as teclas e desenha por cima do jogo."""

    def __init__(self, fechadura, titulo, subtitulo=""):
        self.fechadura = fechadura
        self.titulo = titulo
        self.subtitulo = subtitulo
        self.digitado = ""
        self.erro = 0.0                   # tempo que a mensagem "senha errada" fica na tela
        self.resultado = None             # None (digitando), "certa", "errada" ou "fechou"
        self.fonte = pygame.font.Font(None, 30)
        self.fonte_grande = pygame.font.Font(None, 64)
        self.fonte_peq = pygame.font.Font(None, 21)

    @property
    def aberto(self):
        return self.resultado not in ("certa", "fechou")

    def tecla(self, evento):
        """Trata uma tecla. Devolve "certa", "errada", "fechou" ou None."""
        self.resultado = None
        k = evento.key
        if k == pygame.K_ESCAPE:
            self.resultado = "fechou"
        elif k == pygame.K_BACKSPACE:
            self.digitado = self.digitado[:-1]
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if len(self.digitado) == len(self.fechadura.senha):
                self.resultado = self.conferir()
        else:
            numero = self.numero_da_tecla(evento)
            if numero is not None and len(self.digitado) < len(self.fechadura.senha):
                self.digitado += numero
                if len(self.digitado) == len(self.fechadura.senha):    # completou: confere sozinho
                    self.resultado = self.conferir()
        return self.resultado

    @staticmethod
    def numero_da_tecla(evento):
        if evento.unicode and evento.unicode.isdigit():
            return evento.unicode
        teclado_numerico = {pygame.K_KP0: "0", pygame.K_KP1: "1", pygame.K_KP2: "2", pygame.K_KP3: "3",
                            pygame.K_KP4: "4", pygame.K_KP5: "5", pygame.K_KP6: "6", pygame.K_KP7: "7",
                            pygame.K_KP8: "8", pygame.K_KP9: "9"}
        return teclado_numerico.get(evento.key)

    def conferir(self):
        if self.fechadura.tentar(self.digitado):
            return "certa"
        self.digitado = ""
        self.erro = 1.2
        return "errada"

    def atualizar(self, dt):
        if self.erro > 0:
            self.erro -= dt

    def desenhar(self, tela, cor_destaque=(240, 190, 50)):
        largura, altura = tela.get_size()
        escuro = pygame.Surface((largura, altura), pygame.SRCALPHA)
        escuro.fill((0, 0, 0, 160))
        tela.blit(escuro, (0, 0))

        caixa = pygame.Rect(0, 0, 540, 300)
        caixa.center = (largura // 2, altura // 2)
        if self.erro > 0:                                 # treme quando erra
            caixa.x += int(8 * (1 if int(self.erro * 30) % 2 else -1))
        pygame.draw.rect(tela, (18, 20, 30), caixa, border_radius=16)
        borda = (214, 40, 40) if self.erro > 0 else cor_destaque
        pygame.draw.rect(tela, borda, caixa, 3, border_radius=16)

        titulo = self.fonte.render(self.titulo, True, (255, 255, 255))
        tela.blit(titulo, titulo.get_rect(midtop=(caixa.centerx, caixa.y + 20)))
        if self.subtitulo:
            sub = self.fonte_peq.render(self.subtitulo, True, (170, 176, 196))
            tela.blit(sub, sub.get_rect(midtop=(caixa.centerx, caixa.y + 52)))

        n = len(self.fechadura.senha)                     # um quadradinho por dígito
        tam, espaco = 62, 14
        x = caixa.centerx - (n * tam + (n - 1) * espaco) // 2
        for i in range(n):
            r = pygame.Rect(x + i * (tam + espaco), caixa.y + 96, tam, 80)
            pygame.draw.rect(tela, (34, 38, 54), r, border_radius=10)
            atual = i == len(self.digitado)
            pygame.draw.rect(tela, cor_destaque if atual else (90, 96, 120), r, 2, border_radius=10)
            if i < len(self.digitado):
                img = self.fonte_grande.render(self.digitado[i], True, (255, 255, 255))
                tela.blit(img, img.get_rect(center=r.center))

        if self.erro > 0:
            msg, cor = "SENHA ERRADA! (fez barulho...)", (255, 90, 90)
        elif self.fechadura.descoberta:
            msg, cor = "Senha anotada no caderninho: " + self.fechadura.formatada(), (120, 255, 140)
        else:
            msg, cor = "Ainda sem a senha? Procure nas gavetas!", (255, 215, 120)
        img = self.fonte_peq.render(msg, True, cor)
        tela.blit(img, img.get_rect(midtop=(caixa.centerx, caixa.y + 194)))
        dica = self.fonte_peq.render("0-9 digitar · BACKSPACE apagar · ESC sair", True, (150, 156, 176))
        tela.blit(dica, dica.get_rect(midbottom=(caixa.centerx, caixa.bottom - 18)))


def desenhar_caderninho(tela, fechaduras, fonte, x, y, mostrar_todas=False):
    """Painel com as senhas que a jogadora já descobriu (F1 mostra todas, para a apresentação)."""
    linhas = []
    for f in fechaduras:
        if f.aberta:
            linhas.append((f"{f.nome}: aberto", (120, 255, 140)))
        elif f.descoberta or mostrar_todas:
            linhas.append((f"{f.nome}: {f.formatada()}", (255, 230, 150)))
        else:
            linhas.append((f"{f.nome}: ? ? ? ?", (150, 156, 176)))
    if not linhas:
        return
    imgs = [fonte.render("CADERNINHO DE SENHAS", True, (255, 255, 255))]
    imgs += [fonte.render(texto, True, cor) for texto, cor in linhas]
    largura = max(i.get_width() for i in imgs) + 24
    altura = sum(i.get_height() + 4 for i in imgs) + 14
    caixa = pygame.Rect(x, y - altura, largura, altura)
    fundo = pygame.Surface(caixa.size, pygame.SRCALPHA)
    fundo.fill((14, 16, 26, 200))
    tela.blit(fundo, caixa.topleft)
    pygame.draw.rect(tela, (90, 96, 120), caixa, 1, border_radius=8)
    yy = caixa.y + 8
    for img in imgs:
        tela.blit(img, (caixa.x + 12, yy))
        yy += img.get_height() + 4
