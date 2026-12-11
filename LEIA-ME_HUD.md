# Operação Bilionário · HUD, dados das fases, sons e atalhos

Esta é a minha parte do jogo: tudo que aparece por cima do mapa (HUD), os dados das 4 fases,
os sons e a música, e os atalhos da apresentação.

## O que foi feito

- **Rua dos Bilionários:** o jogo começa na rua; a jogadora entra na mansão que quiser (E na porta). Na porta do Jesen escolhe a personagem (infiltrada ou esposa). Mapa em `assets/mapas/rua.png` + `rua.tmj`
- **Estrelas no lugar de níveis:** todas as mansões têm a mesma dificuldade; achou 1/3 dos itens = 1 estrela, 2/3 = 2, todos = 3. Sai pela caixa de correio (E) quando quiser; se for pega, 0 estrelas. Tela de resultado com recorde

- **Tela de abertura de cada fase:** nome da empresa (CoinBaixa, Mita, NVidro), nome da mansão, subtítulo, objetivo e dificuldade
- **Cabeçalho do HUD:** etiqueta da empresa, nome da mansão e andar atual
- **Lista de itens:** cada coletável com o seu ícone em pixel art (13 ícones), contador e pontos
- **Animação da coleta:** o ícone voa da personagem até a lista, os pontos sobem flutuando, "ITEM RARO!" para itens raros, "COMPLETO!" e "TUDO COLETADO!"
- **Barra de desconfiança:** muda de cor, brilha quando dá um pulo e mostra "CUIDADO!" acima de 75%
- **Nome do andar, piadas dos itens, avisos e dicas de tecla**
- **Sons:** 11 efeitos originais
- **Música:** tema original em duas versões (furtiva e perseguição), que troca sozinho com a desconfiança
- **Robô aspirador:** sprite novo em `assets/imagens/sprites/robo.png` (4 direções x 9 quadros, formato do LPC)
- **Atalhos:** F2, F3, F4, M, F11 e I (esconde / mostra a lista de tarefas)

## Arquivos

```
hud.py                    o HUD inteiro
sons.py                   efeitos sonoros e música
atalhos.py                teclas da apresentação
exemplo_hud.py            demonstração que roda sozinha (e modelo para a cena da fase)
dados/
    __init__.py
    dados_fases.py        as 4 fases: mapas, personagens, NPCs, itens, piadas, falas, dificuldade
assets/
    sons/                 11 efeitos + musica_furtiva.wav + musica_perseguicao.wav
    imagens/itens/        14 ícones (coletáveis + gaveta vazia)
    imagens/sprites/      robo.png (robô aspirador)
    mapas/                rua.png + rua.tmj (a Rua dos Bilionários)
ferramentas/
    gerar_sons.py         recria os sons e a música
    gerar_robo.py         recria o robô
    gerar_icones.py       recria os ícones (precisa do Pillow)
exemplos/
    modelo_rua_e_estrelas.py   referência: rua, estrelas e saída funcionando no testador
```

## Passo 1 · Onde está cada coisa

Os arquivos já estão nas pastas do jogo: os `.py` na pasta principal, os dados em `dados/`, e sons, ícones, robô e mapa da rua dentro de `assets/`. Nada precisa ser copiado.

## Passo 2 · Testar sozinho

```
python exemplo_hud.py
```

| Tecla | O que faz |
|---|---|
| C | pega um item (com a animação) |
| V | gaveta vazia |
| D / S | sobe / desce a desconfiança (acima de 75% a música acelera) |
| A | troca de andar |
| segurar ESPAÇO | barrinha de revistar |
| I | esconde / mostra a lista de tarefas |
| F2 / F3 / F4 / M / F11 | próxima fase, reinicia, imortal, som, tela cheia |
| ESC | sai |

## Passo 3 · Ligar na cena da fase

As linhas com `# HUD` são as que a cena da fase precisa ter.

```python
# cenas/cena_fase.py
import random

import pygame

from cenas.cena import Cena
from dados.dados_fases import FASES, VAZIO
from hud import HUD              # HUD
from sons import Sons            # HUD
from atalhos import Atalhos      # HUD


class CenaFase(Cena):
    def __init__(self, jogo, indice_fase=0):
        super().__init__(jogo)
        self.hud = HUD()                                            # HUD
        self.sons = Sons()                                          # HUD
        self.atalhos = Atalhos(self, hud=self.hud, sons=self.sons)  # HUD
        self.imortal = False
        self.indice_fase = indice_fase
        self.carregar_fase()

    def carregar_fase(self):
        self.fase = FASES[self.indice_fase]
        self.desconfianca = 0
        # ... carregar mapa, jogadora e NPCs ...
        self.hud.iniciar_fase(self.fase)          # HUD: abertura da fase
        self.hud.mudar_andar(self.andar.titulo)   # HUD
        self.sons.iniciar_trilha()                # HUD: música

    def proxima_fase(self):                       # F2
        self.indice_fase = (self.indice_fase + 1) % len(FASES)
        self.carregar_fase()

    def reiniciar_fase(self):                     # F3
        self.carregar_fase()

    def tratar_eventos(self, eventos):
        self.atalhos.tratar(eventos)              # HUD
        for e in eventos:
            if e.type == pygame.KEYDOWN and self.hud.intro_ativa:
                self.hud.pular_intro()            # HUD: qualquer tecla fecha a abertura
            # ... resto das teclas da fase ...

    def atualizar(self, dt):
        if not self.hud.intro_ativa:              # HUD: parada durante a abertura
            pass  # ... lógica da fase ...
        self.hud.desconfianca = self.desconfianca             # HUD
        self.hud.atualizar(dt)                                # HUD
        self.sons.atualizar_trilha(dt, self.desconfianca)     # HUD

    def desenhar(self, tela):
        # ... mapa e personagens ...
        self.hud.desenhar(tela)                   # HUD: sempre por último
```

## Passo 4 · O que chamar em cada momento

| Quando acontece | Chame |
|---|---|
| Pegou um item | `self.hud.item_coletado(item, origem=(x, y))` e `self.sons.tocar("raro" if item["tipo"] == "raro" else "coletar")` |
| Gaveta vazia | `self.hud.mostrar_mensagem("Gaveta vazia", random.choice(VAZIO))` e `self.sons.tocar("vazio")` |
| Perto de um esconderijo | `self.hud.dica("ESPAÇO", "Revistar: " + nome)` em todo quadro |
| Revistando | `self.hud.busca(progresso)` (0 a 1) e, no começo, `self.sons.tocar("revistar")` |
| Dentro do elevador | `self.hud.dica("E / Q", "Subir / descer")` em todo quadro |
| Trocou de andar | `self.hud.mudar_andar(titulo)` e `self.sons.tocar("elevador")` |
| A desconfiança deu um pulo | `self.sons.tocar("flagrado")` |
| A desconfiança passou de 75 | `self.sons.tocar("alerta")`, uma vez |
| Venceu / perdeu | `self.sons.tocar("vitoria")` / `self.sons.tocar("derrota")` |

- `item` é o dicionário do item em `dados_fases.py`.
- `origem` é a posição da personagem **na tela**: `(jogadora.rect.centerx - camera_x, jogadora.rect.centery - camera_y)`. Sem ela, o ícone sai do meio da tela.
- Placar para a tela final: `self.hud.pontos`, `self.hud.total_coletado`, `self.hud.total`, `self.hud.coletados`.

## Personalizar sem mexer no código

Em cada fase do `dados_fases.py`:

| Campo | O que muda |
|---|---|
| `empresa` | etiqueta do HUD e da abertura |
| `titulo`, `subtitulo`, `objetivo` | textos da abertura e do HUD |
| `cor_hud` | cor de destaque da fase |
| `velocidade_desconfianca` | dificuldade (e as bolinhas da abertura) |
| `mensagem_final` (opcional) | texto do "TUDO COLETADO!" |

Em cada item: `icone` (PNG em `assets/imagens/itens/`), `mensagens` (piadas), `tipo` (`comum`, `exclusivo` ou `raro`), `pontos` e `quantidade`.

Para trocar um ícone ou um som, salve outro arquivo com o mesmo nome na pasta dele.

## Problemas comuns

| O que aparece | Como resolver |
|---|---|
| `No module named 'hud'` | o `hud.py` tem que estar na pasta principal e o terminal aberto nela |
| `No module named 'dados.dados_fases'` | o arquivo vai em `dados/`, junto com um `__init__.py` (pode ser vazio) |
| O HUD não aparece | `self.hud.desenhar(tela)` tem que ser a última linha do `desenhar()` |
| A barra não mexe | falta `self.hud.desconfianca = self.desconfianca` no `atualizar()` |
| Ícone virou losango ou estrela | o PNG não foi achado: confira o nome no campo `icone` |
| Sem som ou sem música | aperte M; confira `assets/sons/` e se tem `iniciar_trilha()` no `carregar_fase()` |
| F2 diz "a cena ainda não tem proxima_fase()" | crie `proxima_fase()` e `reiniciar_fase()` como no Passo 3 |
| Letras grandes ou pequenas demais | ajuste os números de `pygame.font.Font(None, ...)` no começo da classe `HUD` |

Os sons, a música, os ícones e o robô são originais, feitos para o jogo. O mapa da rua usa peças do LPC Revised (crédito obrigatório em `CREDITOS_LPC.txt`).

O `exemplos/modelo_rua_e_estrelas.py` (é o `testar_com_hud.py` do testador do grupo) mostra a rua, as estrelas e a saída funcionando, e serve de modelo para a cena do jogo.
