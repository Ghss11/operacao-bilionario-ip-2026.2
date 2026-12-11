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
- **Jogar** abre a **escolha de mansão** (tela do Louro). Ela também aparece depois de
  cada mansão concluída. A Mansão do Marcos abre com 2 estrelas no Braian, e a do Jesen
  com 2 no Marcos. **R** vai para a Rua dos Bilionários (lá, **E** na porta entra e
  **TAB** volta para a escolha). No Jesen você escolhe com quem jogar (infiltrada ou esposa).
- **Na mansão:**
  - **ESPAÇO (segurar)** perto de um móvel: revistar. O que você acha vai para a **BOLSA**.
  - **F** na **caixa de correio** do térreo: entregar o que está na bolsa. Só o que foi
    entregue conta (itens, pontos e estrelas).
  - **E / Q** no elevador ou na escada: subir / descer.
  - **E** na porta de saída do térreo: sair da mansão (com coisa na bolsa, o jogo avisa antes).
  - **I** mostra/esconde as tarefas, **M** liga/desliga o som, **ESC/P** pausa.
- **Estrelas:** entregar 1/3 dos itens = 1 estrela, 2/3 = 2, todos = 3.
- **Tempo:** cada mansão tem um tempo bom (Braian e Marcos: 4 min; Jesen: 6 min). Passou
  dele, perde 1 estrela; passou do tempo máximo (6 min / 9 min), perde 2.
- **Desconfiança:** só sobe quando alguém te FLAGRA VASCULHANDO. Seguranças e donos
  da casa veem num semicírculo de 180° para a frente; o robô aspirador vê 360°;
  as câmeras ligam e desligam. Se a barra chegar a 100%, você é pega.
- **Fase 3B (a esposa):** não tem barra. Cada vez que um segurança (ou o Jesen, o robô ou
  uma câmera) te vê vasculhando é um **flagra**, e ele ameaça contar para o marido.
  No 5º flagra contam tudo: derrota.

### Senhas

- **Cofres:** os móveis do tipo cofre estão trancados. Aperte **ESPAÇO** no cofre e
  digite a senha de 4 números. Uma senha abre todos os cofres da mansão. O item
  raro de cada mansão está sempre dentro de um cofre.
- **Sala secreta (Mansão do Jesen, 2º andar):** o quadro da cozinha esconde um
  teclado. Aperte **E** nele e digite a senha para abrir a passagem para a suíte.
- As senhas estão escritas em **pistas** escondidas em gavetas e armários. Quando você
  acha uma, ela vai para o **caderninho de senhas** (canto de baixo, à esquerda).
- Errar a senha faz barulho: a desconfiança sobe.

### Atalhos da apresentação

F1 depuração (paredes, visão dos NPCs e todas as senhas) · F2 próxima mansão ·
F3 reinicia a mansão · F4 imortal · F11 tela cheia.

## Quem fez o quê

| Quem | Parte | Arquivos |
|------|-------|----------|
| Josiel | HUD, fases, sons, rua, estrelas, telas | `hud.py`, `sons.py`, `tela_inicial.py`, `dados/dados_fases.py`, `assets/` |
| Miguel | Mapas e personagens | `personagens.py`, `sprites/`, mapas da Mita |
| Madi | Mapas, câmera das salas, transições, passagens | `mapa.py`, `camera.py`, `transiçao.py`, `depuraçao.py`, mapas |
| Tiago | Armadilhas, NPCs e desconfiança | `entidades/` |
| Gabriel | Estrutura, coleta, senhas, caixa de correio, tempo e flagras | `senhas.py`, `entregas.py`, integração em `teste.py` |
| Louro | Escolha de fase e recordes | `cenas/tela_escolha_fase.py`, `recordes.py` |
