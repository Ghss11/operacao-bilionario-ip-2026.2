
import pygame

PAREDE = (255, 60, 60)
PAREDE_FASE = (255, 140, 0)
PAREDE_FASE_INATIVA = (120, 120, 120)
SALA = (60, 255, 60)
ESCONDERIJO = (60, 160, 255)
ITEM = (255, 0, 255)
CAMERA_AREA = (255, 200, 0)
PATRULHA = (0, 255, 255)
ELEVADOR = (255, 255, 0)
INICIO = (255, 255, 255)
ENTREGA = (0, 255, 200)


def _ponto(camera, x, y):
    return camera.aplicar(pygame.Rect(x, y, 1, 1)).topleft


def _rotulo(tela, fonte, texto, cor, pos):
    tela.blit(fonte.render(texto, True, cor, (0, 0, 0)), pos)


def desenhar_colisores(tela, camera, andar, fase, jogadora, fonte):
    camada = pygame.Surface(tela.get_size(), pygame.SRCALPHA)  


    for nome, rect in andar.salas:
        r = camera.aplicar(rect)
        pygame.draw.rect(tela, SALA, r, 1)
        _rotulo(tela, fonte, nome, SALA, (r.x + 3, r.y + 3))


    for rect in andar.paredes:
        r = camera.aplicar(rect)
        pygame.draw.rect(camada, PAREDE + (70,), r)
        pygame.draw.rect(tela, PAREDE, r, 1)


    for fases, rect in getattr(andar, "paredes_de_fase", []):
        ativa = fase in fases
        cor = PAREDE_FASE if ativa else PAREDE_FASE_INATIVA
        r = camera.aplicar(rect)
        if ativa:
            pygame.draw.rect(camada, cor + (110,), r)
        pygame.draw.rect(tela, cor, r, 2)
        _rotulo(tela, fonte, "so " + ",".join(fases), cor, (r.x, r.y - 14))

    tela.blit(camada, (0, 0))


    for esc in andar.esconderijos:
        r = camera.aplicar(esc["rect"])
        pygame.draw.rect(tela, ESCONDERIJO, r, 2)
        _rotulo(tela, fonte, esc["nome"], ESCONDERIJO, (r.x, r.y - 14))
    for rect in andar.itens_livres:
        pygame.draw.rect(tela, ITEM, camera.aplicar(rect), 2)


    for cam in andar.cameras:
        pygame.draw.rect(tela, CAMERA_AREA, camera.aplicar(cam["rect"]), 1)
        pygame.draw.circle(tela, CAMERA_AREA, _ponto(camera, *cam["posicao"]), 6)


    for ronda in andar.patrulhas:
        pontos = [_ponto(camera, x, y) for x, y in ronda["pontos"]]
        if len(pontos) > 1:
            pygame.draw.lines(tela, PATRULHA, False, pontos, 2)
        for p in pontos:
            pygame.draw.circle(tela, PATRULHA, p, 4)
        _rotulo(tela, fonte, ronda["quem"], PATRULHA, (pontos[0][0] + 6, pontos[0][1]))


    if andar.elevador:
        pygame.draw.rect(tela, ELEVADOR, camera.aplicar(andar.elevador), 3)
    if andar.inicio:
        pygame.draw.circle(tela, INICIO, _ponto(camera, *andar.inicio), 7, 2)
    if andar.entrega:
        pygame.draw.rect(tela, ENTREGA, camera.aplicar(andar.entrega), 3)


    pygame.draw.rect(tela, (255, 255, 255), camera.aplicar(jogadora), 1)

    sala = "nenhuma"
    for nome, rect in andar.salas:
        if rect.collidepoint(jogadora.center):
            sala = nome
    linhas = [
        "DEPURAR (F1 desliga)",
        "fase %s | %s" % (fase, andar.titulo),
        "jogadora: %d, %d | sala: %s" % (jogadora.centerx, jogadora.centery, sala),
        "paredes %d | esconderijos %d | cameras %d | patrulhas %d" % (
            len(andar.paredes), len(andar.esconderijos), len(andar.cameras), len(andar.patrulhas)),
    ]
    for i, linha in enumerate(linhas):
        _rotulo(tela, fonte, linha, (255, 255, 0), (8, tela.get_height() - 22 * (len(linhas) - i)))