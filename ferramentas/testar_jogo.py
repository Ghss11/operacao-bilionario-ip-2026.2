# ferramentas/testar_jogo.py
# ROBÔ TESTADOR da Operação Bilionário: testa o jogo sozinho, sem ninguém precisar jogar fase por fase.
#
# Rodar (na pasta do projeto):
#     python ferramentas/testar_jogo.py              teste completo (uns minutos)
#     python ferramentas/testar_jogo.py --rapido     sem os robôs jogadores (alguns segundos)
#     python ferramentas/testar_jogo.py --sorteios 3 cada robô joga 3 partidas por fase (padrão: 1)
#
# O que ele faz (sem abrir janela, o jogo roda "por dentro"):
#   1. CARREGAMENTO  abre todas as fases, andares e telas e vê se nada quebra
#   2. MAPAS         em cada andar: a jogadora nasce fora da parede? dá para chegar em todos os móveis,
#                    itens do chão, escada/elevador e porta de saída? a saída encosta na escada?
#   3. REGRAS        em vários sorteios: todo item foi colocado? todo cofre tem um raro e a sua senha?
#                    toda senha tem pista num lugar alcançável? o relógio tira as estrelas certas?
#                    sair sem entregar nada dá derrota (e o correio pergunta antes de encerrar)?
#   4. ROBÔS         joga cada fase de verdade, andando pelo mapa (com as mesmas teclas que você usa):
#                      - robô ESPERTO: sabe onde estão os itens (o melhor tempo possível)
#                      - robô CURIOSO: revista todos os móveis, como um jogador novo
#                    e mede: tempo, estrelas, se foi pego, desconfiança/flagras
#   5. MACACO        aperta teclas aleatórias por um tempo em cada fase e nos menus (procura erros)
# No fim: um RELATÓRIO com os bugs, a dificuldade de cada fase e sugestões de melhora,
# na tela e no arquivo ferramentas/relatorio_testes.md.
#
# Os robôs "colam": eles leem a senha dos cofres direto do jogo (não precisam achar a pista).
# Eles não fogem dos seguranças: "pego" quer dizer que um jogador que não se esconde seria pego.

import argparse
import math
import os
import random
import sys
import time
import traceback
from collections import deque

try:                                             # (no Windows, ★ e acentos não quebram o print)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PROJETO)
sys.path.insert(0, PROJETO)

import pygame                                    # noqa: E402
import recordes                                  # noqa: E402

recordes.ARQUIVO = os.path.join(PROJETO, "ferramentas", "recordes_do_robo.json")   # não mexe no seu recordes.json
import teste                                     # noqa: E402
from teste import Jogo, ponto_de_entrada         # noqa: E402
from dados.dados_fases import FASES, MANSOES, LIMITES_TEMPO   # noqa: E402
from personagens import TAMANHO_HITBOX           # noqa: E402
import hud as H                                  # noqa: E402

DT = 1 / 60
PORTAS = {i: pid for pid, m in MANSOES.items() for i in m["fases"]}
TEMPO_MAXIMO_ROBO = 14 * 60                       # o robô desiste depois disso (segundos de jogo)


# ============================================================================ teclado de mentira
class Teclas:
    """Faz de conta que estas teclas estão apertadas (o jogo lê pygame.key.get_pressed())."""
    apertadas = set()

    def __getitem__(self, k):
        return k in Teclas.apertadas


pygame.key.get_pressed = lambda: Teclas()


def segurar(*teclas):
    Teclas.apertadas = set(teclas)


def evento_tecla(k, letra=""):
    return pygame.event.Event(pygame.KEYDOWN, key=k, unicode=letra, mod=0, scancode=0)


def quadros(j, n=1):
    for _ in range(n):
        j.atualizar(DT)


# ============================================================================ relatório
class Relatorio:
    def __init__(self):
        self.bugs = []          # (onde, o quê)
        self.avisos = []
        self.ok = []
        self.dificuldade = []   # linhas da tabela
        self.sugestoes = []

    def bug(self, onde, msg):
        self.bugs.append((onde, msg))
        print(f"  [BUG]   {onde}: {msg}")

    def aviso(self, onde, msg):
        self.avisos.append((onde, msg))
        print(f"  [AVISO] {onde}: {msg}")

    def certo(self, msg):
        self.ok.append(msg)
        print(f"  [OK]    {msg}")

    def sugerir(self, msg):
        if msg not in self.sugestoes:
            self.sugestoes.append(msg)

    def salvar(self, caminho, duracao):
        L = ["# Relatório do robô testador", "",
             f"Gerado por `ferramentas/testar_jogo.py` em {time.strftime('%d/%m/%Y %H:%M')} ({duracao:.0f} s).", ""]
        L += [f"## Bugs ({len(self.bugs)})", ""]
        L += [f"- **{o}:** {m}" for o, m in self.bugs] or ["Nenhum bug encontrado."]
        L += ["", f"## Avisos ({len(self.avisos)})", ""]
        L += [f"- **{o}:** {m}" for o, m in self.avisos] or ["Nenhum aviso."]
        if self.dificuldade:
            L += ["", "## Dificuldade (robôs jogando)", "",
                  "| Fase | Itens | Andares | Guardas | Câmeras | Melhor tempo (esperto) | Revistando tudo (curioso) | Sem se esconder (descuidado) |",
                  "|------|-------|---------|---------|---------|------------------------|---------------------------|------------------------------|"]
            L += self.dificuldade
            L += ["", "*Esperto* = sabe onde está cada item e vai direto (o melhor tempo possível; imortal). "
                  "*Curioso* = revista todos os móveis, como um jogador novo (imortal, para medir o tempo). "
                  "*Descuidado* = sabe onde estão os itens, mas não se esconde de ninguém (pode ser pego). "
                  f"O relógio tira 1 estrela aos {LIMITES_TEMPO[0] // 60}, {LIMITES_TEMPO[1] // 60} e "
                  f"{LIMITES_TEMPO[2] // 60} minutos."]
        L += ["", f"## Sugestões de melhora ({len(self.sugestoes)})", ""]
        L += [f"- {s}" for s in self.sugestoes] or ["Nada a sugerir: está tudo equilibrado."]
        L += ["", f"## Testes que passaram ({len(self.ok)})", ""]
        L += [f"- {m}" for m in self.ok]
        with open(caminho, "w", encoding="utf-8") as f:
            f.write("\n".join(L) + "\n")


R = Relatorio()


def mmss(seg):
    return f"{int(seg) // 60:02d}:{int(seg) % 60:02d}"


# ============================================================================ grade para achar caminhos
class Grade:
    """O mapa dividido em quadradinhos de PASSO px: livre = a jogadora cabe ali sem bater na parede."""
    PASSO = 8

    def __init__(self, paredes, largura, altura, folga=0):
        """folga: margem em volta da jogadora (o robô usa uma folga para não raspar nas quinas)."""
        p = self.PASSO
        self.cols, self.lins = largura // p, altura // p
        self.largura, self.altura = largura, altura
        r = pygame.Rect((0, 0), (TAMANHO_HITBOX[0] + folga, TAMANHO_HITBOX[1] + folga))
        self.livre = bytearray(self.cols * self.lins)
        for lin in range(self.lins):
            for col in range(self.cols):
                r.center = (col * p + p // 2, lin * p + p // 2)
                if r.left >= 0 and r.top >= 0 and r.right <= largura and r.bottom <= altura \
                        and r.collidelist(paredes) == -1:
                    self.livre[lin * self.cols + col] = 1

    def centro(self, col, lin):
        return col * self.PASSO + self.PASSO // 2, lin * self.PASSO + self.PASSO // 2

    def celula_livre_perto(self, ponto):
        """A célula livre mais perto do ponto (a jogadora pode estar entre duas células)."""
        c0, l0 = int(ponto[0] // self.PASSO), int(ponto[1] // self.PASSO)
        for raio in range(0, 8):
            for dl in range(-raio, raio + 1):
                for dc in range(-raio, raio + 1):
                    c, l = c0 + dc, l0 + dl
                    if 0 <= c < self.cols and 0 <= l < self.lins and self.livre[l * self.cols + c]:
                        return c, l
        return None

    def alvos(self, condicao, area):
        """Células livres (dentro da área) onde condicao(rect da jogadora) é verdade."""
        r = pygame.Rect((0, 0), TAMANHO_HITBOX)
        p = self.PASSO
        c0, l0 = max(0, area.left // p), max(0, area.top // p)
        c1, l1 = min(self.cols - 1, area.right // p), min(self.lins - 1, area.bottom // p)
        res = set()
        for lin in range(l0, l1 + 1):
            for col in range(c0, c1 + 1):
                if self.livre[lin * self.cols + col]:
                    r.center = self.centro(col, lin)
                    if condicao(r):
                        res.add((col, lin))
        return res

    def caminho(self, inicio, alvos):
        """Busca em largura (BFS) do ponto inicial até qualquer célula alvo. Devolve a lista de pontos."""
        if not alvos:
            return None
        ini = self.celula_livre_perto(inicio)
        if ini is None:
            return None
        if ini in alvos:
            return [self.centro(*ini)]
        cols, livre = self.cols, self.livre
        veio = {ini: None}
        fila = deque([ini])
        vizinhos = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
        while fila:
            c, l = fila.popleft()
            for dc, dl in vizinhos:
                nc, nl = c + dc, l + dl
                if not (0 <= nc < cols and 0 <= nl < self.lins) or (nc, nl) in veio or not livre[nl * cols + nc]:
                    continue
                if dc and dl and not (livre[l * cols + nc] and livre[nl * cols + c]):
                    continue                    # diagonal só se os dois lados estiverem livres
                veio[(nc, nl)] = (c, l)
                if (nc, nl) in alvos:
                    pontos, atual = [], (nc, nl)
                    while atual is not None:
                        pontos.append(self.centro(*atual))
                        atual = veio[atual]
                    return pontos[::-1]
                fila.append((nc, nl))
        return None


def perto_do_esconderijo(e):
    return lambda r: r.inflate(56, 56).colliderect(e["rect"])


def em_cima(rect, folga=0):
    return lambda r: r.colliderect(rect.inflate(folga, folga))


# ============================================================================ 1. carregamento
def testar_carregamento(j):
    print("\n1. CARREGAMENTO")
    for i, fase in enumerate(FASES):
        try:
            j.comecar_fase(i, PORTAS[i])
            j.hud.pular_intro()
            quadros(j, 30)
            j.desenhar()
            R.certo(f"Fase {fase['numero']} carrega ({len(j.ordem)} andares)")
        except Exception:
            R.bug(f"Fase {fase['numero']}", "erro ao carregar:\n" + traceback.format_exc(limit=3))
    for nome in list(j.telas):
        try:
            if nome in ("opcoes", "creditos"):
                j.modo = nome
            else:
                j.resultado = j.resultado or {"estrelas": 1, "achados": 1, "total": 3, "pontos": 1, "recorde": 0,
                                              "tempo": 60, "perdidas_tempo": 0, "perdidos_bolsa": 0}
                j.abrir_tela(nome)
            j.desenhar()
        except Exception:
            R.bug(f"Tela {nome}", "erro ao desenhar:\n" + traceback.format_exc(limit=3))
    try:
        j.abrir_selecao()
        j.desenhar()
        R.certo("Todas as telas desenham (menus, resultados, seleção de mansão)")
    except Exception:
        R.bug("Seleção de mansão", traceback.format_exc(limit=3))


# ============================================================================ 2. mapas
def testar_mapas(j):
    print("\n2. MAPAS")
    vistos = set()
    for i, fase in enumerate(FASES):
        j.comecar_fase(i, PORTAS[i])
        for nome in j.ordem:
            if nome in vistos:
                continue
            vistos.add(nome)
            andar = j.andares[nome]
            w, h = andar.imagem.get_size()
            grade = Grade(andar.paredes, w, h)                         # passagens secretas abertas
            fechada = Grade(andar.paredes + [p["passagem"]["rect"] for p in j.passagens if p["andar"] == nome], w, h)
            origem = andar.elevador.center if andar.elevador else ponto_de_entrada(andar)
            if nome == fase["andar_inicial"]:
                origem = ponto_de_entrada(andar)
            onde = f"{nome}"
            r = pygame.Rect((0, 0), TAMANHO_HITBOX)
            r.center = origem
            if r.collidelist(andar.paredes) != -1:
                R.aviso(onde, f"o ponto de chegada {origem} fica dentro de uma parede (o jogo empurra para fora)")
            problemas = 0
            for e in andar.esconderijos:
                alvos = grade.alvos(perto_do_esconderijo(e), e["rect"].inflate(120, 120))
                if not grade.caminho(origem, alvos):
                    R.bug(onde, f"não dá para chegar no móvel '{e['nome']}'")
                    problemas += 1
                elif not fechada.caminho(origem, alvos):
                    pass                        # só pela passagem secreta: é normal (sala secreta)
            for rect in andar.itens_livres:
                if not grade.caminho(origem, grade.alvos(em_cima(rect, 10), rect.inflate(80, 80))):
                    R.bug(onde, f"item do chão em {rect.topleft} fica num lugar sem acesso")
                    problemas += 1
            if andar.elevador and not grade.caminho(origem, grade.alvos(em_cima(andar.elevador), andar.elevador.inflate(60, 60))):
                R.bug(onde, "não dá para chegar na escada/elevador")
                problemas += 1
            if andar.saida:
                if andar.elevador and andar.saida.inflate(8, 8).colliderect(andar.elevador):
                    R.bug(onde, "a porta de saída encosta na escada/elevador (a mesma tecla E faz as duas coisas)")
                    problemas += 1
                if not grade.caminho(origem, grade.alvos(em_cima(andar.saida, 8), andar.saida.inflate(80, 80))):
                    R.bug(onde, "não dá para chegar na porta de saída")
                    problemas += 1
            if not problemas:
                R.certo(f"{nome}: tudo alcançável ({len(andar.esconderijos)} móveis, {len(andar.itens_livres)} "
                        f"itens no chão{', saída' if andar.saida else ''})")
    # rua: portas e caixas de correio
    w, h = j.rua.imagem.get_size()
    grade = Grade(j.rua.paredes, w, h)
    ok = True
    for porta in j.portas:
        if not grade.caminho(j.rua.inicio, grade.alvos(em_cima(porta["rect"], 20), porta["rect"].inflate(80, 80))):
            R.bug("rua", f"não dá para chegar na porta da mansão {porta['id']}")
            ok = False
        caixa = j.caixas_rua.get(porta["id"])
        if caixa is None:
            R.bug("rua", f"a mansão {porta['id']} não tem caixa de correio na rua")
            ok = False
        elif not grade.caminho(j.rua.inicio, grade.alvos(lambda r, c=caixa: r.inflate(60, 50).colliderect(c),
                                                           caixa.inflate(120, 120))):
            R.bug("rua", f"não dá para chegar na caixa de correio da mansão {porta['id']}")
            ok = False
    if ok:
        R.certo("Rua: dá para chegar nas 3 portas e nas 3 caixas de correio")


# ============================================================================ 3. regras
def testar_regras(j, sorteios=25):
    print("\n3. REGRAS (sorteios)")
    from entregas import Cronometro
    c = Cronometro("1")
    esperado = [(LIMITES_TEMPO[0] - 1, 0), (LIMITES_TEMPO[0] + 1, 1), (LIMITES_TEMPO[1] + 1, 2), (LIMITES_TEMPO[2] + 1, 3)]
    if all((setattr(c, "tempo", t) or c.penalidade() == p) for t, p in esperado):
        R.certo(f"Relógio: -1 estrela aos {mmss(LIMITES_TEMPO[0])}, -2 aos {mmss(LIMITES_TEMPO[1])}, -3 aos {mmss(LIMITES_TEMPO[2])}")
    else:
        R.bug("Relógio", "as estrelas não caem nos tempos certos")
    for i, fase in enumerate(FASES):
        erros = set()
        for s in range(sorteios):
            random.seed(1000 + s)
            j.comecar_fase(i, PORTAS[i])
            colocados = len(j.conteudo) + len(j.no_chao)
            if colocados != j.total_itens:
                erros.add(f"só {colocados} de {j.total_itens} itens foram colocados no mapa (faltam esconderijos?)")
            for c in j.cofres:
                item = j.conteudo.get(c)
                if not item or item.tipo != "raro":
                    erros.add(f"o cofre '{j.andares[c[0]].esconderijos[c[1]]['nome']}' não tem um item raro")
            senhas = [f.senha for f in j.fechaduras_cofre.values()]
            if len(set(senhas)) != len(senhas):
                erros.add("dois cofres com a mesma senha")
            for f in j.fechaduras():
                if f.precisa_senha and f not in j.pistas.values() and not f.descoberta:
                    erros.add(f"a senha de '{f.nome}' não tem pista")
            for (andar, k), f in j.pistas.items():
                if j.na_sala_secreta(andar, k):
                    erros.add(f"a pista de '{f.nome}' ficou dentro da sala secreta")
        # sair sem nada NÃO pode ser vitória
        j.comecar_fase(i, PORTAS[i])
        j.hud.pular_intro()
        quadros(j, 40)
        j.posicionar(j.andar.saida.center)
        quadros(j, 2)
        j.tecla(pygame.K_e)                                     # sai para a rua de bolsa vazia
        if j.modo != "rua":
            erros.add(f"a porta de saída não levou para a rua (modo '{j.modo}')")
        else:
            caixa = j.caixas_rua[j.porta_atual]
            j.jogadora_rua.rect.midtop = (caixa.centerx, caixa.bottom + 2)
            quadros(j, 2)
            j.tecla(pygame.K_f)
            if j.modo != "rua" or j.tempo_entregando > 0:
                erros.add("F no correio de bolsa vazia encerrou sem perguntar antes")
            j.tecla(pygame.K_f)                                 # confirma: encerra sem nada
            quadros(j, int(2 / DT))
            if j.modo != "derrota":
                erros.add(f"encerrar sem entregar nada deu '{j.modo}' (deveria ser derrota)")
        raros = sum(d["quantidade"] for d in fase["itens"] if d["tipo"] == "raro")
        for e in sorted(erros):
            R.bug(f"Fase {fase['numero']}", e)
        if not erros:
            cofres = [j.andares[a].esconderijos[k]["nome"] for a, k in j.cofres] or ["(nenhum cofre)"]
            R.certo(f"Fase {fase['numero']}: {sorteios} sorteios sem erro · sair sem nada = derrota · {j.total_itens} itens · {raros} raro · "
                    f"cofre: {', '.join(cofres)}")


# ============================================================================ 4. robôs jogadores
class Robo:
    """Joga uma fase sozinho apertando as mesmas teclas que uma pessoa."""

    def __init__(self, j, curioso=False):
        self.j = j
        self.curioso = curioso
        self.grades = {}
        self.log = []
        self.desistiu = []
        self.max_desconfianca = 0.0

    # ---------------------------------------------------------------- utilidades
    def tempo(self):
        return self.j.cronometro.tempo

    def acabou(self):
        j = self.j
        return j.modo not in ("mansao", "rua") or j.estado != "jogando" or self.tempo() > TEMPO_MAXIMO_ROBO

    def passo(self, n=1):
        for _ in range(n):
            self.j.atualizar(DT)
            if self.j.modo == "mansao":
                self.max_desconfianca = max(self.max_desconfianca, self.j.desconfianca)
            if self.acabou():
                return False
        return True

    def grade(self, folga=0):
        """Grade do lugar onde ela está (rua ou andar, com as passagens abertas/fechadas de agora)."""
        j = self.j
        if j.modo == "rua":
            chave = ("rua", folga)
            if chave not in self.grades:
                self.grades[chave] = Grade(j.rua.paredes, *j.rua.imagem.get_size(), folga=folga)
            return self.grades[chave]
        chave = (j.nome_andar, tuple(p["fechadura"].aberta for p in j.passagens), folga)
        if chave not in self.grades:
            self.grades[chave] = Grade(j.andar.paredes + j.bloqueios(), *j.andar.imagem.get_size(), folga=folga)
        return self.grades[chave]

    def achar_caminho(self, condicao, area):
        """Tenta primeiro um caminho com 2 px de folga das paredes; se não tiver, o caminho justo."""
        for folga in (2, 0):
            grade = self.grade(folga)
            caminho = grade.caminho(self.corpo().rect.center, grade.alvos(condicao, area))
            if caminho:
                return caminho
        return None

    def corpo(self):
        return self.j.jogadora_rua if self.j.modo == "rua" else self.j.jogadora

    def ir(self, condicao, area, nome="?"):
        """Anda até um lugar onde condicao(rect da jogadora) é verdade. Devolve True se chegou."""
        for tentativa in range(6):
            caminho = self.achar_caminho(condicao, area)
            if caminho is None:
                return False
            parado, ultimo = 0, self.corpo().rect.center
            for ponto in caminho:
                while True:
                    if condicao(self.corpo().rect):
                        segurar()
                        return True
                    cx, cy = self.corpo().rect.center
                    dx, dy = ponto[0] - cx, ponto[1] - cy
                    if abs(dx) <= 1 and abs(dy) <= 1:          # (passos de 2-3 px: chega a 1 px do centro)
                        break
                    teclas = []
                    if dx > 1:
                        teclas.append(pygame.K_d)
                    elif dx < -1:
                        teclas.append(pygame.K_a)
                    if dy > 1:
                        teclas.append(pygame.K_s)
                    elif dy < -1:
                        teclas.append(pygame.K_w)
                    segurar(*teclas)
                    if not self.passo():
                        segurar()
                        return condicao(self.corpo().rect)
                    if self.corpo().rect.center == ultimo:
                        parado += 1
                        if parado > 25:
                            break
                    else:
                        parado, ultimo = 0, self.corpo().rect.center
                if parado > 25:
                    break
            segurar()
            if condicao(self.corpo().rect):
                return True
            for _ in range(30):                        # ficou a 1-2 px: chega mais perto do alvo
                cx, cy = self.corpo().rect.center
                dx, dy = area.centerx - cx, area.centery - cy
                teclas = [pygame.K_d if dx > 0 else pygame.K_a] if abs(dx) > 1 else []
                teclas += [pygame.K_s if dy > 0 else pygame.K_w] if abs(dy) > 1 else []
                segurar(*teclas)
                if not self.passo() or condicao(self.corpo().rect):
                    break
            segurar()
            if condicao(self.corpo().rect):
                return True
        return False

    # ---------------------------------------------------------------- andares
    def trocar_para(self, destino):
        j = self.j
        while j.nome_andar != destino and not self.acabou():
            subir = j.ordem.index(destino) > j.ordem.index(j.nome_andar)
            if not self.ir(em_cima(j.andar.elevador), j.andar.elevador.inflate(80, 80), "escada"):
                self.desistiu.append(f"não chegou na escada do {j.nome_andar}")
                return False
            antes = j.nome_andar
            j.tecla(pygame.K_e if subir else pygame.K_q)
            for _ in range(240):
                if not self.passo() or (j.nome_andar != antes and not j.transicao.ativa):
                    break
            if j.nome_andar == antes:
                self.desistiu.append(f"a escada do {antes} não funcionou")
                return False
        return j.nome_andar == destino

    def abrir_passagem_se_precisar(self, condicao, area):
        """O alvo está na sala secreta? Vai no quadro e abre (facial ou senha)."""
        j = self.j
        if self.achar_caminho(condicao, area):
            return True
        for p in j.passagens:
            if p["andar"] != j.nome_andar or p["fechadura"].aberta:
                continue
            if not self.ir(lambda r, q=p: r.inflate(40, 60).colliderect(q["passagem"]["rect"]),
                           p["passagem"]["rect"].inflate(160, 160), "quadro"):
                continue
            j.tecla(pygame.K_e)
            for _ in range(600):
                if j.teclado:
                    for d in j.teclado.fechadura.senha:
                        j.tecla_no_teclado(evento_tecla(pygame.K_0 + int(d), d))
                    self.log.append(f"{mmss(self.tempo())} abriu a sala secreta com a senha")
                if p["fechadura"].aberta and not j.scanner and not j.teclado:
                    if p["acesso"] == "facial":
                        self.log.append(f"{mmss(self.tempo())} abriu a sala secreta com a facial")
                    break
                if not self.passo():
                    return False
        return self.achar_caminho(condicao, area) is not None

    # ---------------------------------------------------------------- ações
    def revistar(self, andar, k):
        j = self.j
        if not self.trocar_para(andar):
            return
        e = j.andar.esconderijos[k]
        cond, area = perto_do_esconderijo(e), e["rect"].inflate(140, 140)
        if not self.abrir_passagem_se_precisar(cond, area) or not self.ir(cond, area, e["nome"]):
            if not self.acabou():
                self.desistiu.append(f"não alcançou '{e['nome']}' ({andar})")
            return
        if j.cofre_trancado_perto() is not None and j.esconderijo_perto() == k:
            j.tecla(pygame.K_SPACE)                            # abre o teclado do cofre
            if j.teclado:
                for d in j.teclado.fechadura.senha:
                    j.tecla_no_teclado(evento_tecla(pygame.K_0 + int(d), d))
                self.passo(5)
        for _ in range(int(8 / DT)):
            if (andar, k) in j.revistados or self.acabou():
                break
            segurar(pygame.K_SPACE)
            if not self.passo():
                break
            if j.esconderijo_perto() is None:            # escorregou para longe: chega de novo
                segurar()
                if not self.ir(cond, area, e["nome"]):
                    break
        segurar()

    def pegar_do_chao(self, andar, rect):
        if self.trocar_para(andar):
            if not self.ir(em_cima(rect, 10), rect.inflate(100, 100), "item do chão"):
                if not self.acabou():
                    self.desistiu.append(f"não alcançou o item do chão em {rect.topleft} ({andar})")

    def sair_e_entregar(self):
        j = self.j
        inicial = j.fase["andar_inicial"]
        if not self.trocar_para(inicial):
            return
        if not self.ir(em_cima(j.andar.saida, 8), j.andar.saida.inflate(100, 100), "saída"):
            self.desistiu.append("não chegou na porta de saída")
            return
        self.passo(2)
        j.tecla(pygame.K_e)                                     # sai para a rua (a missão continua)
        if j.modo != "rua":
            return
        caixa = j.caixas_rua[j.porta_atual]
        self.passo(10)
        if not self.ir(lambda r: r.inflate(60, 50).colliderect(caixa), caixa.inflate(160, 160), "caixa de correio"):
            self.desistiu.append("não chegou na caixa de correio da rua")
            return
        j.tecla(pygame.K_f)                                     # entrega a bolsa
        if j.modo == "rua" and j.tempo_entregando <= 0:        # não entregou tudo: encerra (F duas vezes)
            j.tecla(pygame.K_f)
            j.tecla(pygame.K_f)
        for _ in range(240):
            if j.modo not in ("rua",):
                break
            j.atualizar(DT)

    # ---------------------------------------------------------------- partida
    def jogar(self):
        j = self.j
        alvos = []
        for (andar, k), item in j.conteudo.items():
            alvos.append(("movel", andar, k))
        for andar, rect, item in j.no_chao:
            alvos.append(("chao", andar, rect))
        if self.curioso:                                   # revista TODOS os móveis
            alvos = [("movel", nome, k) for nome, a in j.andares.items() for k in range(len(a.esconderijos))] + \
                    [a for a in alvos if a[0] == "chao"]
        ordem = j.ordem
        while alvos and not self.acabou():
            atual = j.nome_andar
            no_andar = [a for a in alvos if a[1] == atual]
            if not no_andar:                               # vai para o andar com alvo mais perto
                prox = min({a[1] for a in alvos}, key=lambda n: abs(ordem.index(n) - ordem.index(atual)))
                if not self.trocar_para(prox):
                    alvos = [a for a in alvos if a[1] != prox]
                continue
            pos = j.jogadora.rect.center

            def distancia(a):
                r = j.andar.esconderijos[a[2]]["rect"] if a[0] == "movel" else a[2]
                return math.hypot(r.centerx - pos[0], r.centery - pos[1])
            alvo = min(no_andar, key=distancia)
            alvos.remove(alvo)
            if alvo[0] == "movel":
                if (alvo[1], alvo[2]) not in j.revistados:
                    self.revistar(alvo[1], alvo[2])
            else:
                if any(r is alvo[2] for _, r, _ in j.no_chao):
                    self.pegar_do_chao(alvo[1], alvo[2])
        if not self.acabou():
            self.sair_e_entregar()


def jogar_robo(j, i, curioso, semente, imortal=None):
    random.seed(semente)
    j.comecar_fase(i, PORTAS[i])
    j.imortal = curioso if imortal is None else imortal
    j.hud.pular_intro()
    quadros(j, 40)
    robo = Robo(j, curioso)
    inicio = time.time()
    try:
        robo.jogar()
    except Exception:
        R.bug(f"Robô na fase {FASES[i]['numero']}", "o jogo deu erro durante a partida:\n" + traceback.format_exc(limit=4))
    segurar()
    for _ in range(int(5 / DT)):                       # pego/autodestruição: espera a tela de derrota
        if j.modo != "mansao" or j.estado == "jogando":
            break
        j.atualizar(DT)
    res = {"tempo": j.cronometro.tempo, "modo": j.modo, "motivo": getattr(j, "motivo_derrota", ""),
           "achados": j.achados(), "na_bolsa": len(j.bolsa), "total": j.total_itens,
           "estrelas": (j.resultado or {}).get("estrelas", 0) if j.modo != "mansao" else 0,
           "pego": j.modo == "derrota" or j.estado == "perdeu", "desistiu": robo.desistiu,
           "flagras": j.flagras, "desconfianca": robo.max_desconfianca, "log": robo.log,
           "segundos_reais": time.time() - inicio}
    if j.modo in ("mansao", "rua") and j.estado == "jogando":
        res["motivo"] = "parou (tempo do robô acabou)"
    j.imortal = False
    return res


def testar_robos(j, sorteios):
    print("\n4. ROBÔS JOGANDO (pode demorar alguns minutos)")
    for i, fase in enumerate(FASES):
        nome = f"Fase {fase['numero']} ({fase['titulo']} · {fase['subtitulo']})"
        esp = [jogar_robo(j, i, False, 500 + s, imortal=True) for s in range(sorteios)]    # o melhor tempo
        cur = [jogar_robo(j, i, True, 700 + s) for s in range(sorteios)]                   # revista tudo
        desc = [jogar_robo(j, i, False, 900 + s, imortal=False) for s in range(sorteios)]  # não se esconde
        for tipo, lista in (("esperto", esp), ("curioso", cur), ("descuidado", desc)):
            for r in lista:
                for d in sorted(set(r["desistiu"])):
                    R.bug(nome, f"robô {tipo}: {d}")
                if r["motivo"] == "parou (tempo do robô acabou)":
                    R.bug(nome, f"robô {tipo} não conseguiu terminar a fase em {mmss(TEMPO_MAXIMO_ROBO)}")
        e = max(esp, key=lambda r: r["tempo"])              # (com vários sorteios: o pior caso)
        c = max(cur, key=lambda r: r["tempo"])
        d = min(desc, key=lambda r: r["tempo"] if r["pego"] else 1e9)

        def resumo(r, tipo):
            if r["pego"] and r["motivo"] in ("pega", "flagras", "autodestruicao"):
                txt = {"pega": "pego (desconfiança 100%)", "flagras": "dedurado (5 flagras)",
                       "autodestruicao": "autodestruição"}[r["motivo"]]
                return f"{txt} aos {mmss(r['tempo'])} com {r['achados'] + r['na_bolsa']}/{r['total']} itens"
            if r["modo"] in ("fase_concluida", "vitoria_esposa", "missao_concluida"):
                return f"{mmss(r['tempo'])} · {r['achados']}/{r['total']} itens · {r['estrelas']}★"
            if r["modo"] == "derrota":
                return f"{mmss(r['tempo'])} · {r['achados']}/{r['total']} itens · 0★ ({r['motivo']})"
            return f"não terminou ({r['motivo']})"
        guardas = sum(len(v) for v in j.npcs.values())
        cams = sum(len(v) for v in j.cameras.values())
        R.dificuldade.append(f"| {fase['numero']} | {j.total_itens} | {len(j.ordem)} | {guardas} | {cams} | "
                             f"{resumo(e, 'esperto')} | {resumo(c, 'curioso')} | {resumo(d, 'descuidado')} |")
        print(f"  {nome}\n     esperto (melhor tempo): {resumo(e, 'esperto')}\n     curioso (revista tudo): "
              f"{resumo(c, 'curioso')}\n     descuidado (não se esconde): {resumo(d, 'descuidado')}  "
              f"(desconfiança máx {d['desconfianca']:.0f}%, flagras {d['flagras']})")
        # ---------- sugestões automáticas
        num = fase["numero"]
        t_curioso = c["tempo"]
        if not e["pego"] and e["modo"] != "mansao" and e["tempo"] > LIMITES_TEMPO[0]:
            R.sugerir(f"Fase {num}: nem o robô que sabe onde está tudo consegue 3 estrelas ({mmss(e['tempo'])} > "
                      f"{mmss(LIMITES_TEMPO[0])}). Aumente LIMITES_TEMPO ou tire itens/andares.")
        if c["modo"] != "mansao" and t_curioso > LIMITES_TEMPO[2]:
            R.sugerir(f"Fase {num}: quem revista todos os móveis leva {mmss(t_curioso)} e perde as 3 estrelas pelo tempo. "
                      f"Um jogador novo vai achar difícil: dá para diminuir os móveis vazios ou dar mais tempo.")
        elif c["modo"] != "mansao" and t_curioso > LIMITES_TEMPO[1]:
            R.sugerir(f"Fase {num}: revistando tudo leva {mmss(t_curioso)} (perde 2 estrelas). As pistas e as dicas "
                      f"ajudam o jogador a não precisar revistar tudo.")
        elif c["modo"] != "mansao" and t_curioso < LIMITES_TEMPO[0]:
            R.sugerir(f"Fase {num}: o robô revista a mansão INTEIRA em {mmss(t_curioso)} e ainda faz 3 estrelas. "
                      f"Pessoas demoram mais (procuram o caminho, fogem dos seguranças), então compare com o tempo "
                      f"de vocês: se todo mundo também fizer 3 estrelas fácil, dá para apertar o relógio.")
        if d["pego"] and d["tempo"] < 45:
            R.sugerir(f"Fase {num}: quem não se esconde é pego em {mmss(d['tempo'])}. Se os testes com pessoas "
                      f"também forem pegos tão cedo, diminua DESCONFIANCA ou o ALCANCE_VISAO dos seguranças.")
        elif not d["pego"] and d["modo"] != "mansao":
            R.sugerir(f"Fase {num}: o robô terminou SEM se esconder e não foi pego (desconfiança máx "
                      f"{d['desconfianca']:.0f}%, flagras {d['flagras']}). Os seguranças/câmeras quase não ameaçam.")


# ============================================================================ 5. macaco
def testar_macaco(j, segundos=60):
    print("\n5. MACACO (teclas aleatórias)")
    teclas = [pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d, pygame.K_SPACE, pygame.K_e, pygame.K_q, pygame.K_f,
              pygame.K_i, pygame.K_TAB, pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_UP, pygame.K_DOWN,
              pygame.K_LEFT, pygame.K_RIGHT, pygame.K_r, pygame.K_1, pygame.K_2, pygame.K_0]
    random.seed(42)
    erros = 0
    for i, fase in enumerate(FASES):
        j.comecar_fase(i, PORTAS[i])
        j.imortal = True
        for q in range(int(segundos / DT)):
            try:
                if q % 15 == 0:
                    segurar(*random.sample(teclas[:5], random.randint(0, 2)))
                if q % 40 == 0:
                    k = random.choice(teclas)
                    if j.modo == "selecao":
                        j.selecao.tratar_eventos([evento_tecla(k)])
                    elif j.modo == "mansao" and j.teclado:
                        j.tecla_no_teclado(evento_tecla(k, str(random.randint(0, 9))))
                    else:
                        j.tecla(k)                    # (se cair em "Sair do jogo", o macaco volta pro menu)
                j.atualizar(DT)
                if q % 10 == 0:
                    j.desenhar()
                if not j.rodando:
                    j.rodando = True
                    j.ir_para_titulo()
            except Exception:
                erros += 1
                R.bug(f"Macaco na fase {fase['numero']}", "erro com teclas aleatórias (modo "
                      f"{j.modo}):\n" + traceback.format_exc(limit=4))
                break
        j.imortal = False
        segurar()
    if not erros:
        R.certo(f"Macaco: {segundos} s de teclas aleatórias em cada fase, nos menus e na rua sem nenhum erro")


# ============================================================================ principal
def main():
    ap = argparse.ArgumentParser(description="Robô testador da Operação Bilionário")
    ap.add_argument("--rapido", action="store_true", help="pula os robôs jogadores e o macaco")
    ap.add_argument("--sorteios", type=int, default=1, help="partidas de cada robô por fase")
    args = ap.parse_args()
    inicio = time.time()
    pygame.display.set_mode((teste.LARGURA, teste.ALTURA))
    j = Jogo()
    j.sons.mudo = True
    testar_carregamento(j)
    testar_mapas(j)
    testar_regras(j)
    if not args.rapido:
        testar_robos(j, max(1, args.sorteios))
        testar_macaco(j)
    caminho = os.path.join(PROJETO, "ferramentas", "relatorio_testes.md")
    R.salvar(caminho, time.time() - inicio)
    if os.path.exists(recordes.ARQUIVO):
        os.remove(recordes.ARQUIVO)
    print("\n" + "=" * 70)
    print(f"RESULTADO: {len(R.bugs)} bug(s) · {len(R.avisos)} aviso(s) · {len(R.sugestoes)} sugestão(ões) · "
          f"{len(R.ok)} teste(s) ok · {time.time() - inicio:.0f} s")
    for s in R.sugestoes:
        print("  -> " + s)
    print(f"Relatório completo: {os.path.relpath(caminho)}")
    return 1 if R.bugs else 0


if __name__ == "__main__":
    sys.exit(main())
