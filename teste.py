import pygame
pygame.init()
tela = pygame.display.set_mode((800, 600))  
relogio = pygame.time.Clock()



from mapa import Andar
from camera import Camera, CameraSala
from transiçao import Transicao
from depuraçao import desenhar_colisores
from personagens import FolhaSprites, Jogadora
FASES = {
    "fase1": {"mansao": "coinbaixa", "mapas": ["braian_terreo", "braian_andar1", "braian_andar2"], "comeco": "braian_terreo"},
    "fase2": {"mansao": "mita", "mapas": ["mita_terreo", "mita_andar1", "mita_andar2"], "comeco": "mita_terreo"},
    "3a": {"mansao": "nvidrus", "mapas": ["jesen_subsolo", "jesen_terreo", "jesen_andar1", "jesen_andar2", "jesen_andar3"], "comeco": "jesen_terreo"},
    "3b": {"mansao": "nvidrus", "mapas": ["jesen_subsolo", "jesen_terreo", "jesen_andar1", "jesen_andar2", "jesen_andar3"], "comeco": "jesen_terreo"},
}
MANSAO_DA_FASE = {nome: dados["mansao"] for nome, dados in FASES.items()}
ORDEM = ["fase1", "fase2", "3a", "3b"]

ESCADAS_ENTRE = [{"jesen_subsolo", "jesen_terreo"}]
FASES_JESEN = ("3a", "3b")
MARGEM_PORTA = 48
MARGEM_CORREIO = 32


def perto(rect_jogadora, rect, margem):
    return rect_jogadora.colliderect(rect.inflate(margem * 2, margem * 2))


def pode_entregar():
    return True   # troque pela sua regra quando os itens existirem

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
        andares = [Andar("mapas/" + m) for m in dados["mapas"]]
        indice = dados["mapas"].index(dados["comeco"])
        return andares, indice


def ativar_andar(andares, indice, nome_fase):
    andar = andares[indice]
    larg, alt = andar.imagem.get_size()
    nome_mapa = FASES[nome_fase]["mapas"][indice]

    limites = {}
    if nome_fase in FASES_JESEN and nome_mapa == "jesen_andar2":   # ajuste o nome do mapa se preciso
        for nome, rect in andar.salas:
            if rect.collidepoint(larg * 0.5, alt * 0.08):          # acha o corredor pela posição
                limites[nome] = rect.copy()                        # o corredor inteiro vira o limite
                break

    camera = CameraSala(800, 600, larg, alt, andar.salas, limites=limites)
    return andar, camera

def ponto_de_entrada(andar, chegando_de_elevador=False):
    if chegando_de_elevador and andar.elevador:
        return andar.elevador.center
    if andar.inicio:
        return andar.inicio
    if andar.elevador:
        return andar.elevador.center
    return (andar.imagem.get_width() // 2, andar.imagem.get_height() // 2)

rua = Andar("mapas/mapa_da_rua")


def ativar_rua():
    larg, alt = rua.imagem.get_size()
    return rua, CameraSala(800, 600, larg, alt, rua.salas)

transicao = Transicao(800, 600)
pendente = None 
depurar = False
fonte_pequena = pygame.font.Font(None, 18)
pos_fase = 0
andares, indice = carregar_fase(ORDEM[pos_fase])
na_rua = True
andar, camera = ativar_rua()

jogadora = Jogadora(0, 0, FolhaSprites("esposa_braian"))
jogadora.rect.center = rua.inicios[MANSAO_DA_FASE[ORDEM[pos_fase]]]
fonte = pygame.font.Font(None, 28)
rodando = True
while rodando:

    dt = min(relogio.tick(60) / 1000, 1 / 20)


    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            rodando = False
        if evento.type == pygame.KEYDOWN and not transicao.ativa:
            mansao = MANSAO_DA_FASE[ORDEM[pos_fase]]
            if evento.key == pygame.K_F1:
                depurar = not depurar
            elif evento.key == pygame.K_F2:
                pendente = ("fase", None)
                transicao.iniciar("escada")
            elif na_rua:
                if evento.key == pygame.K_e:
                    if perto(jogadora.rect, rua.portas[mansao], MARGEM_PORTA):
                        pendente = ("entrar", None)
                        transicao.iniciar("escada")
            elif andar.elevador and jogadora.rect.colliderect(andar.elevador):
                if evento.key == pygame.K_e and indice < len(andares) - 1:
                    pendente = ("andar", indice + 1)
                    transicao.iniciar(tipo_transicao(ORDEM[pos_fase], indice, indice + 1, andar))
                elif evento.key == pygame.K_q and indice > 0:
                    pendente = ("andar", indice - 1)
                    transicao.iniciar(tipo_transicao(ORDEM[pos_fase], indice, indice - 1, andar))

            elif evento.key == pygame.K_f and andar.saida and jogadora.rect.colliderect(andar.saida):
                pendente = ("sair", None)
                transicao.iniciar("escada")
    if transicao.atualizar(dt) and pendente is not None:
        tipo, valor = pendente
        pendente = None
        if tipo == "entrar":
            na_rua = False
            andar, camera = ativar_andar(andares, indice, ORDEM[pos_fase])
            jogadora.rect.center = ponto_de_entrada(andar)
        elif tipo == "sair":
            na_rua = True
            andar, camera = ativar_rua()
            jogadora.rect.center = rua.inicios[MANSAO_DA_FASE[ORDEM[pos_fase]]]
        elif tipo == "andar":
            indice = valor
            andar, camera = ativar_andar(andares, indice, ORDEM[pos_fase])
            jogadora.rect.center = ponto_de_entrada(andar, chegando_de_elevador=True)
        elif tipo == "teleporte":
            jogadora.rect.center = valor
        else:
            nova_pos = (pos_fase + 1) % len(ORDEM)
            novos, novo_indice = carregar_fase(ORDEM[nova_pos])
            if novos:
                pos_fase = nova_pos
                andares, indice = novos, novo_indice
                na_rua = True
                andar, camera = ativar_rua()
                jogadora.rect.center = rua.inicios[MANSAO_DA_FASE[ORDEM[pos_fase]]]
                quarto_liberado = False

    if not transicao.ativa:
        jogadora.mover(dt, pygame.key.get_pressed(), andar.paredes)


    camera.visao_total = depurar or na_rua
    camera.seguir(jogadora.rect, dt)
    camera.seguir(jogadora.rect, dt)

    tela.fill((0, 0, 0))
    area = camera.desenhar(tela, andar.imagem)
    camera.escurecer(tela, area)
    if area:
        tela.set_clip(area)
    jogadora.desenhar(tela, camera)
    if depurar:
        desenhar_colisores(tela, camera, andar, ORDEM[pos_fase], jogadora.rect, fonte_pequena)
    mansao = MANSAO_DA_FASE[ORDEM[pos_fase]]
    if na_rua:
        ref = rua.portas[mansao]
    elif pendente and pendente[0] == "sair" and transicao.ativa:
        ref = andar.saida
    else:
        ref = andar.elevador
    area_elevador = camera.aplicar(ref) if ref else None
    transicao.desenhar(tela, area_elevador)
    tela.set_clip(None)
    dica = ""
    if na_rua and not transicao.ativa:
        if perto(jogadora.rect, rua.portas[mansao], MARGEM_PORTA):
            dica = "E - abrir a porta"
        else:
            for nome, r in rua.portas.items():
                if nome != mansao and perto(jogadora.rect, r, MARGEM_PORTA):
                    dica = "Porta trancada"
    elif andar.saida and jogadora.rect.colliderect(andar.saida):
        dica = "F - sair para a rua"
    if dica:
        t = fonte.render(dica, True, (255, 255, 255), (0, 0, 0))
        tela.blit(t, t.get_rect(midbottom=(400, 590)))
    texto = fonte.render("Fase " + ORDEM[pos_fase] + " | " + andar.titulo, True, (255, 255, 255), (0, 0, 0))
    tela.blit(texto, (10, 10))

    pygame.display.flip()

pygame.quit()   