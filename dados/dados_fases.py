# dados/dados_fases.py
# Tudo que muda de fase para fase fica AQUI (dados), e não no código do jogo.
# Para mudar uma piada, uma quantidade, um sprite ou a dificuldade, mexa só neste arquivo.
#
# Cada fase é um dicionário com:
#   nome                     nome completo da fase
#   empresa                  etiqueta do HUD e da tela de abertura (CoinBaixa, Mita, NVidro)
#   numero/titulo/subtitulo  como o nome aparece no HUD e na tela de abertura
#   objetivo                 frase da tela de abertura
#   andares                  arquivos dos mapas (mapas/<nome>.png + .tmj), de BAIXO para CIMA
#   andar_inicial            onde a jogadora começa
#   jogadora                 sprite da personagem (sprites/<nome>.png)
#   npcs                     quem patrulha -> sprite (sprites/<nome>.png; o robô aspirador é "robo")
#   porta_elevador           sprite da porta do elevador (None = escada, troca com fade)
#   velocidade_desconfianca  multiplica a subida da barra (igual para todas as fases)
#   fase_jesen               só na fase 3: "3a" (infiltrada) ou "3b" (esposa)
#   cor_hud                  cor de destaque do HUD nesta fase
#   itens                    lista de itens: nome, tipo (comum/exclusivo/raro), pontos,
#                            quantidade, cor, icone (PNG em assets/imagens/itens/) e
#                            mensagens (as piadas, uma é sorteada)

# Todas as mansões têm a MESMA dificuldade; o desafio são as ESTRELAS:
# achou 1/3 dos itens = 1 estrela, 2/3 = 2 estrelas, todos = 3 estrelas.
VELOCIDADE_DESCONFIANCA = 1.4

# Andares listados de BAIXO para CIMA: a tecla E sobe (próximo da lista) e Q desce (anterior).
FASES = [
    {
        "nome": "Fase 1 · Mansão do Braian (CoinBaixa)",
        "numero": "1",
        "empresa": "CoinBaixa",
        "titulo": "Mansão do Braian",
        "subtitulo": "a esposa",
        "objetivo": "Pegue os segredos cripto do Braian e saia da mansão pelo térreo.",
        "andares": ["braian_terreo", "braian_andar1", "braian_andar2"],
        "andar_inicial": "braian_terreo",
        "jogadora": "esposa_braian",
        "npcs": {"seguranca": "seguranca", "marido": "braian", "robo": "robo"},
        "porta_elevador": None,                       # escadaria: troca de andar com fade
        "velocidade_desconfianca": VELOCIDADE_DESCONFIANCA,
        "cor_hud": (247, 147, 26),                    # laranja bitcoin
        "itens": [
            {"nome": "Documento secreto", "icone": "documento.png", "tipo": "comum", "pontos": 1, "quantidade": 4, "cor": (90, 140, 255),
             "mensagens": ["Senha da carteira cripto, escrita num guardanapo. Segurança máxima.",
                           "Lista das 47 gavetas onde ele esconde carteiras.",
                           "Previsão do bitcoin: 'agora vai subir' (versão 847)."]},
            {"nome": "NFT de macaco triste", "icone": "macaco_triste.png", "tipo": "exclusivo", "pontos": 2, "quantidade": 3, "cor": (160, 110, 70),
             "mensagens": ["Comprado por 2 milhões. Hoje vale um pastel."]},
            {"nome": "Pen drive do Iate 3", "icone": "pendrive_iate.png", "tipo": "exclusivo", "pontos": 3, "quantidade": 2, "cor": (60, 200, 110),
             "mensagens": ["O iate 3 já foi vendido pra pagar o iate 4."]},
            {"nome": "Bitcoin original", "icone": "bitcoin.png", "tipo": "raro", "pontos": 10, "quantidade": 1, "cor": (247, 147, 26),
             "mensagens": ["O primeiro bitcoin da história. Ele guardava na gaveta de meias."]},
        ],
    },
    {
        "nome": "Fase 2 · Mansão do Marcos (Mita)",
        "numero": "2",
        "empresa": "Mita",
        "titulo": "Mansão do Marcos",
        "subtitulo": "a esposa",
        "objetivo": "Pegue os segredos do Marcos e saia da mansão pelo térreo.",
        "andares": ["mita_terreo", "mita_andar1", "mita_andar2"],
        "andar_inicial": "mita_terreo",
        "jogadora": "esposa_marcos",
        "npcs": {"seguranca": "seguranca", "marido": "marcos"},
        "porta_elevador": "elevador_porta_mita",
        "velocidade_desconfianca": VELOCIDADE_DESCONFIANCA,
        "cor_hud": (63, 160, 255),                    # azul Mita
        "itens": [
            {"nome": "Documento secreto", "icone": "documento.png", "tipo": "comum", "pontos": 1, "quantidade": 4, "cor": (90, 140, 255),
             "mensagens": ["Lista de tudo que o microfone do seu celular ouviu hoje.",
                           "Rascunho do novo nome da empresa (o 14º).",
                           "Planilha: 'pessoas que eu sigo pra ver se me seguem de volta'."]},
            {"nome": "Senha do Instagram do CR8", "icone": "senha_cr8.png", "tipo": "exclusivo", "pontos": 2, "quantidade": 3, "cor": (230, 70, 160),
             "mensagens": ["Senha: SIUUU123. Ele usa a mesma em tudo."]},
            {"nome": "Relatório dos directs da ex do Marcos", "icone": "relatorio_directs.png", "tipo": "exclusivo", "pontos": 3, "quantidade": 2, "cor": (200, 60, 60),
             "mensagens": ["Visualizou 47 stories dela hoje. Curtiu nenhum. Estratégia."]},
            {"nome": "Protótipo do Mita Glasses", "icone": "mita_glasses.png", "tipo": "raro", "pontos": 10, "quantidade": 1, "cor": (63, 210, 255),
             "mensagens": ["Ainda sem pernas no avatar, mas agora com óculos."]},
        ],
    },
    {
        "nome": "Fase 3A · Mansão do Jesen (a infiltrada)",
        "numero": "3A",
        "empresa": "NVidro",
        "titulo": "Mansão do Jesen",
        "subtitulo": "a infiltrada",
        "objetivo": "Roube as GPUs e as jaquetas do Jesen e saia da mansão pelo térreo.",
        "andares": ["jesen_subsolo", "jesen_terreo", "jesen_andar1", "jesen_andar2", "jesen_andar3"],
        "andar_inicial": "jesen_terreo",
        "jogadora": "infiltrada",
        "npcs": {"seguranca": "seguranca", "esposa": "esposa_jesen"},
        "fase_jesen": "3a",
        "porta_elevador": "elevador_porta_jesen",
        "velocidade_desconfianca": VELOCIDADE_DESCONFIANCA,
        "cor_hud": (118, 210, 30),                    # verde NVidro
        "itens": [
            {"nome": "Documento secreto", "icone": "documento.png", "tipo": "comum", "pontos": 1, "quantidade": 5, "cor": (90, 140, 255),
             "mensagens": ["Manual 'Como tirar a jaqueta'. Página 1: não tire.",
                           "Lista de compras: jaqueta, jaqueta, jaqueta.",
                           "Roteiro da palestra de 4 horas (2 só sobre a jaqueta)."]},
            {"nome": "GPU", "icone": "gpu.png", "tipo": "exclusivo", "pontos": 3, "quantidade": 3, "cor": (118, 185, 0),
             "mensagens": ["Preço: 1 rim e meio."]},
            {"nome": "Jaqueta de couro nº 147", "icone": "jaqueta_147.png", "tipo": "exclusivo", "pontos": 2, "quantidade": 3, "cor": (40, 40, 40),
             "mensagens": ["Igual às outras 199. Ele não vai perceber."]},
            {"nome": "GPU dourada", "icone": "gpu_dourada.png", "tipo": "raro", "pontos": 10, "quantidade": 1, "cor": (230, 190, 60),
             "mensagens": ["Edição limitada. Esquenta tanto que dá pra fritar um ovo."]},
        ],
    },
    {
        "nome": "Fase 3B · Mansão do Jesen (a esposa)",
        "numero": "3B",
        "empresa": "NVidro",
        "titulo": "Mansão do Jesen",
        "subtitulo": "a esposa",
        "objetivo": "Ache as provas de que o Jesen tem outra e saia da mansão pelo térreo.",
        "andares": ["jesen_subsolo", "jesen_terreo", "jesen_andar1", "jesen_andar2", "jesen_andar3"],
        "andar_inicial": "jesen_terreo",
        "jogadora": "esposa_jesen",
        "npcs": {"seguranca": "seguranca", "jesen": "jesen"},
        "fase_jesen": "3b",
        "porta_elevador": "elevador_porta_jesen",
        "velocidade_desconfianca": VELOCIDADE_DESCONFIANCA,
        "cor_hud": (150, 255, 60),                    # verde neon
        "itens": [
            {"nome": "Bilhete assinado 'J.'", "icone": "bilhete_j.png", "tipo": "comum", "pontos": 1, "quantidade": 4, "cor": (240, 240, 230),
             "mensagens": ["Tem um desenho de placa de vídeo no lugar do coração."]},
            {"nome": "Recibo de jantar em Taipei", "icone": "recibo_taipei.png", "tipo": "exclusivo", "pontos": 2, "quantidade": 3, "cor": (220, 210, 170),
             "mensagens": ["Duas sobremesas. Ele diz que comeu as duas."]},
            {"nome": "Jaqueta de couro tamanho P", "icone": "jaqueta_p.png", "tipo": "exclusivo", "pontos": 3, "quantidade": 3, "cor": (30, 30, 30),
             "mensagens": ["Ele usa G. Interessante..."]},
            {"nome": "Foto do Jesen com a outra", "icone": "foto_secreta.png", "tipo": "raro", "pontos": 10, "quantidade": 1, "cor": (240, 70, 110),
             "mensagens": ["Ele de jaqueta. Ela de jaqueta tamanho P. Tudo explicado."]},
        ],
    },
]

# A RUA DOS BILIONÁRIOS: cada porta do mapa "rua" leva a uma mansão.
# "fases" = índices em FASES; mais de uma = a jogadora escolhe a personagem na porta.
RUA = {"mapa": "rua", "sprite": "infiltrada"}
MANSOES = {
    "braian": {"titulo": "Mansão do Braian", "fases": [0]},
    "marcos": {"titulo": "Mansão do Marcos", "fases": [1]},
    "jesen": {"titulo": "Mansão do Jesen", "fases": [2, 3]},
}
# As mansões ficam trancadas e abrem em ordem (Braian -> Marcos -> Jesen):
# a próxima só abre quando a jogadora faz pelo menos estas estrelas na anterior.
ESTRELAS_PARA_LIBERAR = 1

# Quando a gaveta está vazia
VAZIO = ["Só tinha meias.", "Um carregador de celular de 2009.", "47 manuais de 'como ser bilionário'.",
         "Nada. Só poeira e um boleto.", "Um bilhete: 'aqui não, tente a próxima gaveta'."]

# Falas dos balões (quem -> lista). 'marido' usa a lista do marido da fase.
FALAS = {
    "braian": ["Querida, o bitcoin caiu, vamos ter que vender o terceiro iate.",
               "Amor, vendi o iate pra comprar outro iate. Foi investimento.",
               "Alguém viu minha carteira de cripto? Deixei em uma das 47 gavetas.",
               "O Bitcoin vai subir amanhã, eu sinto!", "Ninguém mexe nas minhas carteiras frias."],
    "marcos": ["Amor, mudei o nome da empresa de novo.",
               "Você viu o logo novo? Ficou azul, mas um azul diferente.",
               "Querida, por que tem alguém na câmera 37? Ah, sou eu.",
               "Onde deixei os documentos da Mita?", "Esses contratos precisam ficar trancados."],
    "esposa": ["Estranho... sumiu mais uma GPU da sala de servidores.",
               "Por que tem pegada de salto alto no closet das jaquetas?",
               "O Jesen vive trancado naquele laboratório...", "Não gosto de gente mexendo nas minhas coisas."],
    "jesen": ["Amor, foi só um jantar de negócios em Taipei!",
              "Por que você tá mexendo nas minhas jaquetas? São todas iguais!",
              "Larga esse recibo. Duas sobremesas é normal, eu como muito.",
              "Os chips da Nvidrus estão quase prontos.", "Ninguém pode acessar o subsolo sem autorização."],
    "seguranca": ["Ninguém passa sem crachá.", "Hm? Deve ter sido o robô aspirador.",
                  "Turno de 12 horas e nem um café...", "Tudo limpo por aqui.",
                  "Setor verificado, sem movimento.", "Fique atento aos corredores."],
    "robo": ["BIP! Intrusa detectada... brincadeira, era um farelo.", "BIP BIP. Sujeira nível bilionário.",
             "Bip... aspirando poeira.", "Bip-bop... rota de limpeza ativa."],
}

# ARMADILHAS E DESCONFIANÇA (parte do Tiago: entidades/npc.py, camera_seguranca.py, desconfianca.py)
# A barra só sobe quando a jogadora é FLAGRADA VASCULHANDO (segurando ESPAÇO num esconderijo):
#   - NPCs veem num semicírculo de 180° para a frente (o robô aspirador vê 360°)
#   - câmeras ligam e desligam; desligadas por 1.3x o tempo de vasculhar o móvel que elas cobrem
# Quanto cada tipo de ameaça enche a barra (por segundo, flagrando a jogadora)
DESCONFIANCA = {"camera": 22, "seguranca": 32, "marido": 35, "esposa": 35, "jesen": 38, "robo": 20}
ALCANCE_VISAO = {"seguranca": 210, "marido": 190, "esposa": 190, "jesen": 210, "robo": 150}
VELOCIDADE_NPC = {"seguranca": 70, "marido": 60, "esposa": 60, "jesen": 65, "robo": 55}
FATOR_TEMPO_CAMERA_DESLIGADA = 1.3     # câmera desligada = 1.3x o tempo de vasculhar
TEMPO_VASCULHAR_PADRAO = 1.5
TAXA_DESCIDA_DESCONFIANCA = 0.8        # a barra desce bem devagar quando ninguém flagra (pontos/seg)

# SENHAS (cofres e sala secreta): CADA COFRE tem a sua própria senha de 4 dígitos (sorteada em cada partida),
# e a pista diz de qual cofre ela é. A sala secreta (a "passagem" do mapa, atrás do quadro da cozinha do
# Jesen) tem outra senha. As pistas ficam escritas em papéis escondidos em gavetas/armários da mansão.
#
# COFRE DO ITEM RARO: todo cofre guarda um item RARO. Cada mansão tem um cofre escolhido para isso
# (o nome do esconderijo no mapa); os outros "cofres" do mapa viram móveis comuns, sem senha.
# Sem nome aqui (ou se o mapa não tiver esse cofre), o raro vai para o primeiro cofre que achar.
COFRE_DO_RARO = {
    "1": "Cofre de parede",                   # Braian: 1º andar
    "3A": "Cofre do quadro da caveira",       # Jesen: 2º andar, o quadro da caveira em chamas
    "3B": "Cofre do quadro da caveira",
}
DIGITOS_SENHA = 4
DESCONFIANCA_SENHA_ERRADA = 8          # errar a senha faz barulho: a barra sobe isso
DESCONFIANCA_ITEM_RARO = 15            # pegar o item raro chama atenção (coletaveis.py, ItemRaro)
PISTAS = {
    "cofre": ["Post-it colado embaixo da gaveta: '{cofre} = {senha}'. Segurança de bilionário.",
              "Anotado na mão, num guardanapo: '{senha}' (não é o telefone, é o {cofre}).",
              "Um papel escrito '{cofre}: {senha}. NÃO ESQUECER DE ESCONDER'."],
    "sala": ["Bilhete dobrado: 'o quadro da cozinha abre com {senha}'.",
             "Escrito atrás de uma foto: 'quarto secreto: {senha}'. Muito discreto."],
}

# O que o dono da casa diz quando pega a jogadora (pela fase: "1", "2", "3A", "3B")
FRASE_PEGA = {
    "1": "Querida, por que minha carteira de cripto está na sua bolsa?",
    "2": "Amor... você está levando o protótipo do Mita Glasses?",
    "3A": "Quem é você?! E por que está com a GPU do meu marido?!",
    "3B": "Amor, larga essa jaqueta. Eu posso explicar!",
}

# CAIXA DE CORREIO (parte do Gabriel: entregas.py)
# O que ela pega vai para a BOLSA. Para terminar a mansão: sair pela porta do térreo (E) e, na RUA,
# entregar a bolsa na caixa de correio da frente daquela mansão (tecla F). Só o que foi entregue conta
# (itens, pontos e estrelas). Antes de entregar, dá para voltar para dentro pela mesma porta (E).
TECLA_ENTREGA = "F"

# TEMPO: a cada limite que ela passa, perde 1 estrela (6 min = -1, 8 min = -2, 10 min = -3).
# (segundos; o relógio anda dentro da mansão e na rua até a entrega — pausa e telas não contam)
LIMITES_TEMPO = [6 * 60, 8 * 60, 10 * 60]
TEMPO_ESTRELAS = {"1": LIMITES_TEMPO, "2": LIMITES_TEMPO, "3A": LIMITES_TEMPO, "3B": LIMITES_TEMPO}

# FASE 3B (a esposa): em vez da barra de desconfiança, os FLAGRAS. Cada vez que um segurança
# (ou o Jesen, o robô ou uma câmera) vê ela VASCULHANDO, ele ameaça contar para o marido.
# No 5º flagra, contaram tudo: derrota.
FASES_COM_FLAGRAS = ("3b",)
FLAGRAS_MAXIMO = 5
ESPERA_ENTRE_FLAGRAS = 4.0     # o mesmo segurança só conta de novo depois desse tempo (segundos)
FALAS_FLAGRA = {
    "seguranca": ["Madame... vou ter que contar isso pro Sr. Jesen.",
                  "Isso vai direto pro seu marido!",
                  "Anotado. O patrão vai saber disso.",
                  "Vou ligar pro Sr. Jesen agora mesmo."],
    "jesen": ["Amor... o que você está procurando aí?", "Querida, isso aí é meu. Larga."],
    "robo": ["BIP! Relatório enviado ao Sr. Jesen.", "BIP BIP. Comportamento suspeito registrado."],
    "camera": ["A câmera gravou você!", "Câmera: gravado e enviado ao Jesen!"],
}

# SALA SECRETA (suíte atrás do quadro da cozinha, 2º andar do Jesen):
#   "facial": a personagem tem o rosto cadastrado e entra direto (a infiltrada, fase 3A)
#   "senha":  a facial é negada e ela precisa digitar a senha; ERROU = AUTODESTRUIÇÃO = derrota
ACESSO_SALA_SECRETA = {"3a": "facial", "3b": "senha"}
FALA_FACIAL_OK = "Ainda bem que ele cadastrou a minha facial... sou horrível com senhas!"
FALA_FACIAL_NEGADA = "FACIAL NEGADA. DIGITE A SENHA."
# O que fica guardado dentro da sala secreta (vai para os móveis de lá primeiro)
ITENS_SALA_SECRETA = {"3a": "GPU", "3b": "Jaqueta de couro tamanho P"}

# Créditos da tela inicial: (nome, o que fez). Troquem/completem com os nomes da equipe.
CREDITOS = [
    ("Josiel", "HUD, fases, sons e rua"),
    ("Miguel", "Mapas e personagens"),
    ("Madi", "Mapas, câmera das salas e transições"),
    ("Tiago", "Armadilhas, NPCs e desconfiança"),
    ("Gabriel", "Estrutura, coleta, senhas, caixa de correio e tempo"),
    ("Felipe", "Escolha de fase, recordes, estrelas e telas"),
]
CREDITOS_EXTRAS = [
    "Sprites e peças de cenário: Liberated Pixel Cup (LPC), CC-BY-SA - ver CREDITOS_LPC.txt",
    "Música e efeitos sonoros: originais, feitos para o jogo",
]
