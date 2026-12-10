# Configurações de comportamento, velocidade, visão e desconfiança das armadilhas e NPCs

ALCANCE_VISAO = {
    "seguranca": 210,
    "marido": 190,
    "esposa": 190,
    "jesen": 210,
    "robo": 150,
}

VELOCIDADE_NPC = {
    "seguranca": 70,
    "marido": 60,
    "esposa": 60,
    "jesen": 65,
    "robo": 55,
}

DESCONFIANCA = {
    "camera": 22,
    "seguranca": 32,
    "marido": 35,
    "esposa": 35,
    "jesen": 38,
    "robo": 20,
}

# Tempo em que a câmera fica desligada = 1.3x o tempo de vasculhar o esconderijo coberto por ela
FATOR_TEMPO_CAMERA_DESLIGADA = 1.3
TEMPO_VASCULHAR_PADRAO = 1.5

# Queda bem lenta da barra de desconfiança quando ninguém flagra a jogadora (pontos/seg)
TAXA_DESCIDA_DESCONFIANCA = 0.8

NPCS_FASE = {
    "fase1": {"marido": "braian"},
    "fase2": {"marido": "marcos"},
    "3a": {"marido": "esposa"},
    "3b": {"marido": "jesen"},
}

FALAS = {
    "seguranca": [
        "Tudo limpo por aqui.",
        "Setor verificado, sem movimento.",
        "Fique atento aos corredores.",
    ],
    "braian": [
        "O Bitcoin vai subir amanhã, eu sinto!",
        "Ninguém mexe nas minhas carteiras frias.",
        "Preciso checar os servidores de mineração.",
    ],
    "marcos": [
        "Onde deixei os documentos da Mita?",
        "Esses contratos precisam ficar trancados.",
    ],
    "esposa": [
        "O Jesen vive trancado naquele laboratório...",
        "Não gosto de gente mexendo nas minhas coisas.",
    ],
    "jesen": [
        "Os chips da Nvidrus estão quase prontos.",
        "Ninguém pode acessar o subsolo sem autorização.",
    ],
    "robo": [
        "Bip... aspirando poeira.",
        "Bip-bop... rota de limpeza ativa.",
    ],
}