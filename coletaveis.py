# coletaveis.py
# Sistema de coleta do Operação Bilionário.
#
# Usa o que os mapas da Madi já trazem (lidos pelo mapa.py):
#   - andar.itens_livres  -> itens soltos no chão: basta encostar para pegar
#   - andar.esconderijos  -> móveis que podem ter item: segure ESPAÇO perto
#                            deles pelo tempo_busca para revistar
#   - andar.entrega       -> ponto onde a jogadora entrega o que carrega
#
# Regra provisória (até o grupo decidir):
#   - em cada andar, ITENS_ESCONDIDOS_POR_ANDAR esconderijos são sorteados
#     para ter item; os outros estão vazios
#   - a fase termina quando TODOS os itens forem entregues
#   - se a fase não tiver ponto de entrega no mapa (ex.: Braian),
#     a entrega fica no ponto de início do andar inicial

import random

import pygame

# ---------- Regras (fáceis de mudar depois) ----------
TECLA_REVISTAR = pygame.K_SPACE
ITENS_ESCONDIDOS_POR_ANDAR = 1
ALCANCE_ESCONDERIJO = 12        # distância (px do mapa) para conseguir revistar
TAMANHO_ENTREGA_RESERVA = 60    # tamanho do ponto de entrega quando o mapa não tem
DURACAO_MENSAGEM = 2.0          # segundos que um aviso fica na tela

# ---------- Cores ----------
COR_ITEM = (255, 210, 60)
COR_ITEM_BORDA = (120, 80, 0)
COR_REVISTADO = (110, 110, 110)
COR_DICA = (255, 255, 255)
COR_BARRA_FUNDO = (40, 40, 40)
COR_BARRA = (80, 220, 120)
COR_ENTREGA = (0, 255, 200)
COR_TEXTO = (255, 255, 255)
COR_FUNDO_TEXTO = (0, 0, 0)


class ItemLivre:
    """Item solto no chão."""

    def __init__(self, rect):
        self.rect = rect
        self.coletado = False


class Esconderijo:
    """Móvel que pode (ou não) ter um item escondido."""

    def __init__(self, dados):
        self.nome = dados["nome"]
        self.rect = dados["rect"]
        self.tipo = dados["tipo"]
        self.tempo_busca = dados["tempo_busca"]
        # Os móveis costumam ficar "dentro" das paredes, então a jogadora
        # nunca encosta neles. Por isso usamos uma área um pouco maior.
        self.area_alcance = self.rect.inflate(ALCANCE_ESCONDERIJO * 2, ALCANCE_ESCONDERIJO * 2)
        self.tem_item = False
        self.revistado = False
        self.progresso = 0.0

    def perto(self, rect_jogadora):
        return self.area_alcance.colliderect(rect_jogadora)


class EstadoAndar:
    """Guarda o que já foi pego/revistado em um andar.
    Assim, ao trocar de andar e voltar, tudo continua como estava."""

    def __init__(self, andar):
        self.itens = [ItemLivre(rect) for rect in andar.itens_livres]
        self.esconderijos = [Esconderijo(dados) for dados in andar.esconderijos]
        self.entrega = andar.entrega

        quantidade = min(ITENS_ESCONDIDOS_POR_ANDAR, len(self.esconderijos))
        for esconderijo in random.sample(self.esconderijos, quantidade):
            esconderijo.tem_item = True

    def quantidade_de_itens(self):
        escondidos = 0
        for esconderijo in self.esconderijos:
            if esconderijo.tem_item:
                escondidos += 1
        return len(self.itens) + escondidos


class SistemaColeta:
    """Controla a coleta de uma fase inteira (todos os andares dela)."""

    def __init__(self, andares, indice_inicial):
        self.estados = [EstadoAndar(andar) for andar in andares]

        tem_entrega = False
        for estado in self.estados:
            if estado.entrega is not None:
                tem_entrega = True
        if not tem_entrega:
            self.estados[indice_inicial].entrega = self._entrega_reserva(andares[indice_inicial])

        self.total = 0
        for estado in self.estados:
            self.total += estado.quantidade_de_itens()

        self.carregando = 0     # itens com a jogadora, ainda não entregues
        self.entregues = 0
        self.revistando = None  # esconderijo sendo revistado agora
        self.mensagem = ""
        self.tempo_mensagem = 0.0

    @staticmethod
    def _entrega_reserva(andar):
        if andar.inicio:
            centro = andar.inicio
        else:
            centro = (andar.imagem.get_width() // 2, andar.imagem.get_height() // 2)
        rect = pygame.Rect(0, 0, TAMANHO_ENTREGA_RESERVA, TAMANHO_ENTREGA_RESERVA)
        rect.center = centro
        return rect

    @property
    def venceu(self):
        return self.total > 0 and self.entregues >= self.total

    def avisar(self, texto):
        self.mensagem = texto
        self.tempo_mensagem = DURACAO_MENSAGEM

    # ---------- Lógica ----------

    def atualizar(self, dt, indice_andar, rect_jogadora, teclas):
        estado = self.estados[indice_andar]
        self._pegar_itens_livres(estado, rect_jogadora)
        self._revistar(dt, estado, rect_jogadora, teclas)
        self._entregar(estado, rect_jogadora)

        if self.tempo_mensagem > 0:
            self.tempo_mensagem -= dt

    def _pegar_itens_livres(self, estado, rect_jogadora):
        for item in estado.itens:
            if not item.coletado and item.rect.colliderect(rect_jogadora):
                item.coletado = True
                self.carregando += 1
                self.avisar("Pegou um item!")

    def _revistar(self, dt, estado, rect_jogadora, teclas):
        alvo = None
        if teclas[TECLA_REVISTAR]:
            alvo = self._esconderijo_perto(estado, rect_jogadora)

        # Soltou a tecla ou se afastou: a busca recomeça do zero
        if self.revistando is not None and self.revistando is not alvo:
            self.revistando.progresso = 0.0
        self.revistando = alvo

        if alvo is None:
            return

        alvo.progresso += dt
        if alvo.progresso >= alvo.tempo_busca:
            alvo.revistado = True
            alvo.progresso = 0.0
            self.revistando = None
            if alvo.tem_item:
                self.carregando += 1
                self.avisar("Achou um item em: " + alvo.nome)
            else:
                self.avisar(alvo.nome + ": vazio")

    @staticmethod
    def _esconderijo_perto(estado, rect_jogadora):
        for esconderijo in estado.esconderijos:
            if not esconderijo.revistado and esconderijo.perto(rect_jogadora):
                return esconderijo
        return None

    def _entregar(self, estado, rect_jogadora):
        if estado.entrega is None or self.carregando == 0:
            return
        if estado.entrega.colliderect(rect_jogadora):
            self.entregues += self.carregando
            self.avisar("Entregou %d item(ns)!" % self.carregando)
            self.carregando = 0

    # ---------- Desenho ----------

    def desenhar(self, tela, camera, indice_andar, rect_jogadora, fonte):
        """Desenha itens, esconderijos e entrega do andar atual (no mapa)."""
        estado = self.estados[indice_andar]

        if estado.entrega is not None:
            pygame.draw.rect(tela, COR_ENTREGA, camera.aplicar(estado.entrega), 3)

        for esconderijo in estado.esconderijos:
            if esconderijo.revistado:
                pygame.draw.rect(tela, COR_REVISTADO, camera.aplicar(esconderijo.rect), 2)

        for item in estado.itens:
            if not item.coletado:
                r = camera.aplicar(item.rect)
                raio = max(4, r.w // 3)
                pygame.draw.circle(tela, COR_ITEM, r.center, raio)
                pygame.draw.circle(tela, COR_ITEM_BORDA, r.center, raio, 2)

        # Dica / barra de progresso no esconderijo perto da jogadora
        perto = self._esconderijo_perto(estado, rect_jogadora)
        if perto is not None:
            r = camera.aplicar(perto.rect)
            if perto is self.revistando:
                self._desenhar_barra(tela, r, perto.progresso / perto.tempo_busca)
            else:
                dica = fonte.render("ESPAÇO: revistar " + perto.nome, True, COR_DICA, COR_FUNDO_TEXTO)
                tela.blit(dica, (r.x, r.y - dica.get_height() - 2))

    @staticmethod
    def _desenhar_barra(tela, area, fracao):
        fundo = pygame.Rect(area.x, area.y - 10, max(30, area.w), 7)
        cheio = pygame.Rect(fundo.x, fundo.y, round(fundo.w * min(1.0, fracao)), fundo.h)
        pygame.draw.rect(tela, COR_BARRA_FUNDO, fundo)
        pygame.draw.rect(tela, COR_BARRA, cheio)

    def desenhar_hud(self, tela, fonte, y=40):
        """Desenha o placar e os avisos (fora do mapa, na tela)."""
        texto = "Carregando: %d | Entregues: %d/%d" % (self.carregando, self.entregues, self.total)
        tela.blit(fonte.render(texto, True, COR_TEXTO, COR_FUNDO_TEXTO), (10, y))
        if self.tempo_mensagem > 0:
            tela.blit(fonte.render(self.mensagem, True, COR_ITEM, COR_FUNDO_TEXTO), (10, y + 28))
