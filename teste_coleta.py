# teste_coleta.py
# Teste do sistema de coleta, montado em cima do teste.py da Madi.
# Junta: mapas + câmera + transição (Madi), Jogadora com sprite e colisão (Miguel)
# e coletáveis (Gabriel). O teste.py original fica intacto.
#
# Controles:
#   setas / WASD  andar
#   ESPAÇO        (segurar) revistar esconderijo
#   E / Q         subir / descer no elevador
#   F1            modo depuração | F2 pular para a próxima fase
#
# Para rodar:  python teste_coleta.py

import pygame

pygame.init()
tela = pygame.display.set_mode((800, 600))
pygame.display.set_caption("Operação Bilionário - teste da coleta")
relogio = pygame.time.Clock()

from mapa import Andar
from camera import CameraSala
from transiçao import Transicao
from depuraçao import desenhar_colisores
from personagens import FolhaSprites, Jogadora, AJUSTE_PES
from coletaveis import SistemaColeta

FASES = {
    "fase1": {"mapas": ["braian_terreo", "braian_andar1", "braian_andar2"], "comeco": "braian_terreo"},
    "fase2": {"mapas": ["mita_terreo", "mita_andar1", "mita_andar2"], "comeco": "mita_terreo"},
    "3a": {"mapas": ["jesen_subsolo", "jesen_terreo", "jesen_andar1", "jesen_andar2", "jesen_andar3"], "comeco": "jesen_terreo"},
    "3b": {"mapas": ["jesen_subsolo", "jesen_terreo", "jesen_andar1", "jesen_andar2", "jesen_andar3"], "comeco": "jesen_terreo"},
}
ORDEM = ["fase1", "fase2", "3a", "3b"]

ESCADAS_ENTRE = [{"jesen_subsolo", "jesen_terreo"}]
FASES_JESEN = ("3a", "3b")


def tipo_transicao(nome_fase, i_origem, i_destino, andar_origem):
    nomes = FASES[nome_fase]["mapas"]
    par = {nomes[i_origem], nomes[i_destino]}
    if par in ESCADAS_ENTRE:
        return "escada"
    if nome_fase in FASES_JESEN:
        return "porta"
    return andar_origem.visual_elevador


def carregar_fase(nome_fase):
    dados = FASES[nome_fase]
    andares = [Andar("assets/mapas/" + m) for m in dados["mapas"]]
    indice = dados["mapas"].index(dados["comeco"])
    return andares, indice


def ativar_andar(andares, indice):
    andar = andares[indice]
    camera = CameraSala(800, 600, *andar.imagem.get_size(), andar.salas)
    return andar, camera


def ponto_de_entrada(andar):
    if andar.inicio:
        return andar.inicio
    if andar.elevador:
        return andar.elevador.center
    return (andar.imagem.get_width() // 2, andar.imagem.get_height() // 2)


def desenhar_jogadora(tela, camera, jogadora):
    """A Jogadora.desenhar do Miguel usa câmera sem zoom; a CameraSala da Madi
    tem zoom (escala). Então aqui o sprite é aumentado/diminuído junto com o mapa."""
    imagem = jogadora.folha.imagem(jogadora.direcao, jogadora.quadro)
    escala = camera.escala
    tamanho = (max(1, round(imagem.get_width() * escala)), max(1, round(imagem.get_height() * escala)))
    imagem = pygame.transform.scale(imagem, tamanho)
    pes = camera.aplicar(pygame.Rect(jogadora.rect.centerx, jogadora.rect.bottom + AJUSTE_PES, 1, 1))
    tela.blit(imagem, imagem.get_rect(midbottom=pes.topleft))


transicao = Transicao(800, 600)
pendente = None
depurar = False
fonte = pygame.font.Font(None, 28)
fonte_pequena = pygame.font.Font(None, 18)

pos_fase = 0
andares, indice = carregar_fase(ORDEM[pos_fase])
andar, camera = ativar_andar(andares, indice)
coleta = SistemaColeta(andares, indice)

jogadora = Jogadora(0, 0, FolhaSprites("infiltrada"))
jogadora.rect.center = ponto_de_entrada(andar)

rodando = True
while rodando:
    dt = relogio.tick(60) / 1000

    # ---------- Eventos ----------
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            rodando = False
        if evento.type == pygame.KEYDOWN and not transicao.ativa:
            if evento.key == pygame.K_F1:
                depurar = not depurar
            if evento.key == pygame.K_F2:
                pendente = ("fase", None)
                transicao.iniciar("escada")
            elif andar.elevador and jogadora.rect.colliderect(andar.elevador):
                if evento.key == pygame.K_e and indice < len(andares) - 1:
                    pendente = ("andar", indice + 1)
                    transicao.iniciar(tipo_transicao(ORDEM[pos_fase], indice, indice + 1, andar))
                elif evento.key == pygame.K_q and indice > 0:
                    pendente = ("andar", indice - 1)
                    transicao.iniciar(tipo_transicao(ORDEM[pos_fase], indice, indice - 1, andar))

    # ---------- Fase concluída: vai sozinho para a próxima ----------
    if coleta.venceu and not transicao.ativa:
        pendente = ("fase", None)
        transicao.iniciar("escada")

    # ---------- Troca de andar / fase (no meio da transição) ----------
    if transicao.atualizar(dt):
        tipo, valor = pendente
        if tipo == "andar":
            indice = valor
            andar, camera = ativar_andar(andares, indice)
            jogadora.rect.center = ponto_de_entrada(andar)
        else:
            pos_fase = (pos_fase + 1) % len(ORDEM)
            andares, indice = carregar_fase(ORDEM[pos_fase])
            andar, camera = ativar_andar(andares, indice)
            coleta = SistemaColeta(andares, indice)
            jogadora.rect.center = ponto_de_entrada(andar)

    # ---------- Movimento + coleta (parados durante a transição) ----------
    teclas = pygame.key.get_pressed()
    if not transicao.ativa:
        jogadora.mover(dt, teclas, andar.paredes)
        coleta.atualizar(dt, indice, jogadora.rect, teclas)

    camera.visao_total = depurar
    camera.seguir(jogadora.rect, dt)

    # ---------- Desenho ----------
    tela.fill((0, 0, 0))
    area = camera.desenhar(tela, andar.imagem)
    if area:
        tela.set_clip(area)
    coleta.desenhar(tela, camera, indice, jogadora.rect, fonte_pequena)
    desenhar_jogadora(tela, camera, jogadora)
    if depurar:
        desenhar_colisores(tela, camera, andar, ORDEM[pos_fase], jogadora.rect, fonte_pequena)
    area_elevador = camera.aplicar(andar.elevador) if andar.elevador else None
    transicao.desenhar(tela, area_elevador)
    tela.set_clip(None)

    texto = fonte.render("Fase " + ORDEM[pos_fase] + " | " + andar.titulo, True, (255, 255, 255), (0, 0, 0))
    tela.blit(texto, (10, 10))
    coleta.desenhar_hud(tela, fonte)

    pygame.display.flip()

pygame.quit()
