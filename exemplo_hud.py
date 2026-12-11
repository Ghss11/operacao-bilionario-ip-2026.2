# exemplo_hud.py
# Demonstração da minha parte (HUD + dados + sons + atalhos) SEM precisar do resto do jogo.
# Também serve de modelo para quem faz a cena da fase ver como ligar tudo.
#
# Rodar:  python exemplo_hud.py
#   C  pega um item (mostra a piada)     V  gaveta vazia
#   D  aumenta a desconfiança            S  diminui a desconfiança
#   A  troca de andar                    segurar ESPAÇO: barrinha de revistar
#   I  esconde / mostra a lista de tarefas
#   F2 próxima fase   F3 reinicia   F4 imortal   M som   ESC sai

import random

import pygame

from atalhos import Atalhos
from dados.dados_fases import FASES, VAZIO
from hud import HUD, LARGURA, ALTURA
from sons import Sons


class CenaExemplo:
    def __init__(self):
        self.hud = HUD()
        self.sons = Sons()
        self.atalhos = Atalhos(self, hud=self.hud, sons=self.sons)
        self.indice_fase = 0
        self.imortal = False
        self.jogadora = (LARGURA // 2, ALTURA // 2 + 80)   # posição de mentira da personagem na tela
        self.sons.iniciar_trilha()                     # tema: versão furtiva + versão perseguição
        self.carregar_fase()

    # ---- estes dois métodos são os que o atalhos.py chama (F2 e F3)
    def proxima_fase(self):
        self.indice_fase = (self.indice_fase + 1) % len(FASES)
        self.carregar_fase()

    def reiniciar_fase(self):
        self.carregar_fase()

    def carregar_fase(self):
        self.fase = FASES[self.indice_fase]
        self.hud.iniciar_fase(self.fase)
        self.andar = 0
        self.hud.mudar_andar(self.nome_andar())
        self.desconfianca = 0.0
        self.revistando = 0.0
        self.alertou = False

    def nome_andar(self):
        return f"Andar {self.andar + 1} · {self.fase['andares'][self.andar]}"

    def tratar_eventos(self, eventos):
        self.atalhos.tratar(eventos)
        for e in eventos:
            if e.type != pygame.KEYDOWN:
                continue
            if e.key == pygame.K_c:
                faltando = [d for d in self.fase["itens"] if self.hud.coletados[d["nome"]] < d["quantidade"]]
                if faltando:
                    item = random.choice(faltando)
                    self.hud.item_coletado(item, origem=self.jogadora)   # o ícone sai da "personagem"
                    self.sons.tocar("raro" if item["tipo"] == "raro" else "coletar")
                    if item["tipo"] == "raro" and not self.imortal:
                        self.desconfianca += 15
                else:
                    self.hud.avisar("Todos os itens coletados!")
                    self.sons.tocar("vitoria")
            elif e.key == pygame.K_v:
                self.hud.mostrar_mensagem("Gaveta vazia", random.choice(VAZIO))
                self.sons.tocar("vazio")
            elif e.key == pygame.K_d and not self.imortal:
                self.desconfianca = min(100, self.desconfianca + 20)
                self.sons.tocar("flagrado")
            elif e.key == pygame.K_s:
                self.desconfianca = max(0, self.desconfianca - 20)
            elif e.key == pygame.K_a:
                self.andar = (self.andar + 1) % len(self.fase["andares"])
                self.hud.mudar_andar(self.nome_andar())
                self.sons.tocar("elevador")

    def atualizar(self, dt):
        teclas = pygame.key.get_pressed()
        if teclas[pygame.K_SPACE]:
            if self.revistando == 0:
                self.sons.tocar("revistar")
            self.revistando = min(1.0, self.revistando + dt / 1.2)
            self.hud.busca(self.revistando)
        else:
            self.revistando = 0.0
        self.hud.dica("ESPAÇO", "Revistar: Gaveteiro")
        if self.desconfianca >= 75 and not self.alertou:       # som de alerta uma vez por subida
            self.sons.tocar("alerta")
            self.alertou = True
        elif self.desconfianca < 70:
            self.alertou = False
        self.hud.desconfianca = self.desconfianca
        self.hud.atualizar(dt)
        self.sons.atualizar_trilha(dt, self.desconfianca)   # música acelera com a desconfiança alta

    def desenhar(self, tela):
        tela.fill((34, 40, 36))
        for x in range(0, LARGURA, 40):               # um "chão" de mentira atrás do HUD
            pygame.draw.line(tela, (44, 52, 46), (x, 0), (x, ALTURA))
        for y in range(0, ALTURA, 40):
            pygame.draw.line(tela, (44, 52, 46), (0, y), (LARGURA, y))
        x, y = self.jogadora                          # uma bolinha no lugar da personagem
        pygame.draw.circle(tela, (235, 80, 170), (x, y), 14)
        pygame.draw.circle(tela, (255, 255, 255), (x, y), 14, 2)
        self.hud.desenhar(tela)


def main():
    pygame.init()
    tela = pygame.display.set_mode((LARGURA, ALTURA))
    pygame.display.set_caption("Teste do HUD")
    relogio = pygame.time.Clock()
    cena = CenaExemplo()
    rodando = True
    while rodando:
        dt = relogio.tick(60) / 1000
        eventos = pygame.event.get()
        for e in eventos:
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                rodando = False
        cena.tratar_eventos(eventos)
        cena.atualizar(dt)
        cena.desenhar(tela)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
