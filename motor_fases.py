# motor_fases.py
# Motor das mansões (veio do testador do grupo, testar_mapas.py): mapa, jogadora, NPCs com
# rotas, câmeras, esconderijos, itens sorteados, elevador/escada e desconfiança.
# Quem roda o jogo completo é o jogar.py (rua + mansões + HUD + estrelas).
#
# Também dá para rodar este arquivo sozinho, como o testador antigo:  python motor_fases.py
#
# Controles:
#   WASD / setas  andar            ESPAÇO (segurar)  revistar gaveta/armário
#   E / Q         subir / descer (no elevador ou no pé da escada)
#   TAB           teto nas salas   F1  modo depuração (paredes, câmeras, rotas)
#   F2            próxima fase     F3  reiniciar a fase     F4  imortal (desconfiança não sobe)
#   ESC           sair

import math
import os
import random

import pygame

from dados.dados_fases import FASES, VAZIO, FALAS, DESCONFIANCA, ALCANCE_VISAO, VELOCIDADE_NPC
from mapa import Andar

PASTA = os.path.dirname(os.path.abspath(__file__))
LARGURA, ALTURA = 1280, 720
FPS = 60


def caminho(*partes):
    return os.path.join(PASTA, *partes)


# ============================================================================ animação LPC
class AnimacaoLPC:
    """Recorta a animação de andar (4 direções x 9 quadros) de um PNG do LPC Generator."""
    LINHAS = {"cima": 0, "esquerda": 1, "baixo": 2, "direita": 3}

    def __init__(self, nome_arquivo, cor_reserva=(235, 80, 170)):
        self.quadros = None
        arquivo = caminho("sprites", nome_arquivo + ".png") if nome_arquivo else None
        if arquivo and os.path.exists(arquivo):
            folha = pygame.image.load(arquivo).convert_alpha()
            largura, altura = folha.get_size()
            inicio = 0 if altura <= 4 * 64 else 8          # folha completa: andar fica nas linhas 8 a 11
            self.quadros = {}
            for direcao, linha in self.LINHAS.items():
                self.quadros[direcao] = [folha.subsurface(pygame.Rect(c * 64, (inicio + linha) * 64, 64, 64))
                                         for c in range(9)]
        else:
            if nome_arquivo:
                print("Sprite não encontrado (vou usar uma bolinha):", nome_arquivo)
            self.bolinha = pygame.Surface((34, 34), pygame.SRCALPHA)
            pygame.draw.circle(self.bolinha, cor_reserva, (17, 17), 16)
            pygame.draw.circle(self.bolinha, (255, 255, 255), (17, 17), 16, 3)

    def imagem(self, direcao, quadro):
        if self.quadros is None:
            return self.bolinha
        return self.quadros[direcao][quadro]


class Personagem:
    """Base da jogadora e dos NPCs: caixa de colisão nos pés + animação."""
    def __init__(self, x, y, animacao):
        self.rect = pygame.Rect(0, 0, 22, 14)
        self.rect.center = (int(x), int(y))
        self.anim = animacao
        self.direcao = "baixo"
        self.quadro = 0
        self.tempo = 0.0

    def animar(self, dt, dx, dy):
        if abs(dx) > abs(dy):
            self.direcao = "direita" if dx > 0 else "esquerda"
        elif dy != 0:
            self.direcao = "baixo" if dy > 0 else "cima"
        if dx or dy:
            self.tempo += dt
            self.quadro = 1 + int(self.tempo * 10) % 8
        else:
            self.tempo = 0
            self.quadro = 0

    def desenhar(self, tela, camera):
        img = self.anim.imagem(self.direcao, self.quadro)
        pos = img.get_rect(midbottom=(self.rect.centerx - camera[0], self.rect.bottom + 4 - camera[1]))
        tela.blit(img, pos)


class Jogadora(Personagem):
    VELOCIDADE = 170

    def mover(self, dt, teclas, paredes):
        dx = (teclas[pygame.K_d] or teclas[pygame.K_RIGHT]) - (teclas[pygame.K_a] or teclas[pygame.K_LEFT])
        dy = (teclas[pygame.K_s] or teclas[pygame.K_DOWN]) - (teclas[pygame.K_w] or teclas[pygame.K_UP])
        self.animar(dt, dx, dy)
        passo = self.VELOCIDADE * dt * (0.7071 if dx and dy else 1)
        self.rect.x += round(dx * passo)
        for p in paredes:
            if self.rect.colliderect(p):
                if dx > 0:
                    self.rect.right = p.left
                elif dx < 0:
                    self.rect.left = p.right
        self.rect.y += round(dy * passo)
        for p in paredes:
            if self.rect.colliderect(p):
                if dy > 0:
                    self.rect.bottom = p.top
                elif dy < 0:
                    self.rect.top = p.bottom


class NPC(Personagem):
    """Segue a rota do mapa. Rota fechada (último ponto = primeiro) dá voltas; aberta vai e volta."""
    def __init__(self, quem, pontos, animacao):
        super().__init__(pontos[0][0], pontos[0][1], animacao)
        self.quem = quem
        self.pontos = pontos
        self.fechada = len(pontos) > 2 and pontos[0] == pontos[-1]
        self.alvo = 1
        self.sentido = 1
        self.velocidade = VELOCIDADE_NPC.get(quem, 60)
        self.fala = ""
        self.tempo_fala = 0.0
        self.espera_fala = random.uniform(2, 5)
        self.x, self.y = float(pontos[0][0]), float(pontos[0][1])

    def atualizar(self, dt):
        tx, ty = self.pontos[self.alvo]
        vx, vy = tx - self.x, ty - self.y
        dist = math.hypot(vx, vy)
        passo = self.velocidade * dt
        if dist <= passo:
            self.x, self.y = tx, ty
            self.proximo_alvo()
            self.animar(dt, vx, vy)
        else:
            self.x += vx / dist * passo
            self.y += vy / dist * passo
            self.animar(dt, vx, vy)
        self.rect.center = (round(self.x), round(self.y))
        if self.tempo_fala > 0:
            self.tempo_fala -= dt

    def proximo_alvo(self):
        if len(self.pontos) < 2:
            return
        if self.fechada:
            self.alvo = (self.alvo + 1) % len(self.pontos)
            return
        if not 0 <= self.alvo + self.sentido < len(self.pontos):
            self.sentido *= -1
        self.alvo += self.sentido

    def falar(self, texto):
        self.fala = texto
        self.tempo_fala = 3.5


# ============================================================================ itens
class Item:
    def __init__(self, dados):
        self.nome = dados["nome"]
        self.tipo = dados["tipo"]
        self.pontos = dados["pontos"]
        self.cor = dados["cor"]
        self.mensagem = random.choice(dados["mensagens"])


def icone_item(cor, tipo):
    s = pygame.Surface((26, 26), pygame.SRCALPHA)
    if tipo == "raro":
        pygame.draw.circle(s, cor, (13, 13), 12)
        pygame.draw.circle(s, (255, 255, 255), (13, 13), 12, 2)
    else:
        pygame.draw.rect(s, cor, (3, 2, 20, 22), border_radius=4)
        pygame.draw.rect(s, (255, 255, 255), (3, 2, 20, 22), 2, border_radius=4)
    return s


# ============================================================================ testador
class Testador:
    def __init__(self):
        pygame.init()
        self.tela = pygame.display.set_mode((LARGURA, ALTURA))
        pygame.display.set_caption("Operação Bilionário · testador de mapas")
        self.relogio = pygame.time.Clock()
        self.fonte = pygame.font.Font(None, 24)
        self.fonte_peq = pygame.font.Font(None, 20)
        self.fonte_grande = pygame.font.Font(None, 44)
        icone = caminho("sprites", "revistado.png")
        self.revistado = pygame.image.load(icone).convert_alpha() if os.path.exists(icone) else None
        self.rodando = True
        self.depurar = False
        self.teto = False
        self.imortal = False
        self.indice_fase = 0
        self.carregar_fase()

    # ------------------------------------------------------------ carregar
    def carregar_fase(self):
        self.fase = FASES[self.indice_fase]
        self.andares = {}
        for nome in self.fase["andares"]:
            arquivo = caminho("mapas", nome)
            if os.path.exists(arquivo + ".png") and os.path.exists(arquivo + ".tmj"):
                self.andares[nome] = Andar(arquivo)
            else:
                print("Andar não encontrado:", nome)
        self.ordem = [n for n in self.fase["andares"] if n in self.andares]
        self.nome_andar = self.fase["andar_inicial"]
        self.andar = self.andares[self.nome_andar]

        self.anim_jogadora = AnimacaoLPC(self.fase["jogadora"])
        self.anims_npc = {quem: AnimacaoLPC(arq, cor_reserva=(255, 180, 0)) for quem, arq in self.fase["npcs"].items()}
        x, y = self.andar.inicio or self.andar.elevador.center
        self.jogadora = Jogadora(x, y, self.anim_jogadora)
        self.criar_npcs()

        porta = self.fase.get("porta_elevador")
        arquivo_porta = caminho("sprites", (porta or "") + ".png")
        self.quadros_porta = None
        if porta and os.path.exists(arquivo_porta):
            folha = pygame.image.load(arquivo_porta).convert_alpha()
            self.quadros_porta = [folha.subsurface(pygame.Rect(i * 80, 0, 80, 96)) for i in range(6)]

        self.sortear_itens()
        self.coletados = {d["nome"]: 0 for d in self.fase["itens"]}
        self.pontos = 0
        self.entregues = 0
        self.desconfianca = 0.0
        self.mensagem, self.tempo_mensagem = f"{self.fase['nome']} · pegue tudo e não seja vista!", 4.0
        self.busca = None            # (andar, índice do esconderijo, progresso)
        self.transicao = None        # dados da troca de andar em andamento
        self.estado = "jogando"      # jogando / venceu / perdeu
        self.tempo_cameras = 0.0

    def criar_npcs(self):
        self.npcs = {}
        fase_jesen = self.fase.get("fase_jesen")
        for nome, andar in self.andares.items():
            lista = []
            rotas = andar.patrulhas_da_fase(fase_jesen) if fase_jesen else andar.patrulhas
            for pat in rotas:
                quem = pat["quem"]
                if quem not in self.fase["npcs"] and quem != "robo":
                    continue
                anim = self.anims_npc.get(quem) or AnimacaoLPC(None, cor_reserva=(120, 120, 130))
                lista.append(NPC(quem, pat["pontos"], anim))
            self.npcs[nome] = lista

    def sortear_itens(self):
        """Sorteia onde cada item fica: dentro de um esconderijo ou à vista no chão."""
        vagas = []
        for nome, andar in self.andares.items():
            for i in range(len(andar.esconderijos)):
                vagas.append(("esconderijo", nome, i))
            for rect in andar.itens_livres:
                vagas.append(("chao", nome, rect))
        itens = [Item(d) for d in self.fase["itens"] for _ in range(d["quantidade"])]
        random.shuffle(vagas)
        self.conteudo = {}           # (andar, índice) -> Item
        self.no_chao = []            # (andar, rect, Item)
        self.revistados = set()
        for item, vaga in zip(itens, vagas):
            if vaga[0] == "esconderijo":
                self.conteudo[(vaga[1], vaga[2])] = item
            else:
                self.no_chao.append((vaga[1], vaga[2], item))
        self.total_itens = len(itens)

    # ------------------------------------------------------------ eventos
    def tratar_eventos(self):
        try:
            eventos = pygame.event.get()
        except SystemError:                       # bug do pygame 2.6.1 com controles
            return
        for e in eventos:
            if e.type == pygame.QUIT:
                self.rodando = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    self.rodando = False
                elif e.key == pygame.K_F1:
                    self.depurar = not self.depurar
                elif e.key == pygame.K_TAB:
                    self.teto = not self.teto
                elif e.key == pygame.K_F2:
                    self.indice_fase = (self.indice_fase + 1) % len(FASES)
                    self.carregar_fase()
                elif e.key == pygame.K_F3:
                    self.carregar_fase()
                elif e.key == pygame.K_F4:
                    self.imortal = not self.imortal
                    self.avisar("Modo imortal " + ("LIGADO" if self.imortal else "desligado"))
                elif e.key == pygame.K_e and self.estado == "jogando":
                    self.usar_elevador(+1)
                elif e.key == pygame.K_q and self.estado == "jogando":
                    self.usar_elevador(-1)

    def avisar(self, texto, tempo=3.0):
        self.mensagem, self.tempo_mensagem = texto, tempo

    # ------------------------------------------------------------ elevador / escada
    def no_elevador(self):
        return self.andar.elevador is not None and self.jogadora.rect.colliderect(self.andar.elevador)

    def usar_elevador(self, direcao):
        if self.transicao or not self.no_elevador():
            return
        i = self.ordem.index(self.nome_andar) + direcao
        if not 0 <= i < len(self.ordem):
            self.avisar("Não tem andar para lá.")
            return
        self.transicao = {"destino": self.ordem[i], "tempo": 0.0, "fase": "fechando"}

    def atualizar_transicao(self, dt):
        t = self.transicao
        t["tempo"] += dt
        if t["fase"] == "fechando" and t["tempo"] >= 0.45:
            self.nome_andar = t["destino"]
            self.andar = self.andares[self.nome_andar]
            self.jogadora.rect.center = self.andar.elevador.center
            self.busca = None
            t["fase"], t["tempo"] = "abrindo", 0.0
            self.avisar(self.titulo_andar(), 2.5)
        elif t["fase"] == "abrindo" and t["tempo"] >= 0.45:
            self.transicao = None

    def titulo_andar(self):
        return self.andar.titulo or self.nome_andar

    # ------------------------------------------------------------ jogo
    def sala_de(self, ponto):
        for nome, rect in self.andar.salas:
            if rect.collidepoint(ponto):
                return nome
        return None

    def atualizar(self, dt):
        if self.tempo_mensagem > 0:
            self.tempo_mensagem -= dt
        if self.transicao:
            self.atualizar_transicao(dt)
            return
        if self.estado != "jogando":
            return

        teclas = pygame.key.get_pressed()
        buscando = self.atualizar_busca(dt, teclas)
        if not buscando:
            self.jogadora.mover(dt, teclas, self.andar.paredes)

        # itens à vista
        for registro in list(self.no_chao):
            nome, rect, item = registro
            if nome == self.nome_andar and self.jogadora.rect.colliderect(rect.inflate(10, 10)):
                self.no_chao.remove(registro)
                self.pegar(item)

        # entrega
        if self.andar.entrega and self.jogadora.rect.colliderect(self.andar.entrega.inflate(30, 30)):
            carregando = sum(self.coletados.values()) - self.entregues
            if carregando > 0:
                self.entregues += carregando
                self.avisar(f"Entregou {carregando} item(ns) para a Central!")

        # ameaças
        aumento = 0.0
        self.tempo_cameras += dt
        for cam in self.andar.cameras:
            if self.camera_ligada(cam) and self.jogadora.rect.colliderect(cam["rect"]):
                aumento += DESCONFIANCA["camera"]
        sala_jogadora = self.sala_de(self.jogadora.rect.center)
        for npc in self.npcs.get(self.nome_andar, []):
            npc.atualizar(dt)
            dist = math.dist(npc.rect.center, self.jogadora.rect.center)
            alcance = ALCANCE_VISAO.get(npc.quem, 200)
            mesma_sala = self.sala_de(npc.rect.center) == sala_jogadora
            if dist < alcance and (mesma_sala or dist < 90):
                aumento += DESCONFIANCA.get(npc.quem, 25)
                if npc.tempo_fala <= 0:
                    npc.falar(self.fala_de(npc.quem))
            elif dist < 320:
                npc.espera_fala -= dt
                if npc.espera_fala <= 0 and npc.tempo_fala <= 0:
                    npc.falar(self.fala_de(npc.quem))
                    npc.espera_fala = random.uniform(6, 10)
        if aumento and not self.imortal:
            self.desconfianca += aumento * self.fase["velocidade_desconfianca"] * dt
        elif not aumento:
            self.desconfianca = max(0.0, self.desconfianca - 6 * dt)

        if self.desconfianca >= 100:
            self.desconfianca = 100
            self.estado = "perdeu"
        elif sum(self.coletados.values()) == self.total_itens and (self.entregues == self.total_itens or not self.tem_entrega()):
            self.estado = "venceu"

    def tem_entrega(self):
        return any(a.entrega for a in self.andares.values()) and self.fase.get("fase_jesen") != "3b"

    def fala_de(self, quem):
        chave = self.fase["npcs"].get(quem) if quem == "marido" else quem
        return random.choice(FALAS.get(chave, FALAS["seguranca"]))

    def camera_ligada(self, cam):
        ciclo = cam["intervalo"] * 1.6
        deslocamento = (cam["posicao"][0] * 7 + cam["posicao"][1] * 3) % 100 / 100 * ciclo
        return (self.tempo_cameras + deslocamento) % ciclo < cam["intervalo"]

    def esconderijo_perto(self):
        area = self.jogadora.rect.inflate(56, 56)
        for i, e in enumerate(self.andar.esconderijos):
            if (self.nome_andar, i) not in self.revistados and area.colliderect(e["rect"]):
                return i
        return None

    def atualizar_busca(self, dt, teclas):
        i = self.esconderijo_perto()
        if i is None or not teclas[pygame.K_SPACE]:
            self.busca = None
            return False
        if self.busca is None or self.busca[1] != i:
            self.busca = [self.nome_andar, i, 0.0]
        e = self.andar.esconderijos[i]
        self.busca[2] += dt / e["tempo_busca"]
        if self.busca[2] >= 1:
            self.revistados.add((self.nome_andar, i))
            item = self.conteudo.pop((self.nome_andar, i), None)
            if item:
                self.pegar(item)
            else:
                self.avisar(f"{e['nome']}: {random.choice(VAZIO)}")
            self.busca = None
        return True

    def pegar(self, item):
        self.coletados[item.nome] += 1
        self.pontos += item.pontos
        if item.tipo == "raro" and not self.imortal:
            self.desconfianca += 15
        self.avisar(f"{item.nome} (+{item.pontos}): {item.mensagem}", 4.0)

    # ------------------------------------------------------------ desenho
    def camera_pos(self):
        mw, mh = self.andar.imagem.get_size()
        cx = min(max(self.jogadora.rect.centerx - LARGURA // 2, 0), max(mw - LARGURA, 0))
        cy = min(max(self.jogadora.rect.centery - ALTURA // 2, 0), max(mh - ALTURA, 0))
        return cx, cy

    def desenhar(self):
        cam = self.camera_pos()
        ox, oy = cam
        self.tela.fill((10, 10, 14))
        self.tela.blit(self.andar.imagem, (-ox, -oy))

        # áreas das câmeras (quando ligadas)
        for c in self.andar.cameras:
            if self.camera_ligada(c):
                area = c["rect"].move(-ox, -oy)
                s = pygame.Surface(area.size, pygame.SRCALPHA)
                s.fill((255, 40, 40, 38))
                self.tela.blit(s, area.topleft)
                px, py = c["posicao"]
                pygame.draw.circle(self.tela, (255, 40, 40), (px - ox, py - oy), 6)

        # itens à vista
        for nome, rect, item in self.no_chao:
            if nome == self.nome_andar:
                self.tela.blit(icone_item(item.cor, item.tipo), (rect.x + 3 - ox, rect.y + 3 - oy))

        # esconderijos já revistados
        for (nome, i) in self.revistados:
            if nome == self.nome_andar and self.revistado:
                r = self.andar.esconderijos[i]["rect"]
                self.tela.blit(self.revistado, (r.centerx - 16 - ox, r.y - 8 - oy))

        # personagens, de cima para baixo (quem está mais embaixo aparece na frente)
        pessoas = [self.jogadora] + self.npcs.get(self.nome_andar, [])
        for p in sorted(pessoas, key=lambda q: q.rect.bottom):
            p.desenhar(self.tela, cam)

        # porta do elevador / escurecer na escada
        if self.transicao:
            self.desenhar_transicao(cam)

        if self.teto:
            self.desenhar_teto(cam)
        for npc in self.npcs.get(self.nome_andar, []):
            if npc.tempo_fala > 0:
                self.balao(npc.fala, npc.rect.centerx - ox, npc.rect.top - 58 - oy)
        if self.depurar:
            self.desenhar_depuracao(cam)
        self.desenhar_hud()
        pygame.display.flip()

    def desenhar_transicao(self, cam):
        t = self.transicao
        progresso = min(t["tempo"] / 0.45, 1)
        if t["fase"] == "abrindo":
            progresso = 1 - progresso
        if self.quadros_porta:
            quadro = self.quadros_porta[min(5, int(progresso * 5.99))]
            r = self.andar.elevador
            img = pygame.transform.scale(quadro, (r.width + 12, r.height + 40))
            self.tela.blit(img, (r.x - 6 - cam[0], r.y - 34 - cam[1]))
        else:
            escuro = pygame.Surface((LARGURA, ALTURA))
            escuro.fill((0, 0, 0))
            escuro.set_alpha(int(255 * progresso))
            self.tela.blit(escuro, (0, 0))

    def desenhar_teto(self, cam):
        dentro = self.sala_de(self.jogadora.rect.center)
        for nome, rect in self.andar.salas:
            if nome != dentro:
                s = pygame.Surface(rect.size, pygame.SRCALPHA)
                s.fill((12, 10, 18, 215))
                self.tela.blit(s, (rect.x - cam[0], rect.y - cam[1]))

    def desenhar_depuracao(self, cam):
        ox, oy = cam
        for p in self.andar.paredes:
            pygame.draw.rect(self.tela, (255, 60, 60), p.move(-ox, -oy), 1)
        for c in self.andar.cameras:
            pygame.draw.rect(self.tela, (255, 120, 120), c["rect"].move(-ox, -oy), 1)
        for i, e in enumerate(self.andar.esconderijos):
            cor = (120, 120, 120) if (self.nome_andar, i) in self.revistados else (255, 225, 80)
            pygame.draw.rect(self.tela, cor, e["rect"].move(-ox, -oy), 2)
            if (self.nome_andar, i) in self.conteudo:
                pygame.draw.circle(self.tela, (80, 255, 120), (e["rect"].right - ox, e["rect"].y - oy), 6)
        for npc in self.npcs.get(self.nome_andar, []):
            pts = [(x - ox, y - oy) for x, y in npc.pontos]
            if len(pts) > 1:
                pygame.draw.lines(self.tela, (255, 180, 0), False, pts, 2)
        if self.andar.elevador:
            pygame.draw.rect(self.tela, (80, 255, 140), self.andar.elevador.move(-ox, -oy), 2)
        pygame.draw.rect(self.tela, (0, 255, 255), self.jogadora.rect.move(-ox, -oy), 1)

    def balao(self, texto, x, y):
        palavras, linhas, atual = texto.split(), [], ""
        for p in palavras:
            teste = (atual + " " + p).strip()
            if len(teste) > 30:
                linhas.append(atual)
                atual = p
            else:
                atual = teste
        linhas.append(atual)
        imgs = [self.fonte_peq.render(l, True, (20, 20, 30)) for l in linhas]
        w = max(i.get_width() for i in imgs) + 16
        h = sum(i.get_height() for i in imgs) + 12
        caixa = pygame.Rect(0, 0, w, h)
        caixa.midbottom = (x, y)
        caixa.clamp_ip(pygame.Rect(0, 0, LARGURA, ALTURA))
        pygame.draw.rect(self.tela, (255, 255, 255), caixa, border_radius=8)
        pygame.draw.rect(self.tela, (30, 30, 40), caixa, 2, border_radius=8)
        yy = caixa.y + 6
        for img in imgs:
            self.tela.blit(img, (caixa.x + 8, yy))
            yy += img.get_height()

    def texto(self, msg, x, y, cor=(255, 255, 255), fonte=None):
        img = (fonte or self.fonte).render(msg, True, cor)
        self.tela.blit(img, (x, y))
        return img.get_width()

    def desenhar_hud(self):
        painel = pygame.Surface((330, 60 + 26 * len(self.coletados) + 70), pygame.SRCALPHA)
        painel.fill((10, 12, 24, 200))
        self.tela.blit(painel, (10, 10))
        self.texto(self.fase["nome"], 20, 18, (240, 200, 80), self.fonte_peq)
        self.texto(self.titulo_andar(), 20, 38, (190, 200, 230), self.fonte_peq)
        y = 62
        for d in self.fase["itens"]:
            self.tela.blit(icone_item(d["cor"], d["tipo"]), (20, y))
            self.texto(f"{d['nome']}: {self.coletados[d['nome']]}/{d['quantidade']}", 52, y + 5, fonte=self.fonte_peq)
            y += 26
        self.texto(f"Pontos: {self.pontos}", 20, y + 6, (240, 200, 80))
        # barra de desconfiança
        y += 34
        self.texto("Desconfiança", 20, y, (255, 180, 180), self.fonte_peq)
        pygame.draw.rect(self.tela, (60, 30, 30), (130, y, 190, 16), border_radius=4)
        largura = int(190 * self.desconfianca / 100)
        cor = (90, 200, 90) if self.desconfianca < 50 else (230, 180, 40) if self.desconfianca < 80 else (230, 60, 60)
        pygame.draw.rect(self.tela, cor, (130, y, largura, 16), border_radius=4)

        # dicas de ação
        dica = None
        if self.no_elevador():
            dica = "E: subir  ·  Q: descer"
        i = self.esconderijo_perto()
        if i is not None:
            dica = f"Segure ESPAÇO para revistar: {self.andar.esconderijos[i]['nome']}"
        if dica:
            img = self.fonte.render(dica, True, (255, 255, 255))
            fundo = img.get_rect(midbottom=(LARGURA // 2, ALTURA - 60)).inflate(20, 10)
            pygame.draw.rect(self.tela, (15, 15, 30), fundo, border_radius=6)
            self.tela.blit(img, img.get_rect(center=fundo.center))
        if self.busca:
            pygame.draw.rect(self.tela, (40, 40, 60), (LARGURA // 2 - 100, ALTURA - 40, 200, 14), border_radius=4)
            pygame.draw.rect(self.tela, (120, 255, 140), (LARGURA // 2 - 100, ALTURA - 40, int(200 * self.busca[2]), 14), border_radius=4)

        if self.tempo_mensagem > 0:
            img = self.fonte.render(self.mensagem, True, (255, 240, 200))
            fundo = img.get_rect(midtop=(LARGURA // 2, 14)).inflate(24, 12)
            pygame.draw.rect(self.tela, (20, 16, 10), fundo, border_radius=6)
            self.tela.blit(img, img.get_rect(center=fundo.center))

        self.texto("F1 depurar · F2 próxima fase · F3 reiniciar · F4 imortal · TAB teto", 12, ALTURA - 24, (160, 165, 190), self.fonte_peq)
        if self.imortal:
            self.texto("IMORTAL", LARGURA - 90, 14, (120, 255, 140), self.fonte_peq)

        if self.estado != "jogando":
            escuro = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
            escuro.fill((0, 0, 0, 170))
            self.tela.blit(escuro, (0, 0))
            if self.estado == "venceu":
                titulo, sub = "A Central agradece!", f"Fase completa com {self.pontos} pontos · F2 para a próxima fase"
            else:
                titulo, sub = "Querida, por que você está com minha GPU na bolsa?", "Desconfiança no máximo · F3 para tentar de novo"
            img = self.fonte_grande.render(titulo, True, (255, 230, 150))
            self.tela.blit(img, img.get_rect(center=(LARGURA // 2, ALTURA // 2 - 20)))
            img = self.fonte.render(sub, True, (220, 220, 230))
            self.tela.blit(img, img.get_rect(center=(LARGURA // 2, ALTURA // 2 + 24)))

    # ------------------------------------------------------------ laço principal
    def rodar(self):
        while self.rodando:
            dt = min(self.relogio.tick(FPS) / 1000, 0.05)
            self.tratar_eventos()
            self.atualizar(dt)
            self.desenhar()
        pygame.quit()


if __name__ == "__main__":
    Testador().rodar()
