# hud.py
# HUD da fase: tudo que fica desenhado POR CIMA do mapa.
#   - barra de desconfiança (canto de cima, à direita)
#   - itens coletados e pontos (canto de cima, à esquerda)
#   - nome do andar (faixa no meio da tela quando muda de andar)
#   - mensagens dos itens (as piadas), avisos rápidos e dicas de tecla
#
# O HUD só MOSTRA as coisas: quem decide quando a desconfiança sobe ou quando
# um item foi pego é a cena da fase. Ela só precisa chamar estes métodos:
#
#   hud = HUD()
#   hud.iniciar_fase(fase)                    # fase = um dicionário de dados/dados_fases.py
#                                             # (mostra a tela de abertura da fase por 4 s;
#                                             #  hud.intro_ativa diz se ela ainda está na tela)
#   hud.mudar_andar("Andar 2 · Fábrica")      # quando trocar de andar
#   hud.item_coletado(dados_do_item, origem)  # animação de coleta + piada; origem = (x, y) da
#                                             # personagem NA TELA (o ícone voa dali até a lista)
#   hud.desconfianca = 42                     # de 0 a 100, a cada quadro
#   hud.dica("ESPAÇO", "Revistar: Gaveteiro") # a cada quadro em que a dica vale
#   hud.busca(0.6)                            # barrinha de revistar (0 a 1), ou None
#   hud.avisar("Modo imortal LIGADO")         # aviso rápido no topo
#   hud.alternar_lista()                      # esconde / mostra a lista de tarefas (tecla I)
#   hud.estrelas                              # 0 a 3: 1/3 dos itens = 1, 2/3 = 2, tudo = 3
#   hud.mostrar_resultado(...)                # tela de estrelas ao sair da mansão
#   hud.desenhar_rua(tela, ...)               # painel da rua (estrelas de cada mansão)
#   hud.atualizar(dt)  e  hud.desenhar(tela)  # no atualizar() e no desenhar() da cena

import math
import os
import random
import re

import pygame

try:                                  # tamanho da tela vem do config.py do jogo
    import config
    LARGURA, ALTURA = config.LARGURA, config.ALTURA
except ImportError:
    LARGURA, ALTURA = 960, 640



def definir_tamanho_tela(largura, altura):
    """O HUD se ajusta a uma tela de outro tamanho (ex.: o testador usa 1280 x 720)."""
    global LARGURA, ALTURA
    LARGURA, ALTURA = largura, altura


BRANCO = (255, 255, 255)
CINZA = (170, 176, 190)
FUNDO = (12, 14, 22)
VERDE = (90, 210, 110)
AMARELO = (240, 190, 50)
VERMELHO = (230, 60, 60)


def estrelas_por_itens(achados, total):
    """1/3 dos itens = 1 estrela, 2/3 = 2 estrelas, todos = 3 estrelas."""
    if total <= 0:
        return 0
    if achados >= total:
        return 3
    return 2 if achados * 3 >= total * 2 else 1 if achados * 3 >= total else 0


def itens_para_estrela(n, total):
    """Quantos itens precisa para ganhar a n-ésima estrela."""
    return total if n >= 3 else -(-total * n // 3)


def cor_visivel(cor, reserva):
    """Cor de item escura demais (ex.: jaqueta preta) some no fundo do HUD: usa a reserva."""
    r, g, b = cor[:3]
    return tuple(cor[:3]) if 0.299 * r + 0.587 * g + 0.114 * b >= 90 else tuple(reserva)


def quebrar_linhas(fonte, texto, largura_max):
    """Divide um texto em linhas que cabem em 'largura_max' pixels."""
    linhas, atual = [], ""
    for palavra in texto.split():
        teste = (atual + " " + palavra).strip()
        if fonte.size(teste)[0] <= largura_max:
            atual = teste
        else:
            if atual:
                linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


def painel(tela, rect, alpha=200, borda=None, raio=8):
    """Retângulo escuro meio transparente, com borda opcional."""
    s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    pygame.draw.rect(s, FUNDO + (alpha,), (0, 0, rect.w, rect.h), border_radius=raio)
    if borda:
        pygame.draw.rect(s, borda, (0, 0, rect.w, rect.h), 2, border_radius=raio)
    tela.blit(s, rect.topleft)


PASTA_ICONES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "imagens", "itens")
_cache_icones = {}


def icone(dados_item, tam=24):
    """Imagem do item: usa o PNG de 'icone' (assets/imagens/itens/) se existir;
    se não, desenha um ícone simples pelo tipo do item."""
    arquivo = dados_item.get("icone")
    chave = (arquivo, tam, dados_item.get("cor"), dados_item.get("tipo"))
    if chave not in _cache_icones:
        img = None
        if arquivo:
            caminho = os.path.join(PASTA_ICONES, arquivo)
            if os.path.exists(caminho):
                original = pygame.image.load(caminho).convert_alpha()
                # pixel art: ampliar sem borrar (scale); foto grande: reduzir suave (smoothscale)
                if original.get_width() <= tam:
                    img = pygame.transform.scale(original, (tam, tam))
                else:
                    img = pygame.transform.smoothscale(original, (tam, tam))
        _cache_icones[chave] = img or icone_item(dados_item.get("cor", AMARELO), dados_item.get("tipo", "comum"), tam)
    return _cache_icones[chave]


def icone_item(cor, tipo, tam=20):
    """Ícone desenhado: documento (comum), losango (exclusivo) ou estrela (raro)."""
    s = pygame.Surface((tam, tam), pygame.SRCALPHA)
    m = tam // 2
    if tipo == "raro":
        pontas = []
        for k in range(10):
            raio = m - 1 if k % 2 == 0 else m // 2 - 1
            ang = math.radians(-90 + k * 36)
            pontas.append((m + raio * math.cos(ang), m + raio * math.sin(ang)))
        pygame.draw.polygon(s, cor, pontas)
        pygame.draw.polygon(s, BRANCO, pontas, 1)
    elif tipo == "exclusivo":
        pontas = [(m, 1), (tam - 2, m), (m, tam - 2), (1, m)]
        pygame.draw.polygon(s, cor, pontas)
        pygame.draw.polygon(s, BRANCO, pontas, 1)
    else:
        pygame.draw.rect(s, cor, (3, 1, tam - 6, tam - 2), border_radius=3)
        pygame.draw.rect(s, BRANCO, (3, 1, tam - 6, tam - 2), 1, border_radius=3)
        for y in range(5, tam - 4, 4):
            pygame.draw.line(s, BRANCO, (6, y), (tam - 7, y))
    return s


def estrela(tela, cx, cy, r, cor):
    pontas = [(cx + (r if k % 2 == 0 else r / 2) * math.cos(math.radians(-90 + k * 36)),
               cy + (r if k % 2 == 0 else r / 2) * math.sin(math.radians(-90 + k * 36))) for k in range(10)]
    pygame.draw.polygon(tela, cor, pontas)


def estrela_hud(tela, cx, cy, r, cheia, cor=(255, 206, 60)):
    """Estrela do placar: cheia (dourada) ou vazia (só o contorno)."""
    pontas = [(cx + (r if k % 2 == 0 else r * 0.45) * math.cos(math.radians(-90 + k * 36)),
               cy + (r if k % 2 == 0 else r * 0.45) * math.sin(math.radians(-90 + k * 36))) for k in range(10)]
    if cheia:
        pygame.draw.polygon(tela, cor, pontas)
        pygame.draw.polygon(tela, (150, 100, 10), pontas, 2)
    else:
        pygame.draw.polygon(tela, (40, 44, 60), pontas)
        pygame.draw.polygon(tela, (120, 126, 150), pontas, 2)


def fileira_estrelas(tela, cx, cy, n, r=10, espaco=None):
    """Três estrelas lado a lado, n delas cheias."""
    espaco = espaco or int(r * 2.3)
    for k in range(3):
        estrela_hud(tela, cx + (k - 1) * espaco, cy, r, k < n)


def olho(tela, cx, cy, cor):
    """Olhinho desenhado ao lado da barra de desconfiança."""
    pygame.draw.ellipse(tela, BRANCO, (cx - 11, cy - 6, 22, 12))
    pygame.draw.circle(tela, cor, (cx, cy), 5)
    pygame.draw.circle(tela, FUNDO, (cx, cy), 2)
    pygame.draw.ellipse(tela, FUNDO, (cx - 11, cy - 6, 22, 12), 1)


TIPOS = {"comum": "COMUM", "exclusivo": "EXCLUSIVO", "raro": "RARO"}


class Mensagem:
    """Cartão de piada: aparece embaixo, sobe um pouco e some sozinho."""
    DURACAO = 4.5

    def __init__(self, titulo, texto, cor, item=None, rotulo="", pontos=None, icone=None):
        self.titulo, self.texto, self.cor, self.item = titulo, texto, cor, item
        self.rotulo, self.pontos = rotulo, pontos
        self.icone = icone or item                      # dicionário com "icone" (e cor/tipo de reserva)
        self.tempo = 0.0

    @property
    def acabou(self):
        return self.tempo >= self.DURACAO

    def opacidade(self):
        """Entra em 0,25 s e sai em 0,5 s."""
        return min(1.0, self.tempo / 0.25, (self.DURACAO - self.tempo) / 0.5)


class Voo:
    """Ícone do item voando, em curva, da personagem até o espaço dele na lista."""
    DURACAO = 0.85

    def __init__(self, item, origem):
        self.item, self.origem, self.tempo = item, origem, 0.0

    @property
    def chegou(self):
        return self.tempo >= self.DURACAO

    def posicao(self, destino):
        t = min(1.0, self.tempo / self.DURACAO)
        t = t * t * (3 - 2 * t)                       # sai devagar, acelera e freia ao chegar
        (x0, y0), (x2, y2) = self.origem, destino
        x1, y1 = (x0 + x2) / 2, min(y0, y2) - 120     # ponto de controle: faz a curva para cima
        x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * x1 + t * t * x2
        y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * y1 + t * t * y2
        return x, y, t


class Flutuante:
    """Texto que sobe e some (o "+3" dos pontos)."""
    DURACAO = 1.1

    def __init__(self, texto, pos, cor):
        self.texto, self.pos, self.cor, self.tempo = texto, pos, cor, 0.0


class HUD:
    def __init__(self):
        if not pygame.font.get_init():
            pygame.font.init()
        tela = pygame.display.get_surface()           # usa o tamanho da janela que já estiver aberta
        if tela is not None:
            definir_tamanho_tela(*tela.get_size())
        self.fonte = pygame.font.Font(None, 22)
        self.fonte_peq = pygame.font.Font(None, 18)
        self.fonte_titulo = pygame.font.Font(None, 24)
        self.fonte_titulo.set_bold(True)
        self.fonte_grande = pygame.font.Font(None, 40)
        self.fonte_grande.set_bold(True)
        self.fonte_etiqueta = pygame.font.Font(None, 17)
        self.fonte_etiqueta.set_bold(True)
        self.fonte_enorme = pygame.font.Font(None, 64)
        self.fonte_enorme.set_bold(True)
        self._tempo_intro = 0.0
        self.lista_visivel = True       # a lista de tarefas pode ser escondida (tecla I)
        self._desliza = 0.0             # 0 = lista na tela, 1 = escondida
        self._pulo_selo = 0.0

        self.desconfianca = 0.0        # valor de verdade (a cena muda)
        self._barra = 0.0              # valor desenhado (vai atrás do de verdade, suave)
        self._pisca = 0.0              # brilho vermelho quando a barra dá um pulo
        self._relogio = 0.0
        self.mensagens = []            # fila de piadas
        self._aviso, self._tempo_aviso = "", 0.0
        self._andar, self._tempo_andar = "", 0.0
        self._dica = None
        self._busca = None
        self.iniciar_fase({"nome": "", "itens": []})

    # ------------------------------------------------------------------ o que a cena chama
    DURACAO_INTRO = 4.0

    def iniciar_fase(self, fase):
        """Zera tudo para uma fase nova (fase = dicionário de dados_fases.py)."""
        self.nome_fase = fase["nome"]
        # "Fase 3A · Mansão do Jesen (a infiltrada)" -> número, título e subtítulo
        partes = re.match(r"Fase\s+(\S+)\s*·\s*([^(]+?)\s*(?:\((.*)\))?$", self.nome_fase)
        self.numero = fase.get("numero", partes.group(1) if partes else "")
        self.titulo = fase.get("titulo", partes.group(2) if partes else self.nome_fase)
        self.subtitulo = fase.get("subtitulo", (partes.group(3) or "") if partes else "")
        self.objetivo = fase.get("objetivo", "")
        self.empresa = fase.get("empresa", "")
        # etiqueta: o nome da empresa (CoinBaixa, Mita, NVidro); sem empresa, "FASE 3A"
        self.etiqueta = self.empresa.upper() if self.empresa else (f"FASE {self.numero}" if self.numero else "")
        vel = fase.get("velocidade_desconfianca", 1.0)
        self.dificuldade = 1 if vel < 1.0 else 2 if vel < 1.5 else 3
        self._tempo_intro = self.DURACAO_INTRO if self.nome_fase else 0.0
        self.cor = fase.get("cor_hud", AMARELO)
        self.itens = fase["itens"]
        self.coletados = {d["nome"]: 0 for d in self.itens}
        self.pontos = 0
        # animações da coleta (o que é DESENHADO anda um pouquinho atrás do valor de verdade)
        self._exibidos = {d["nome"]: 0 for d in self.itens}
        self._pontos_exibidos = 0
        self._voos, self._flutuantes, self._slots = [], [], {}
        self._pulos, self._completos = {}, {}
        self._raro = None
        self._tempo_tudo = 0.0
        self._estrela_nova = 0.0
        self.resultado = None
        tem_entrega = fase.get("fase_jesen") != "3b"
        self.mensagem_final = fase.get("mensagem_final",
                                       "Leve tudo até a caixa de correio!" if tem_entrega else "Você achou todas as provas!")
        self.desconfianca = self._barra = 0.0
        self.mostrar_desconfianca = True     # a fase 3B troca a barra pelos flagras (teste.py desenha)
        self.mensagens.clear()
        self._tempo_andar = 0.0

    def mudar_andar(self, titulo):
        """Mostra o nome do andar no meio da tela por uns segundos."""
        self._andar, self._tempo_andar = titulo, 2.6
        self.andar_atual = titulo

    DURACAO_RARO = 1.9

    def item_coletado(self, dados_item, mensagem=None, origem=None, silencioso=False):
        """Soma o item, mostra a piada e faz a animação de coleta.
        origem = (x, y) da personagem NA TELA; sem origem, o ícone sai do meio da tela.
        silencioso=True: sem a caixinha de mensagem (usado na entrega da caixa de correio)."""
        nome = dados_item["nome"]
        pontos = dados_item.get("pontos", 0)
        self.coletados[nome] = self.coletados.get(nome, 0) + 1
        self.pontos += pontos
        origem = origem or (LARGURA // 2, ALTURA // 2)
        texto = mensagem or random.choice(dados_item.get("mensagens", [""]))
        rotulo = "ITEM COLETADO · " + TIPOS.get(dados_item.get("tipo", "comum"), "COMUM")
        cor = cor_visivel(dados_item.get("cor", self.cor), self.cor)
        if not silencioso:
            self.mensagens.append(Mensagem(nome, texto, cor, dados_item, rotulo=rotulo, pontos=pontos))
        self._flutuantes.append(Flutuante(f"+{pontos}", origem, cor))
        if dados_item.get("tipo") == "raro":
            # item raro: primeiro a comemoração no meio da tela, depois o voo até a lista
            self._raro = {"item": dados_item, "tempo": 0.0}
        else:
            self._voos.append(Voo(dados_item, origem))

    def _pousou(self, item):
        """O ícone chegou na lista: agora sim o contador sobe."""
        antes = self.estrelas
        nome = item["nome"]
        self._exibidos[nome] = self._exibidos.get(nome, 0) + 1
        self._pontos_exibidos += item.get("pontos", 0)
        self._pulos[nome] = 0.35
        self._pulo_selo = 0.35
        if self._exibidos[nome] == item.get("quantidade", 1):
            self._completos[nome] = 1.4
            if all(self._exibidos[d["nome"]] >= d["quantidade"] for d in self.itens):
                self._tempo_tudo = 3.2
        if self.estrelas > antes:                         # ganhou uma estrela nova
            self._estrela_nova = 1.6
            if self.estrelas < 3:
                self.avisar(f"+1 ESTRELA!  ({self.estrelas} de 3)", 2.2)

    def mostrar_mensagem(self, titulo, texto, cor=None, rotulo="NADA AQUI", icone="gaveta_vazia.png"):
        """Piada solta, sem item (ex.: gaveta vazia). titulo = nome do móvel revistado."""
        cor = cor or (150, 156, 176)
        self.mensagens.append(Mensagem(titulo, texto, cor, rotulo=rotulo,
                                       icone={"icone": icone, "cor": cor, "tipo": "comum"} if icone else None))

    def avisar(self, texto, tempo=2.0):
        self._aviso, self._tempo_aviso = texto, tempo

    def dica(self, tecla, texto):
        """Chame a cada quadro em que a dica vale (some sozinha no quadro seguinte)."""
        self._dica = (tecla, texto)

    def busca(self, progresso):
        """Progresso de revistar, de 0 a 1 (ou None para esconder)."""
        self._busca = progresso

    def alternar_lista(self):
        """Esconde ou mostra a lista de tarefas. Devolve True se ela ficou visível."""
        self.lista_visivel = not self.lista_visivel
        return self.lista_visivel

    @property
    def estrelas(self):
        """Estrelas já garantidas (contando o que já chegou na lista)."""
        exibidos = sum(min(self._exibidos[d["nome"]], d["quantidade"]) for d in self.itens)
        return estrelas_por_itens(exibidos, self.total)

    @property
    def intro_ativa(self):
        return self._tempo_intro > 0

    def pular_intro(self):
        self._tempo_intro = min(self._tempo_intro, 0.4)

    @property
    def total(self):
        return sum(d["quantidade"] for d in self.itens)

    @property
    def total_coletado(self):
        return sum(min(self.coletados[d["nome"]], d["quantidade"]) for d in self.itens)

    # ------------------------------------------------------------------ atualizar
    def atualizar(self, dt):
        self._relogio += dt
        alvo = max(0.0, min(100.0, self.desconfianca))
        if alvo - self._barra > 8:                     # pulo grande (item raro, flagrado...)
            self._pisca = 0.6
        self._barra += (alvo - self._barra) * min(1.0, dt * 6)
        self._pisca = max(0.0, self._pisca - dt)
        self._tempo_aviso = max(0.0, self._tempo_aviso - dt)
        if self._tempo_intro > 0:                       # o nome do andar espera a abertura acabar
            self._tempo_intro = max(0.0, self._tempo_intro - dt)
        else:
            self._tempo_andar = max(0.0, self._tempo_andar - dt)
        alvo_desliza = 0.0 if self.lista_visivel else 1.0      # a lista desliza em 0,25 s
        passo = dt / 0.25
        self._desliza += max(-passo, min(passo, alvo_desliza - self._desliza))
        self._pulo_selo = max(0.0, self._pulo_selo - dt)
        self._estrela_nova = max(0.0, self._estrela_nova - dt)
        if self.resultado:
            self.resultado["tempo"] += dt
        # animações da coleta
        if self._raro:
            self._raro["tempo"] += dt
            if self._raro["tempo"] >= self.DURACAO_RARO:
                self._voos.append(Voo(self._raro["item"], (LARGURA // 2, ALTURA // 2 - 20)))
                self._raro = None
        for voo in self._voos[:]:
            voo.tempo += dt
            if voo.chegou:
                self._voos.remove(voo)
                self._pousou(voo.item)
        for f in self._flutuantes[:]:
            f.tempo += dt
            if f.tempo >= f.DURACAO:
                self._flutuantes.remove(f)
        for d in (self._pulos, self._completos):
            for nome in list(d):
                d[nome] -= dt
                if d[nome] <= 0:
                    del d[nome]
        if self._tempo_tudo > 0 and not self._raro and not self._voos:
            self._tempo_tudo = max(0.0, self._tempo_tudo - dt)
        if self.mensagens and not self._raro:           # uma piada por vez (espera o item raro)
            self.mensagens[0].tempo += dt
            if self.mensagens[0].acabou:
                self.mensagens.pop(0)

    # ------------------------------------------------------------------ desenhar
    def desenhar(self, tela):
        self.desenhar_itens(tela)
        if getattr(self, "mostrar_desconfianca", True):
            self.desenhar_desconfianca(tela)
        self.desenhar_andar(tela)
        self.desenhar_dica(tela)
        if not self._raro:
            self.desenhar_mensagem(tela)
        self.desenhar_flutuantes(tela)
        self.desenhar_raro(tela)
        self.desenhar_voos(tela)
        self.desenhar_tudo_coletado(tela)
        self.desenhar_aviso(tela)
        self.desenhar_intro(tela)
        self.desenhar_resultado(tela)
        self._dica = None            # a cena manda de novo no próximo quadro, se ainda valer
        self._busca = None

    def cortar(self, texto, fonte, largura):
        """Corta o texto com '...' se ele não couber na largura."""
        if fonte.size(texto)[0] <= largura:
            return texto
        while texto and fonte.size(texto + "...")[0] > largura:
            texto = texto[:-1]
        return texto.rstrip() + "..."

    def texto(self, tela, msg, pos, cor=BRANCO, fonte=None, ancora="topleft"):
        img = (fonte or self.fonte).render(msg, True, cor)
        r = img.get_rect(**{ancora: pos})
        tela.blit(img, r)
        return r

    def desenhar_itens(self, tela):
        """Lista de tarefas; com a tecla I ela desliza para fora e fica só um selinho."""
        if self._desliza < 1:
            camada = pygame.Surface((560, ALTURA), pygame.SRCALPHA)
            self._desenhar_lista(camada)
            tela.blit(camada, (-int(420 * self._desliza ** 2), 0))
        if self._desliza > 0:
            self._desenhar_selo(tela, self._desliza)

    def _desenhar_selo(self, tela, a):
        """Versão recolhida: [EMPRESA] 3/12 itens   [I]"""
        exibidos = sum(min(self._exibidos[d["nome"]], d["quantidade"]) for d in self.itens)
        etiqueta = self.fonte_etiqueta.render(self.etiqueta or "TAREFAS", True, FUNDO)
        txt = self.fonte_titulo.render(f"{exibidos}/{self.total} itens", True, BRANCO)
        tecla = self.fonte_etiqueta.render("I", True, FUNDO)
        n_estrelas = estrelas_por_itens(exibidos, self.total)
        cresce = int(6 * math.sin(math.pi * self._pulo_selo / 0.35)) if self._pulo_selo else 0
        larg = etiqueta.get_width() + 12 + 10 + txt.get_width() + 12 + 66 + 22 + 12
        caixa = pygame.Rect(10, 10, larg, 36).inflate(cresce, cresce)
        s = pygame.Surface((caixa.w, caixa.h), pygame.SRCALPHA)
        pygame.draw.rect(s, FUNDO + (215,), s.get_rect(), border_radius=10)
        pygame.draw.rect(s, self.cor + (180,), s.get_rect(), 2, border_radius=10)
        pill = pygame.Rect(8, (caixa.h - 20) // 2, etiqueta.get_width() + 12, 20)
        pygame.draw.rect(s, self.cor, pill, border_radius=5)
        s.blit(etiqueta, etiqueta.get_rect(center=pill.center))
        s.blit(txt, txt.get_rect(midleft=(pill.right + 10, caixa.h // 2)))
        for k in range(3):
            estrela_hud(s, pill.right + 10 + txt.get_width() + 18 + k * 20, caixa.h // 2, 8, k < n_estrelas)
        chave = pygame.Rect(0, 0, 20, 20)
        chave.midright = (caixa.w - 8, caixa.h // 2)
        pygame.draw.rect(s, BRANCO, chave, border_radius=4)
        s.blit(tecla, tecla.get_rect(center=chave.center))
        s.set_alpha(int(255 * a))
        tela.blit(s, caixa.topleft)
        self._centro_selo = (caixa.x + pill.centerx, caixa.centery)

    def _desenhar_lista(self, tela):
        # cabeçalho: [NVIDRO] Mansão do Jesen  /  a infiltrada · Andar 1 · Alojamento
        etiqueta = self.fonte_etiqueta.render(self.etiqueta, True, FUNDO) if self.etiqueta else None
        larg_etq = etiqueta.get_width() + 12 if etiqueta else 0
        linha2 = " · ".join(p for p in (self.subtitulo, getattr(self, "andar_atual", "")) if p)
        larg = max(250, min(360, larg_etq + 8 + self.fonte_titulo.size(self.titulo)[0] + 24,),
                   min(360, self.fonte_peq.size(linha2)[0] + 24))
        alt = 54 + 30 * len(self.itens) + 56
        painel(tela, pygame.Rect(10, 10, larg, alt), borda=self.cor + (120,))
        x = 20
        if etiqueta:
            pill = pygame.Rect(x, 16, larg_etq, 20)
            pygame.draw.rect(tela, self.cor, pill, border_radius=5)
            tela.blit(etiqueta, etiqueta.get_rect(center=pill.center))
            x = pill.right + 8
        self.texto(tela, self.cortar(self.titulo, self.fonte_titulo, larg - (x - 10) - 12), (x, 16), BRANCO, self.fonte_titulo)
        self.texto(tela, self.cortar(linha2, self.fonte_peq, larg - 22), (20, 40), CINZA, self.fonte_peq)
        y = 64
        for d in self.itens:
            n, q = self._exibidos[d["nome"]], d["quantidade"]
            completo = n >= q
            slot = pygame.Rect(20, y - 4, 28, 28)            # quadradinho de inventário
            self._slots[d["nome"]] = slot.center              # o voo mira aqui
            pulo = self._pulos.get(d["nome"], 0)
            cresce = int(8 * math.sin(math.pi * pulo / 0.35)) if pulo else 0
            caixa = slot.inflate(cresce, cresce)
            if pulo:                                          # clarão quando o item chega
                brilho = pygame.Surface((caixa.w + 16, caixa.h + 16), pygame.SRCALPHA)
                pygame.draw.rect(brilho, cor_visivel(d["cor"], self.cor) + (int(150 * pulo / 0.35),), brilho.get_rect(), border_radius=9)
                tela.blit(brilho, (caixa.x - 8, caixa.y - 8))
            pygame.draw.rect(tela, (70, 76, 96) if not completo else (40, 80, 50), caixa, border_radius=5)
            pygame.draw.rect(tela, self.cor if completo else (110, 116, 140), caixa, 1, border_radius=5)
            img = icone(d, 24 + cresce)
            tela.blit(img, img.get_rect(center=caixa.center))
            if d["nome"] in self._completos:                  # estrelinhas e "COMPLETO!"
                t = self._completos[d["nome"]]
                for k in range(4):
                    ang = self._relogio * 4 + k * math.pi / 2
                    estrela(tela, slot.centerx + 17 * math.cos(ang), slot.centery + 14 * math.sin(ang), 3, AMARELO)
                img_c = self.fonte_etiqueta.render("COMPLETO!", True, VERDE)
                img_c.set_alpha(int(255 * min(1.0, t / 0.4)))
                tela.blit(img_c, (larg + 16, y + 2 - int(10 * (1.4 - t))))
            nome, k = d["nome"], len(d["nome"])
            while self.fonte_peq.size(nome)[0] > larg - 100 and k > 4:   # nome comprido: corta com "..."
                k -= 1
                nome = d["nome"][:k].rstrip() + "..."
            self.texto(tela, nome, (56, y + 3), CINZA if completo else BRANCO, self.fonte_peq)
            cor_n = VERDE if completo else BRANCO
            self.texto(tela, f"{min(n, q)}/{q}", (larg - 8, y + 3), cor_n, self.fonte_peq, "topright")
            if completo:                                    # risquinho de "feito"
                pygame.draw.lines(tela, VERDE, False, [(larg - 46, y + 10), (larg - 42, y + 14), (larg - 35, y + 5)], 2)
            y += 30
        pygame.draw.line(tela, (60, 64, 80), (22, y + 2), (larg, y + 2))
        estrela(tela, 30, y + 16, 8, self.cor)
        self.texto(tela, f"{self._pontos_exibidos} pontos", (44, y + 9), self.cor, self.fonte)
        exibidos = sum(min(self._exibidos[d["nome"]], d["quantidade"]) for d in self.itens)
        self.texto(tela, f"{exibidos}/{self.total} itens", (larg - 8, y + 10), CINZA, self.fonte_peq, "topright")
        # estrelas: quantas já tem e quantos itens faltam para a próxima
        n = estrelas_por_itens(exibidos, self.total)
        pulo = 1 + 0.35 * math.sin(math.pi * min(1.0, (1.6 - self._estrela_nova) / 0.5)) if self._estrela_nova else 1
        for k in range(3):
            r = int(9 * pulo) if (self._estrela_nova and k == n - 1) else 9
            estrela_hud(tela, 32 + k * 22, y + 40, r, k < n)
        if n < 3:
            falta = itens_para_estrela(n + 1, self.total) - exibidos
            self.texto(tela, f"+{falta} p/ próxima", (98, y + 33), CINZA, self.fonte_peq)
        else:
            self.texto(tela, "3 estrelas!", (98, y + 33), AMARELO, self.fonte_peq)
        self.texto(tela, "I: esconder", (larg - 8, y + 33), (110, 116, 140), self.fonte_peq, "topright")

    def desenhar_desconfianca(self, tela):
        v = self._barra
        cor = VERDE if v < 50 else AMARELO if v < 75 else VERMELHO
        perigo = v >= 75
        larg_barra = 210
        caixa = pygame.Rect(LARGURA - larg_barra - 66, 10, larg_barra + 56, 54)
        borda = VERMELHO + (int(120 + 120 * abs(math.sin(self._relogio * 6))),) if perigo else (90, 96, 120, 120)
        painel(tela, caixa, borda=borda)
        olho(tela, caixa.x + 20, caixa.y + 33, cor)
        self.texto(tela, "DESCONFIANÇA", (caixa.x + 38, caixa.y + 8), BRANCO, self.fonte_peq)
        self.texto(tela, f"{int(round(v))}%", (caixa.right - 10, caixa.y + 8), cor, self.fonte_peq, "topright")
        barra = pygame.Rect(caixa.x + 38, caixa.y + 26, larg_barra, 16)
        pygame.draw.rect(tela, (40, 30, 34), barra, border_radius=5)
        cheio = int(larg_barra * v / 100)
        if cheio > 0:
            pygame.draw.rect(tela, cor, (barra.x, barra.y, cheio, barra.h), border_radius=5)
            pygame.draw.rect(tela, tuple(min(255, c + 60) for c in cor), (barra.x + 2, barra.y + 2, max(cheio - 4, 0), 4), border_radius=2)
        for k in (50, 75):                                   # marquinhas dos níveis
            x = barra.x + larg_barra * k // 100
            pygame.draw.line(tela, (12, 14, 22), (x, barra.y), (x, barra.bottom - 1), 2)
        pygame.draw.rect(tela, (200, 200, 210), barra, 1, border_radius=5)
        if self._pisca > 0:                                  # brilho quando a barra pula
            brilho = pygame.Surface((barra.w + 12, barra.h + 12), pygame.SRCALPHA)
            pygame.draw.rect(brilho, VERMELHO + (int(200 * self._pisca / 0.6),), brilho.get_rect(), 3, border_radius=8)
            tela.blit(brilho, (barra.x - 6, barra.y - 6))
        if perigo and int(self._relogio * 3) % 2 == 0:
            self.texto(tela, "CUIDADO!", (caixa.centerx + 14, caixa.bottom + 4), VERMELHO, self.fonte_titulo, "midtop")

    def desenhar_andar(self, tela):
        if self._tempo_andar <= 0 or self._tempo_intro > 0:
            return
        a = min(1.0, (2.6 - self._tempo_andar) / 0.3, self._tempo_andar / 0.6)
        img = self.fonte_grande.render(self._andar, True, BRANCO)
        faixa = pygame.Surface((max(img.get_width() + 120, 360), 64), pygame.SRCALPHA)
        faixa.fill(FUNDO + (190,))
        pygame.draw.line(faixa, self.cor, (0, 0), (faixa.get_width(), 0), 2)
        pygame.draw.line(faixa, self.cor, (0, 63), (faixa.get_width(), 63), 2)
        faixa.blit(img, img.get_rect(center=(faixa.get_width() // 2, 32)))
        faixa.set_alpha(int(255 * a))
        tela.blit(faixa, faixa.get_rect(center=(LARGURA // 2, int(ALTURA * 0.4))))

    def desenhar_dica(self, tela):
        if not self._dica:
            return
        tecla, texto = self._dica
        img_t = self.fonte_peq.render(tecla, True, FUNDO)
        img = self.fonte.render(texto, True, BRANCO)
        tecla_r = pygame.Rect(0, 0, img_t.get_width() + 14, 22)
        largura = tecla_r.w + 10 + img.get_width() + 24
        caixa = pygame.Rect(0, 0, largura, 34)
        caixa.midbottom = (LARGURA // 2, ALTURA - 44)
        painel(tela, caixa, 210)
        tecla_r.midleft = (caixa.x + 12, caixa.centery)
        pygame.draw.rect(tela, BRANCO, tecla_r, border_radius=4)
        tela.blit(img_t, img_t.get_rect(center=tecla_r.center))
        tela.blit(img, img.get_rect(midleft=(tecla_r.right + 10, caixa.centery)))
        if self._busca is not None:
            barra = pygame.Rect(caixa.x + 12, caixa.bottom + 6, caixa.w - 24, 8)
            pygame.draw.rect(tela, (40, 44, 60), barra, border_radius=4)
            pygame.draw.rect(tela, VERDE, (barra.x, barra.y, int(barra.w * max(0, min(1, self._busca))), barra.h), border_radius=4)

    def desenhar_mensagem(self, tela):
        if not self.mensagens:
            return
        m = self.mensagens[0]
        a = m.opacidade()
        cor = tuple(m.cor)
        largura = 560
        x_txt = 92 if m.icone else 24
        selo = self.fonte_titulo.render(f"+{m.pontos}", True, FUNDO) if m.pontos else None
        largura_txt = largura - x_txt - (selo.get_width() + 40 if selo else 20)
        linhas = quebrar_linhas(self.fonte, f'"{m.texto}"', largura_txt)[:2]
        alt = max(56 + 20 * len(linhas) + 14, 92)

        s = pygame.Surface((largura + 6, alt + 6), pygame.SRCALPHA)
        pygame.draw.rect(s, (0, 0, 0, 110), (6, 6, largura, alt), border_radius=12)          # sombra
        pygame.draw.rect(s, (20, 23, 34, 240), (0, 0, largura, alt), border_radius=12)       # fundo
        pygame.draw.rect(s, (32, 36, 52, 240), (0, 0, largura, alt // 2), border_top_left_radius=12,
                         border_top_right_radius=12)                                          # brilho em cima
        pygame.draw.rect(s, cor + (255,), (0, 0, 7, alt), border_top_left_radius=12, border_bottom_left_radius=12)
        pygame.draw.rect(s, cor + (150,), (0, 0, largura, alt), 1, border_radius=12)

        if m.icone:                                     # ícone num quadradinho
            caixa = pygame.Rect(20, (alt - 60) // 2 - 2, 60, 60)
            pygame.draw.rect(s, (52, 58, 78, 255), caixa, border_radius=10)
            pygame.draw.rect(s, cor + (220,), caixa, 2, border_radius=10)
            img = icone(m.icone, 48)
            s.blit(img, img.get_rect(center=caixa.center))

        y = 12
        if m.rotulo:                                    # etiqueta pequena: o que aconteceu
            s.blit(self.fonte_etiqueta.render(m.rotulo, True, cor), (x_txt, y))
            y += 17
        s.blit(self.fonte_titulo.render(m.titulo, True, BRANCO), (x_txt, y))
        y += 24
        for linha in linhas:                            # a piada, entre aspas e mais suave
            s.blit(self.fonte.render(linha, True, (196, 202, 218)), (x_txt, y))
            y += 20

        if selo:                                        # selinho dos pontos
            r = pygame.Rect(0, 0, selo.get_width() + 22, 30)
            r.topright = (largura - 14, 14)
            pygame.draw.rect(s, cor + (255,), r, border_radius=15)
            s.blit(selo, selo.get_rect(center=r.center))

        resto = max(0.0, 1 - m.tempo / m.DURACAO)       # linha de tempo encolhendo
        pygame.draw.rect(s, cor + (200,), (14, alt - 6, int((largura - 28) * resto), 3), border_radius=2)

        s.set_alpha(int(255 * a))
        sobe = int(14 * (1 - min(1.0, m.tempo / 0.25)))
        tela.blit(s, s.get_rect(midbottom=(LARGURA // 2 + 3, ALTURA - 92 + sobe)))

    def desenhar_aviso(self, tela):
        if self._tempo_aviso <= 0:
            return
        img = self.fonte.render(self._aviso, True, (255, 240, 200))
        caixa = img.get_rect(midtop=(LARGURA // 2, 14)).inflate(28, 14)
        painel(tela, caixa, 220, borda=self.cor + (180,))
        tela.blit(img, img.get_rect(center=caixa.center))

    def desenhar_intro(self, tela):
        """Tela de abertura da fase: empresa, nome, subtítulo, objetivo e dificuldade."""
        if self._tempo_intro <= 0:
            return
        passado = self.DURACAO_INTRO - self._tempo_intro
        a = max(0.0, min(1.0, passado / 0.4, self._tempo_intro / 0.6))
        escuro = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        escuro.fill((0, 0, 0, int(170 * a)))
        tela.blit(escuro, (0, 0))

        cartao = pygame.Surface((620, 300), pygame.SRCALPHA)
        w, h = cartao.get_size()
        pygame.draw.rect(cartao, FUNDO + (235,), (0, 0, w, h), border_radius=14)
        pygame.draw.rect(cartao, self.cor, (0, 0, w, h), 3, border_radius=14)
        pygame.draw.rect(cartao, self.cor, (0, 0, w, 8), border_top_left_radius=14, border_top_right_radius=14)

        def centro(img, y):
            cartao.blit(img, img.get_rect(midtop=(w // 2, y)))

        # nome da empresa com letras espaçadas
        letras = [self.fonte_titulo.render(ch, True, self.cor) for ch in self.etiqueta]
        total = sum(l.get_width() for l in letras) + 4 * (len(letras) - 1)
        x = (w - total) // 2
        for l in letras:
            cartao.blit(l, (x, 28))
            x += l.get_width() + 4
        # o título "entra" crescendo um pouquinho
        img = self.fonte_enorme.render(self.titulo, True, BRANCO)
        escala = 0.9 + 0.1 * min(1.0, passado / 0.4)
        img = pygame.transform.smoothscale(img, (int(img.get_width() * escala), int(img.get_height() * escala)))
        centro(img, 58)
        if self.subtitulo:
            centro(self.fonte_grande.render(self.subtitulo, True, CINZA), 118)
        pygame.draw.line(cartao, (70, 76, 96), (60, 168), (w - 60, 168))
        y = 180
        for linha in quebrar_linhas(self.fonte, self.objetivo, w - 100)[:2]:
            centro(self.fonte.render(linha, True, BRANCO), y)
            y += 22
        # regra das estrelas: 1/3 dos itens, 2/3 dos itens, todos
        x = w // 2 - 230
        for k, rotulo in enumerate(("1/3 dos itens", "2/3 dos itens", "todos")):
            bx = x + k * 160
            for j in range(k + 1):
                estrela_hud(cartao, bx + 10 + j * 16, 259, 7, True)
            cartao.blit(self.fonte_peq.render(rotulo, True, CINZA), (bx + 22 + k * 16, 252))
        cartao.set_alpha(int(255 * a))
        tela.blit(cartao, cartao.get_rect(center=(LARGURA // 2, ALTURA // 2 - 10)))

    # ------------------------------------------------------------------ animações da coleta
    def desenhar_voos(self, tela):
        for voo in self._voos:
            if self.lista_visivel:
                destino = self._slots.get(voo.item["nome"], (34, 70))
            else:
                destino = getattr(self, "_centro_selo", (60, 26))
            for k in (3, 2, 1):                                   # rastro
                voo.tempo -= 0.04 * k
                x, y, t = voo.posicao(destino)
                voo.tempo += 0.04 * k
                if voo.tempo - 0.04 * k > 0:
                    sombra = icone(voo.item, 36)
                    sombra = sombra.copy()
                    sombra.set_alpha(50 * (4 - k))
                    tela.blit(sombra, sombra.get_rect(center=(int(x), int(y))))
            x, y, t = voo.posicao(destino)
            tam = int(52 - 28 * t)                                # encolhe chegando na lista
            brilho = pygame.Surface((tam * 2, tam * 2), pygame.SRCALPHA)
            for r, al in ((tam, 40), (int(tam * 0.75), 70)):
                pygame.draw.circle(brilho, cor_visivel(voo.item.get("cor", AMARELO), self.cor) + (al,), (tam, tam), r)
            tela.blit(brilho, brilho.get_rect(center=(int(x), int(y))))
            img = icone(voo.item, tam)
            tela.blit(img, img.get_rect(center=(int(x), int(y))))

    def desenhar_flutuantes(self, tela):
        for f in self._flutuantes:
            t = f.tempo / f.DURACAO
            img = self.fonte_grande.render(f.texto, True, f.cor)
            contorno = self.fonte_grande.render(f.texto, True, FUNDO)
            x, y = f.pos[0], f.pos[1] - 30 - int(50 * t)
            alpha = int(255 * min(1.0, (1 - t) / 0.4))
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                contorno.set_alpha(alpha)
                tela.blit(contorno, contorno.get_rect(center=(x + dx, y + dy)))
            img.set_alpha(alpha)
            tela.blit(img, img.get_rect(center=(x, y)))

    def desenhar_raro(self, tela):
        if not self._raro:
            return
        item, t = self._raro["item"], self._raro["tempo"]
        a = min(1.0, t / 0.25, (self.DURACAO_RARO - t) / 0.3)
        cor = cor_visivel(item.get("cor", AMARELO), AMARELO)
        escuro = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        escuro.fill((0, 0, 0, int(150 * a)))
        tela.blit(escuro, (0, 0))
        cx, cy = LARGURA // 2, ALTURA // 2 - 20
        # raios de luz girando atrás do ícone
        raios = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        for k in range(12):
            ang = t * 0.8 + k * math.pi / 6
            pontas = [(cx, cy),
                      (cx + 260 * math.cos(ang - 0.11), cy + 260 * math.sin(ang - 0.11)),
                      (cx + 260 * math.cos(ang + 0.11), cy + 260 * math.sin(ang + 0.11))]
            pygame.draw.polygon(raios, cor + (int(70 * a),), pontas)
        tela.blit(raios, (0, 0))
        pygame.draw.circle(tela, cor, (cx, cy), int(64 * a), 3)
        # ícone entra com um "pulinho" (passa do tamanho e volta)
        e = min(1.0, t / 0.35)
        pulo = 1 + 0.25 * math.sin(math.pi * e) if e < 1 else 1
        tam = max(8, int(104 * e * pulo))
        img = icone(item, tam)
        tela.blit(img, img.get_rect(center=(cx, cy)))
        for k in range(6):                                        # faíscas em volta
            ang = -t * 2 + k * math.pi / 3
            estrela(tela, cx + 92 * math.cos(ang), cy + 92 * math.sin(ang), 6, AMARELO)
        titulo = self.fonte_enorme.render("ITEM RARO!", True, AMARELO)
        titulo.set_alpha(int(255 * a))
        tela.blit(titulo, titulo.get_rect(center=(cx, cy - 110)))
        nome = self.fonte_grande.render(item["nome"], True, BRANCO)
        nome.set_alpha(int(255 * a))
        tela.blit(nome, nome.get_rect(center=(cx, cy + 96)))
        pts = self.fonte_titulo.render(f"+{item.get('pontos', 0)} pontos", True, cor)
        pts.set_alpha(int(255 * a))
        tela.blit(pts, pts.get_rect(center=(cx, cy + 130)))

    def desenhar_tudo_coletado(self, tela):
        if self._tempo_tudo <= 0 or self._raro or self._voos:
            return
        t = 3.2 - self._tempo_tudo
        a = min(1.0, t / 0.3, self._tempo_tudo / 0.5)
        faixa = pygame.Surface((LARGURA, 110), pygame.SRCALPHA)
        faixa.fill(FUNDO + (215,))
        pygame.draw.line(faixa, self.cor, (0, 0), (LARGURA, 0), 3)
        pygame.draw.line(faixa, self.cor, (0, 107), (LARGURA, 107), 3)
        img = self.fonte_enorme.render("TUDO COLETADO!", True, self.cor)
        faixa.blit(img, img.get_rect(center=(LARGURA // 2, 42)))
        sub = self.fonte_grande.render(self.mensagem_final, True, BRANCO)
        faixa.blit(sub, sub.get_rect(center=(LARGURA // 2, 84)))
        faixa.set_alpha(int(255 * a))
        r = faixa.get_rect(center=(LARGURA // 2, int(ALTURA * 0.42)))
        tela.blit(faixa, r)
        for k in range(14):                                       # estrelinhas acima e abaixo da faixa
            x = (k * 71 + 30) % LARGURA
            sobe = int((t * 40 + k * 13) % 50)
            y = r.top - 8 - sobe if k % 2 == 0 else r.bottom + 8 + sobe
            estrela(tela, x, y, 5, AMARELO if k % 3 else self.cor)

    # ------------------------------------------------------------------ resultado e rua
    def mostrar_resultado(self, titulo, estrelas, achados, total, pontos, recorde=0, pega=False):
        """Tela de estrelas quando a jogadora sai da mansão (ou é pega)."""
        self.resultado = {"titulo": titulo, "estrelas": estrelas, "achados": achados, "total": total,
                          "pontos": pontos, "recorde": recorde, "pega": pega, "tempo": 0.0}

    def fechar_resultado(self):
        self.resultado = None

    def desenhar_resultado(self, tela):
        r = self.resultado
        if not r:
            return
        t = r["tempo"]
        a = min(1.0, t / 0.3)
        escuro = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        escuro.fill((0, 0, 0, int(185 * a)))
        tela.blit(escuro, (0, 0))
        w, h = 560, 360
        cartao = pygame.Surface((w, h), pygame.SRCALPHA)
        cor = VERMELHO if r["pega"] else self.cor
        pygame.draw.rect(cartao, FUNDO + (240,), (0, 0, w, h), border_radius=16)
        pygame.draw.rect(cartao, cor, (0, 0, w, h), 3, border_radius=16)

        def centro(img, y):
            cartao.blit(img, img.get_rect(midtop=(w // 2, y)))

        centro(self.fonte_etiqueta.render(self.etiqueta or "", True, cor), 22)
        topo = "VOCÊ FOI PEGA!" if r["pega"] else "SAIU DA MANSÃO"
        centro(self.fonte_grande.render(topo, True, VERMELHO if r["pega"] else BRANCO), 42)
        centro(self.fonte_titulo.render(r["titulo"], True, CINZA), 82)
        # estrelas aparecem uma por uma, com um pulinho
        for k in range(3):
            inicio = 0.5 + k * 0.45
            cheia = k < r["estrelas"] and t >= inicio
            e = min(1.0, max(0.0, (t - inicio) / 0.3)) if k < r["estrelas"] else 1.0
            raio = int(34 * (1 + 0.4 * math.sin(math.pi * e))) if cheia and e < 1 else 34
            cx = w // 2 + (k - 1) * 96
            if cheia:
                brilho = pygame.Surface((140, 140), pygame.SRCALPHA)
                pygame.draw.circle(brilho, (255, 206, 60, 60), (70, 70), 60)
                cartao.blit(brilho, (cx - 70, 170 - 70))
            estrela_hud(cartao, cx, 170, raio, cheia)
        linha = f"{r['achados']} de {r['total']} itens  ·  {r['pontos']} pontos"
        centro(self.fonte.render(linha, True, BRANCO), 230)
        if r["pega"]:
            sub, cor_sub = "Pega no flagra: nenhuma estrela desta vez.", VERMELHO
        elif r["estrelas"] > r["recorde"]:
            sub, cor_sub = "NOVO RECORDE!", AMARELO
        else:
            sub, cor_sub = f"Seu recorde: {r['recorde']} de 3 estrelas", CINZA
        centro(self.fonte_titulo.render(sub, True, cor_sub), 262)
        centro(self.fonte_peq.render("ENTER: voltar para a rua", True, (150, 156, 176)), h - 40)
        cartao.set_alpha(int(255 * a))
        tela.blit(cartao, cartao.get_rect(center=(LARGURA // 2, ALTURA // 2)))

    def desenhar_rua(self, tela, titulo, estrelas_total, estrelas_max):
        """Painel da rua: nome da rua e todas as estrelas conquistadas."""
        caixa = pygame.Rect(10, 10, 300, 62)
        painel(tela, caixa, borda=(255, 206, 60, 140))
        self.texto(tela, titulo, (22, 16), BRANCO, self.fonte_titulo)
        estrela_hud(tela, 32, 50, 9, True)
        self.texto(tela, f"{estrelas_total} de {estrelas_max} estrelas", (48, 42), AMARELO, self.fonte)
        self.desenhar_dica(tela)
        self.desenhar_aviso(tela)
        self._dica = None
