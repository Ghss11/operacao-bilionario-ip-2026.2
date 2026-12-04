import pygame
pygame.init()
tela = pygame.display.set_mode((800, 600))  
relogio = pygame.time.Clock()



from mapa import Andar
from camera import Camera, CameraSala
from transiçao import Transicao
from depuraçao import desenhar_colisores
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

transicao = Transicao(800, 600)
pendente = None 
depurar = False
fonte_pequena = pygame.font.Font(None, 18)
pos_fase = 0
andares, indice = carregar_fase(ORDEM[pos_fase])
andar, camera = ativar_andar(andares, indice)


jogadora = pygame.Rect(400, 400, 30, 30)
jogadora.center = ponto_de_entrada(andar)
fonte = pygame.font.Font(None, 28)
rodando = True
while rodando:

    dt = relogio.tick(60) / 1000


    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            rodando = False
        if evento.type == pygame.KEYDOWN and not transicao.ativa:
            if evento.key == pygame.K_F1:
                depurar = not depurar
            if evento.key == pygame.K_F2:
                pendente = ("fase", None)
                transicao.iniciar("escada")
            elif andar.elevador and jogadora.colliderect(andar.elevador):
                if evento.key == pygame.K_e and indice < len(andares) - 1:
                    pendente = ("andar", indice + 1)
                    transicao.iniciar(tipo_transicao(ORDEM[pos_fase], indice, indice + 1, andar))
                elif evento.key == pygame.K_q and indice > 0:
                    pendente = ("andar", indice - 1)
                    transicao.iniciar(tipo_transicao(ORDEM[pos_fase], indice, indice - 1, andar))
    if transicao.atualizar(dt):
        tipo, valor = pendente
        if tipo == "andar":
            indice = valor
            andar, camera = ativar_andar(andares, indice)
            jogadora.center = ponto_de_entrada(andar)
        else:   
            nova_pos = (pos_fase + 1) % len(ORDEM)
            novos, novo_indice = carregar_fase(ORDEM[nova_pos])
            if novos:
                pos_fase = nova_pos
                andares, indice = novos, novo_indice
                andar, camera = ativar_andar(andares, indice)
                jogadora.center = ponto_de_entrada(andar)

    if not transicao.ativa:
        teclas = pygame.key.get_pressed()

    if teclas[pygame.K_LEFT]:
        jogadora.x -= 4
    teclas = pygame.key.get_pressed()
    if teclas[pygame.K_LEFT]:
        jogadora.x -= 4
    if teclas[pygame.K_RIGHT]:
        jogadora.x += 4
    if teclas[pygame.K_UP]:
        jogadora.y -= 4
    if teclas[pygame.K_DOWN]:
        jogadora.y += 4


    camera.visao_total = depurar
    camera.seguir(jogadora, dt)
    camera.seguir(jogadora, dt)

    tela.fill((0, 0, 0))
    area = camera.desenhar(tela, andar.imagem)       
    if area:
        tela.set_clip(area)                          
    pygame.draw.rect(tela, (255, 0, 0), camera.aplicar(jogadora))
    if depurar:
        desenhar_colisores(tela, camera, andar, ORDEM[pos_fase], jogadora, fonte_pequena)
    area_elevador = camera.aplicar(andar.elevador) if andar.elevador else None
    transicao.desenhar(tela, area_elevador)
    tela.set_clip(None)

    texto = fonte.render("Fase " + ORDEM[pos_fase] + " | " + andar.titulo, True, (255, 255, 255), (0, 0, 0))
    tela.blit(texto, (10, 10))

    pygame.display.flip()

pygame.quit()