import pygame


def trocar_andar(andares, indice, tecla, jogadora_rect):
    elevador = andares[indice].elevador
    if not (elevador and jogadora_rect.colliderect(elevador)):
        return indice
    if tecla == pygame.K_e and indice < len(andares) - 1:
        return indice + 1
    if tecla == pygame.K_q and indice > 0:
        return indice - 1
    return indice