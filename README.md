# Operação Bilionário

Jogo 2D de furtividade e coleta feito em Python + Pygame para a disciplina de
Introdução à Programação (2026.2).

## Como rodar

```bash
pip install -r requirements.txt
python main.py
```

(`python teste.py` também abre o mesmo jogo.)

## Como jogar

- **Tela inicial:** W/S, setas ou mouse para escolher, ENTER para confirmar.
- **Jogar** abre a **escolha de mansão** (tela do Felipe). Ela também aparece depois de
  cada mansão concluída. A Mansão do Marcos abre com 1 estrela no Braian, e a do Jesen
  com 1 no Marcos. Depois de abertas, as mansões nunca fecham de novo (nem depois da
  última fase). **R** vai para a Rua dos Bilionários (lá, **E** na porta entra e
  **TAB** volta para a escolha). No Jesen você escolhe com quem jogar (infiltrada ou esposa),
  sempre, mesmo depois de terminar com uma delas.
- **Na mansão:**
  - **ESPAÇO (segurar)** perto de um móvel: revistar. O que você acha vai para a **BOLSA**.
  - **E / Q** no elevador ou na escada: subir / descer.
  - **E** na porta de saída do térreo: sair para a rua levando a bolsa (a missão continua).
    No Jesen a porta de saída fica na parede da sala "Saída", longe da escada.
  - **I** mostra/esconde as tarefas, **M** liga/desliga o som, **ESC/P** pausa.
- **Na rua, depois de sair:** leve a bolsa até a **caixa de correio da frente da mansão**
  (ela fica piscando) e aperte **F**: tudo o que estava na bolsa passa a contar (itens,
  pontos, estrelas e a lista do HUD) e **a missão continua**: **E** na mesma porta volta
  para dentro. Para **encerrar a mansão**, aperte **F** no correio de bolsa vazia e
  confirme com **F** de novo. Entregou todos os itens? A mansão termina sozinha.
- **Estrelas:** entregar 1/3 dos itens = 1 estrela, 2/3 = 2, todos = 3.
- **Tempo:** o relógio anda até você encerrar a mansão (na rua também). Aos **6 min** perde 1 estrela,
  aos **8 min** outra e aos **10 min** a última.
- **Desconfiança:** só sobe quando alguém te FLAGRA VASCULHANDO. Seguranças e donos
  da casa veem num semicírculo de 180° para a frente; o robô aspirador vê 360°;
  as câmeras ligam e desligam. Se a barra chegar a 100%, você é pega.
- **Fase 3B (a esposa):** não tem barra. Cada vez que um segurança (ou o Jesen, o robô ou
  uma câmera) te vê vasculhando é um **flagra**, e ele ameaça contar para o marido.
  No 5º flagra contam tudo: derrota. A vitória e a autodestruição da esposa têm telas próprias.

### Senhas

- **Cofres:** todo cofre guarda um item **raro**, e cada cofre tem a **sua** senha de 4
  números (a pista diz de qual cofre ela é). Aperte **ESPAÇO** no cofre e digite a senha.
  No Braian é o cofre de parede (1º andar); no Jesen, o **quadro da caveira** (2º andar).
- **Sala secreta (Mansão do Jesen, 2º andar):** o quadro da cozinha esconde um
  teclado. Aperte **E** nele e digite a senha para abrir a passagem para a suíte.
- As senhas estão escritas em **pistas** escondidas em gavetas e armários. Quando você
  acha uma, ela vai para o **caderninho de senhas** (canto de baixo, à esquerda).
- Errar a senha faz barulho: a desconfiança sobe.

- **Fim da mansão:** terminar com **0 estrelas** (sair sem entregar nada, entregar menos de 1/3
  dos itens ou o relógio tirar todas) é **MISSÃO FRACASSADA**, não vitória.

### Robô testador

Testa o jogo sozinho, sem ninguém precisar jogar fase por fase:

```bash
python ferramentas/testar_jogo.py            # completo (uns 2 a 4 minutos)
python ferramentas/testar_jogo.py --rapido   # só carregamento, mapas e regras (uns 30 s)
python ferramentas/testar_jogo.py --sorteios 3   # cada robô joga 3 partidas por fase
```

Ele confere se todas as fases e telas abrem, se dá para chegar em todos os móveis, itens, escadas,
portas e caixas de correio, se as regras estão certas (itens, cofres, senhas, pistas, relógio, sair sem
nada = derrota) e põe três robôs para jogar cada fase (o que vai direto nos itens, o que revista tudo e
o que não se esconde dos seguranças). No fim mostra os bugs, a dificuldade de cada fase e sugestões, e
salva tudo em `ferramentas/relatorio_testes.md`.

### Atalhos da apresentação

F1 depuração (paredes, visão dos NPCs e todas as senhas) · F2 próxima mansão ·
F3 reinicia a mansão · F4 imortal · F11 tela cheia.

## Quem fez o quê

| Quem | Parte | Arquivos |
|------|-------|----------|
| Josiel | HUD, fases, sons e rua | `hud.py`, `sons.py`, `tela_inicial.py`, `dados/dados_fases.py`, `assets/` |
| Miguel | Mapas e personagens | `personagens.py`, `sprites/`, mapas da Mita |
| Madi | Mapas, câmera das salas, transições, passagens | `mapa.py`, `camera.py`, `transiçao.py`, `depuraçao.py`, mapas |
| Tiago | Armadilhas, NPCs e desconfiança | `entidades/` |
| Gabriel | Coletáveis (herança), estrutura, senhas, caixa de correio, tempo e flagras | `coletaveis.py`, `senhas.py`, `entregas.py`, integração em `teste.py` |
| Felipe | Escolha de fase, recordes, estrelas e telas | `cenas/tela_escolha_fase.py`, `recordes.py` |
