# jogar.py
# O JOGO COMPLETO da Operação Bilionário:
#   - a RUA DOS BILIONÁRIOS: a jogadora começa na rua e entra na mansão que quiser (E na porta)
#   - ESTRELAS em vez de níveis: achou 1/3 dos itens = 1 estrela, 2/3 = 2, todos = 3
#   - saída pela caixa de correio do térreo (E), a qualquer hora; se for pega, 0 estrelas
#   - na porta do Jesen, a pessoa escolhe a personagem (a infiltrada ou a esposa)
#   - o HUD novo, os sons e a música
# Usa o motor_fases.py (mansões), o hud.py, o sons.py e o dados/dados_fases.py.
#
# Rodar (na pasta do projeto):  python jogar.py
#
# Tela inicial: ↑ ↓ / mouse escolher · ENTER confirmar (Jogar, Opções, Créditos, Sair)
# Na rua:      WASD/setas andar · E entrar na mansão · ESC volta para a tela inicial
# Na mansão:   WASD/setas · ESPAÇO revistar · E/Q elevador · E na caixa de correio: sair
#              ESC volta para a rua (sem estrelas) · I tarefas · M som · F1 depurar · F4 imortal
# Apresentação: F2 entra na próxima mansão · F3 reinicia a mansão

import json
import os
import random

import pygame

import motor_fases as T
from motor_fases import Testador, VAZIO, Jogadora, AnimacaoLPC
from dados.dados_fases import MANSOES as MANSOES_DADOS, CREDITOS, CREDITOS_EXTRAS
from mapa import Andar
import hud as H
from hud import HUD
from sons import Sons
from tela_inicial import TelaInicial, TelaOpcoes, TelaCreditos

VELOCIDADE_UNICA = 1.4      # todas as mansões com a mesma dificuldade

# Textos e cores do HUD para cada fase (o dados_fases.py do testador ainda não tem esses campos).
EXTRAS = {
    "Fase 1": {"empresa": "CoinBaixa", "titulo": "Mansão do Braian", "subtitulo": "a esposa",
               "objetivo": "Pegue os segredos cripto do Braian e saia pela caixa de correio.",
               "cor_hud": (247, 147, 26)},
    "Fase 2": {"empresa": "Mita", "titulo": "Mansão do Marcos", "subtitulo": "a esposa",
               "objetivo": "Pegue os segredos do Marcos e saia pela caixa de correio.",
               "cor_hud": (63, 160, 255)},
    "Fase 3A": {"empresa": "NVidro", "titulo": "Mansão do Jesen", "subtitulo": "a infiltrada",
                "objetivo": "Roube as GPUs e as jaquetas do Jesen e saia pela caixa de correio.",
                "cor_hud": (118, 210, 30)},
    "Fase 3B": {"empresa": "NVidro", "titulo": "Mansão do Jesen", "subtitulo": "a esposa",
                "objetivo": "Ache as provas de que o Jesen tem outra e saia pela caixa de correio.",
                "cor_hud": (150, 255, 60)},
}
ICONES = {
    "Documento secreto": "documento.png", "NFT de macaco triste": "macaco_triste.png",
    "Pen drive do Iate 3": "pendrive_iate.png", "Bitcoin original": "bitcoin.png",
    "Senha do Instagram do CR8": "senha_cr8.png", "Relatório dos directs da ex do Marcos": "relatorio_directs.png",
    "Protótipo do Mita Glasses": "mita_glasses.png", "GPU": "gpu.png", "Jaqueta de couro nº 147": "jaqueta_147.png",
    "GPU dourada": "gpu_dourada.png", "Bilhete assinado 'J.'": "bilhete_j.png",
    "Recibo de jantar em Taipei": "recibo_taipei.png", "Jaqueta de couro tamanho P": "jaqueta_p.png",
}
# As mansões da rua: id da porta no mapa da rua -> fases (índices em FASES) que se jogam nela.
# Mais de uma fase = a pessoa escolhe a personagem na porta.
MANSOES = MANSOES_DADOS            # dados/dados_fases.py diz qual porta leva a qual fase
SPRITE_RUA = "infiltrada"   # quem anda pela rua
MENUS = ("titulo", "opcoes", "creditos")


def fase_para_hud(fase):
    """Cópia da fase com os campos que o HUD usa (sem mexer no dados_fases.py)."""
    nova = dict(fase)
    for prefixo, extras in EXTRAS.items():
        if fase["nome"].startswith(prefixo + " "):
            for chave, valor in extras.items():
                nova.setdefault(chave, valor)
    nova["itens"] = [dict(d, icone=d.get("icone", ICONES.get(d["nome"]))) for d in fase["itens"]]
    nova["mensagem_final"] = "Tudo pego! Saia pela caixa de correio para ganhar 3 estrelas."
    return nova


_cache_chao = {}


def icone_no_chao(dados, cor, tipo):
    """Desenho do item caído no chão: brilho na cor do item + o ícone em pixel art."""
    chave = (dados["nome"] if dados else None, tuple(cor), tipo)
    if chave not in _cache_chao:
        s = pygame.Surface((30, 30), pygame.SRCALPHA)
        brilho = H.cor_visivel(cor, (240, 190, 50))
        pygame.draw.ellipse(s, (0, 0, 0, 110), (4, 22, 22, 7))
        pygame.draw.circle(s, brilho + (70,), (15, 14), 14)
        pygame.draw.circle(s, brilho + (140,), (15, 14), 10)
        pygame.draw.circle(s, (255, 255, 255, 200), (15, 14), 14, 1)
        icone = H.icone(dados or {"cor": cor, "tipo": tipo}, 24)
        s.blit(icone, icone.get_rect(center=(15, 14)))
        _cache_chao[chave] = s
    return _cache_chao[chave]


class TestadorComHUD(Testador):
    def __init__(self):
        self.hud = None
        self.modo = "carregando"
        self.melhores = {}          # índice da fase -> melhor número de estrelas
        super().__init__()          # (carrega a fase 0 só para montar tudo; depois vamos para a rua)
        pygame.display.set_caption("Operação Bilionário")
        self.carregar_rua()
        self.tela_cheia = False
        self.menu = TelaInicial()
        self.opcoes = TelaOpcoes(self.menu)
        self.creditos = TelaCreditos(self.menu, CREDITOS, CREDITOS_EXTRAS)
        self.ir_para_titulo()

    # ================================================================== TELA INICIAL
    def ir_para_titulo(self):
        self.modo = "titulo"
        self.sons.iniciar_trilha()

    def acao_menu(self, acao):
        if acao is None:
            return
        if acao == "mover":
            self.sons.tocar("clique")
            return
        self.sons.tocar("atalho")
        if self.modo == "titulo":
            if acao == "jogar":
                self.ir_para_rua()
            elif acao == "opcoes":
                self.modo = "opcoes"
            elif acao == "creditos":
                self.modo = "creditos"
            elif acao == "sair":
                self.rodando = False
        elif self.modo == "opcoes":
            if acao == "som":
                self.sons.alternar_mudo()
            elif acao == "tela_cheia":
                self.alternar_tela_cheia()
            elif acao == "voltar":
                self.modo = "titulo"
        elif self.modo == "creditos":
            self.modo = "titulo"

    def alternar_tela_cheia(self):
        self.tela_cheia = not self.tela_cheia
        modo = (pygame.FULLSCREEN | pygame.SCALED) if self.tela_cheia else 0
        self.tela = pygame.display.set_mode((T.LARGURA, T.ALTURA), modo)

    def desenhar_menus(self):
        if self.modo == "titulo":
            self.menu.desenhar(self.tela)
        elif self.modo == "opcoes":
            self.opcoes.desenhar(self.tela, not self.sons.mudo, self.tela_cheia)
        else:
            self.creditos.desenhar(self.tela)
        pygame.display.flip()

    # ================================================================== RUA
    def carregar_rua(self):
        arquivo = T.caminho("assets", "mapas", "rua")
        self.rua = Andar(arquivo)
        with open(arquivo + ".tmj", encoding="utf-8") as f:
            dados = json.load(f)
        self.portas = []
        for camada in dados["layers"]:
            for o in camada.get("objects", []):
                if (o.get("type") or o.get("class")) == "porta":
                    props = {p["name"]: p["value"] for p in o.get("properties", [])}
                    rect = pygame.Rect(o["x"], o["y"], o["width"], o["height"])
                    self.portas.append({"id": props["mansao"], "rect": rect})
        self.anim_rua = AnimacaoLPC(SPRITE_RUA)
        x, y = self.rua.inicio
        self.jogadora_rua = Jogadora(x, y, self.anim_rua)

    def ir_para_rua(self, porta_id=None):
        self.modo = "rua"
        self.hud.fechar_resultado()
        self.hud.mudar_andar("Rua dos Bilionários")
        if porta_id:                                    # volta na frente da porta da mansão
            porta = next(p for p in self.portas if p["id"] == porta_id)
            self.jogadora_rua.rect.midtop = (porta["rect"].centerx, porta["rect"].bottom + 6)
            self.jogadora_rua.direcao = "baixo"
        self.sons.iniciar_trilha()

    def porta_perto(self):
        area = self.jogadora_rua.rect.inflate(20, 20)
        for p in self.portas:
            if area.colliderect(p["rect"]):
                return p
        return None

    def estrelas_da_mansao(self, porta_id):
        return max(self.melhores.get(i, 0) for i in MANSOES[porta_id]["fases"])

    def entrar(self, porta_id):
        fases = MANSOES[porta_id]["fases"]
        if len(fases) > 1:                              # escolher a personagem
            self.modo = "escolha"
            self.escolha = {"porta": porta_id, "fases": fases, "indice": 0,
                            "sprites": [AnimacaoLPC(T.FASES[i]["jogadora"]).imagem("baixo", 0) for i in fases]}
            return
        self.comecar_fase(fases[0], porta_id)

    def comecar_fase(self, indice, porta_id):
        self.indice_fase = indice
        self.porta_atual = porta_id
        self.modo = "mansao"
        self.carregar_fase()
        self.sons.tocar("elevador")

    def camera_rua(self):
        mw, mh = self.rua.imagem.get_size()
        r = self.jogadora_rua.rect
        cx = min(max(r.centerx - T.LARGURA // 2, 0), max(mw - T.LARGURA, 0))
        cy = min(max(r.centery - T.ALTURA // 2, 0), max(mh - T.ALTURA, 0))
        return cx, cy

    def atualizar_rua(self, dt):
        teclas = pygame.key.get_pressed()
        if self.modo == "rua":
            self.jogadora_rua.mover(dt, teclas, self.rua.paredes)
            p = self.porta_perto()
            if p:
                n = self.estrelas_da_mansao(p["id"])
                self.hud.dica("E", f"Entrar: {MANSOES[p['id']]['titulo']}  ({n}/3 estrelas)")
        self.hud.desconfianca = 0
        self.hud.atualizar(dt)
        self.sons.atualizar_trilha(dt, 0)

    def desenhar_rua(self):
        ox, oy = self.camera_rua()
        self.tela.fill((10, 10, 14))
        self.tela.blit(self.rua.imagem, (-ox, -oy))
        for p in self.portas:                            # estrelas em cima de cada porta
            n = self.estrelas_da_mansao(p["id"])
            cx, cy = p["rect"].centerx - ox, p["rect"].top - 150 - oy
            fundo = pygame.Rect(0, 0, 96, 30)
            fundo.center = (cx, cy)
            H.painel(self.tela, fundo, 200, raio=15)
            H.fileira_estrelas(self.tela, cx, cy, n, r=10)
        self.jogadora_rua.desenhar(self.tela, (ox, oy))
        total = sum(self.melhores.values())
        maximo = 3 * sum(len(m["fases"]) for m in MANSOES.values())
        self.hud.desenhar_rua(self.tela, "Rua dos Bilionários", total, maximo)
        if self.modo == "escolha":
            self.desenhar_escolha()
        self.texto("WASD andar · E entrar · F2 próxima mansão · M som · ESC menu",
                   12, T.ALTURA - 24, (160, 165, 190), self.fonte_peq)
        pygame.display.flip()

    def desenhar_escolha(self):
        """Na porta do Jesen: com qual personagem jogar."""
        escuro = pygame.Surface((T.LARGURA, T.ALTURA), pygame.SRCALPHA)
        escuro.fill((0, 0, 0, 170))
        self.tela.blit(escuro, (0, 0))
        e = self.escolha
        larg = 260 * len(e["fases"]) + 40
        caixa = pygame.Rect(0, 0, larg, 330)
        caixa.center = (T.LARGURA // 2, T.ALTURA // 2)
        H.painel(self.tela, caixa, 235, borda=(118, 210, 30, 255), raio=16)
        titulo = self.fonte_grande.render(MANSOES[e["porta"]]["titulo"], True, (255, 255, 255))
        self.tela.blit(titulo, titulo.get_rect(midtop=(caixa.centerx, caixa.y + 18)))
        sub = self.fonte.render("Com quem você quer entrar?", True, (190, 196, 214))
        self.tela.blit(sub, sub.get_rect(midtop=(caixa.centerx, caixa.y + 58)))
        for k, indice in enumerate(e["fases"]):
            fase = fase_para_hud(T.FASES[indice])
            r = pygame.Rect(caixa.x + 20 + k * 260, caixa.y + 92, 240, 190)
            escolhido = k == e["indice"]
            pygame.draw.rect(self.tela, (40, 46, 62) if escolhido else (26, 30, 42), r, border_radius=12)
            pygame.draw.rect(self.tela, fase["cor_hud"] if escolhido else (80, 86, 106), r, 3 if escolhido else 1, border_radius=12)
            img = e["sprites"][k]
            img = pygame.transform.scale(img, (img.get_width() * 2, img.get_height() * 2))
            self.tela.blit(img, img.get_rect(midtop=(r.centerx, r.y - 6)))
            nome = self.fonte_grande.render(fase["subtitulo"].capitalize(), True, fase["cor_hud"])
            self.tela.blit(nome, nome.get_rect(midtop=(r.centerx, r.y + 116)))
            H.fileira_estrelas(self.tela, r.centerx, r.y + 166, self.melhores.get(indice, 0), r=9)
            tecla = self.fonte_peq.render(str(k + 1), True, (150, 156, 176))
            self.tela.blit(tecla, (r.x + 10, r.y + 8))
        dica = self.fonte_peq.render("← → ou 1/2 escolher · ENTER entrar · ESC voltar", True, (150, 156, 176))
        self.tela.blit(dica, dica.get_rect(midbottom=(caixa.centerx, caixa.bottom - 14)))

    # ================================================================== MANSÃO
    def carregar_fase(self):
        super().carregar_fase()
        self.fase = dict(self.fase, velocidade_desconfianca=VELOCIDADE_UNICA)
        if self.hud is None:
            self.hud = HUD()
            self.sons = Sons()
        fase = fase_para_hud(self.fase)
        self.dados_itens = {d["nome"]: d for d in fase["itens"]}
        por_cor = {(tuple(d["cor"]), d["tipo"]): d for d in fase["itens"]}
        T.icone_item = lambda cor, tipo: icone_no_chao(por_cor.get((tuple(cor), tipo)), cor, tipo)
        self.hud.iniciar_fase(fase)
        self.hud.mudar_andar(self.titulo_andar())
        self.sons.iniciar_trilha()
        self.tempo_mensagem = 0
        self.estrelas_antes = 0
        self.alertou = False
        self.tempo_pega = 0.0

    def criar_npcs(self):
        robo = os.path.join("..", "assets", "imagens", "sprites", "robo")     # (caminho a partir de sprites/)
        if os.path.exists(T.caminho("assets", "imagens", "sprites", "robo.png")):
            self.anims_npc["robo"] = T.AnimacaoLPC(robo)
        super().criar_npcs()

    def avisar(self, texto, tempo=3.0):
        if getattr(self, "hud", None) is None or getattr(self, "silenciar", False):
            return
        if texto.startswith("Entregou"):                # o testador antigo "entregava"; agora a caixa é a saída
            return
        if texto == self.titulo_andar():
            self.hud.mudar_andar(texto)
        else:
            self.hud.avisar(texto, tempo)

    def na_saida(self):
        """A caixa de correio do térreo é a saída da mansão."""
        return self.andar.entrega is not None and self.jogadora.rect.colliderect(self.andar.entrega.inflate(40, 40))

    def achados(self):
        return sum(self.coletados.values())

    def sair_da_mansao(self, pega=False):
        estrelas = 0 if pega else H.estrelas_por_itens(self.achados(), self.total_itens)
        recorde = self.melhores.get(self.indice_fase, 0)
        self.melhores[self.indice_fase] = max(recorde, estrelas)
        self.hud.mostrar_resultado(self.hud.titulo, estrelas, self.achados(), self.total_itens,
                                   self.hud.pontos, recorde, pega)
        self.modo = "resultado"
        self.sons.tocar("derrota" if pega else "vitoria")

    def usar_elevador(self, direcao):
        antes = self.transicao
        super().usar_elevador(direcao)
        if self.transicao and not antes:
            self.sons.tocar("elevador")

    def pegar(self, item):
        self.silenciar = True
        super().pegar(item)
        self.silenciar = False
        ox, oy = self.camera_pos()
        origem = (self.jogadora.rect.centerx - ox, self.jogadora.rect.centery - oy)
        self.hud.item_coletado(self.dados_itens[item.nome], mensagem=item.mensagem, origem=origem)
        self.sons.tocar("raro" if item.tipo == "raro" else "coletar")
        if item.tipo == "raro" and not self.imortal:
            self.sons.tocar("flagrado")

    def atualizar_busca(self, dt, teclas):
        i = self.esconderijo_perto()
        if i is None or not teclas[pygame.K_SPACE]:
            self.busca = None
            return False
        if self.busca is None or self.busca[1] != i:
            self.busca = [self.nome_andar, i, 0.0]
            self.sons.tocar("revistar")
        e = self.andar.esconderijos[i]
        self.busca[2] += dt / e["tempo_busca"]
        if self.busca[2] >= 1:
            self.revistados.add((self.nome_andar, i))
            item = self.conteudo.pop((self.nome_andar, i), None)
            if item:
                self.pegar(item)
            else:
                self.hud.mostrar_mensagem(e["nome"], random.choice(VAZIO))
                self.sons.tocar("vazio")
            self.busca = None
        return True

    # ================================================================== teclas
    def tratar_eventos(self):
        try:
            eventos = pygame.event.get()
        except SystemError:
            return
        for e in eventos:
            if e.type == pygame.QUIT:
                self.rodando = False
            elif e.type == pygame.KEYDOWN:
                self.tecla(e.key)
            elif e.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN) and self.modo in MENUS:
                tela = {"titulo": self.menu, "opcoes": self.opcoes, "creditos": self.creditos}[self.modo]
                self.acao_menu(tela.mouse(e, self.tela))

    def tecla(self, k):
        if k == pygame.K_F11:
            self.alternar_tela_cheia()
            return
        if self.modo in MENUS:
            tela = {"titulo": self.menu, "opcoes": self.opcoes, "creditos": self.creditos}[self.modo]
            self.acao_menu(tela.tecla(k))
            return
        if k == pygame.K_m:
            mudo = self.sons.alternar_mudo()
            self.hud.avisar("Som desligado" if mudo else "Som ligado")
            return
        if k == pygame.K_F2:                            # apresentação: entra na próxima mansão
            proxima = (self.indice_fase + 1) % len(T.FASES) if self.modo != "rua" else self.indice_fase
            porta = next(pid for pid, m in MANSOES.items() if proxima in m["fases"])
            self.comecar_fase(proxima, porta)
            self.sons.tocar("atalho")
            return
        if self.modo == "rua":
            if k == pygame.K_ESCAPE:
                self.ir_para_titulo()
            elif k == pygame.K_e:
                p = self.porta_perto()
                if p:
                    self.entrar(p["id"])
        elif self.modo == "escolha":
            e = self.escolha
            if k in (pygame.K_LEFT, pygame.K_a):
                e["indice"] = (e["indice"] - 1) % len(e["fases"])
                self.sons.tocar("clique")
            elif k in (pygame.K_RIGHT, pygame.K_d):
                e["indice"] = (e["indice"] + 1) % len(e["fases"])
                self.sons.tocar("clique")
            elif pygame.K_1 <= k <= pygame.K_9 and k - pygame.K_1 < len(e["fases"]):
                e["indice"] = k - pygame.K_1
                self.comecar_fase(e["fases"][e["indice"]], e["porta"])
            elif k in (pygame.K_RETURN, pygame.K_e, pygame.K_SPACE):
                self.comecar_fase(e["fases"][e["indice"]], e["porta"])
            elif k == pygame.K_ESCAPE:
                self.modo = "rua"
        elif self.modo == "resultado":
            if k in (pygame.K_RETURN, pygame.K_e, pygame.K_SPACE, pygame.K_ESCAPE):
                self.ir_para_rua(self.porta_atual)
        elif self.modo == "mansao":
            if self.hud.intro_ativa and k not in (pygame.K_ESCAPE, pygame.K_F3):
                self.hud.pular_intro()
                return
            if k == pygame.K_ESCAPE:                    # desiste e volta para a rua, sem estrelas
                self.ir_para_rua(self.porta_atual)
            elif k == pygame.K_F1:
                self.depurar = not self.depurar
            elif k == pygame.K_TAB:
                self.teto = not self.teto
            elif k == pygame.K_F3:
                self.carregar_fase()
                self.sons.tocar("atalho")
            elif k == pygame.K_F4:
                self.imortal = not self.imortal
                self.avisar("Modo imortal " + ("LIGADO" if self.imortal else "desligado"))
            elif k == pygame.K_i:
                self.hud.alternar_lista()
            elif k == pygame.K_e and self.estado == "jogando":
                if self.na_saida() and not self.transicao:
                    self.sair_da_mansao()
                else:
                    self.usar_elevador(+1)
            elif k == pygame.K_q and self.estado == "jogando":
                self.usar_elevador(-1)

    # ================================================================== atualizar e desenhar
    def atualizar(self, dt):
        if self.modo in MENUS:
            self.menu.atualizar(dt)
            self.sons.atualizar_trilha(dt, 0)
            return
        if self.modo in ("rua", "escolha", "carregando"):
            if self.modo != "carregando":
                self.atualizar_rua(dt)
            return
        if self.modo == "resultado":
            self.hud.atualizar(dt)
            self.sons.atualizar_trilha(dt, 0)
            return
        if not self.hud.intro_ativa:
            super().atualizar(dt)
        if self.estado == "venceu":                     # pegar tudo não termina: a saída é a caixa de correio
            self.estado = "jogando"
        if self.estado == "perdeu":                     # pega: mostra o resultado com 0 estrelas
            self.tempo_pega += dt
            if self.tempo_pega > 1.2:
                self.sair_da_mansao(pega=True)
        elif self.estado == "jogando" and not self.transicao:
            i = self.esconderijo_perto()
            if self.na_saida():
                n = H.estrelas_por_itens(self.achados(), self.total_itens)
                self.hud.dica("E", f"Sair da mansão com {n} de 3 estrelas")
            elif i is not None:
                self.hud.dica("ESPAÇO", "Revistar: " + self.andar.esconderijos[i]["nome"])
                if self.busca:
                    self.hud.busca(self.busca[2])
            elif self.no_elevador():
                self.hud.dica("E / Q", "Subir / descer")
        if self.hud.estrelas > self.estrelas_antes:     # som de estrela nova
            self.sons.tocar("raro")
        self.estrelas_antes = self.hud.estrelas
        if self.desconfianca >= 75 and not self.alertou:
            self.sons.tocar("alerta")
            self.alertou = True
        elif self.desconfianca < 60:
            self.alertou = False
        self.hud.desconfianca = self.desconfianca
        self.hud.atualizar(dt)
        self.sons.atualizar_trilha(dt, self.desconfianca)

    def desenhar(self):
        if self.modo in MENUS:
            self.desenhar_menus()
        elif self.modo in ("rua", "escolha"):
            self.desenhar_rua()
        else:
            super().desenhar()

    def desenhar_hud(self):
        self.hud.desenhar(self.tela)
        if self.modo == "mansao":
            self.texto("E na caixa de correio: sair · ESC desistir · I tarefas · M som · F1 depurar · F3 reiniciar",
                       12, T.ALTURA - 24, (160, 165, 190), self.fonte_peq)
        if self.estado == "perdeu" and self.modo == "mansao":
            escuro = pygame.Surface((T.LARGURA, T.ALTURA), pygame.SRCALPHA)
            escuro.fill((0, 0, 0, 150))
            self.tela.blit(escuro, (0, 0))
            img = self.fonte_grande.render("Querida, por que você está com minha GPU na bolsa?", True, (255, 230, 150))
            self.tela.blit(img, img.get_rect(center=(T.LARGURA // 2, T.ALTURA // 2)))


if __name__ == "__main__":
    TestadorComHUD().rodar()
