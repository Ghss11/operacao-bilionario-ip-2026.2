# sons.py
# Efeitos sonoros do jogo. Os arquivos ficam em assets/sons/ (gerados por ferramentas/gerar_sons.py).
#
# Uso na cena da fase:
#   sons = Sons()
#   sons.tocar("coletar")      # pegou item comum
#   sons.tocar("raro")         # pegou item raro
#   sons.tocar("revistar")     # começou a revistar
#   sons.tocar("vazio")        # gaveta vazia
#   sons.tocar("alerta")       # desconfiança passou de 75%
#   sons.tocar("flagrado")     # desconfiança subiu de repente
#   sons.tocar("elevador")     # trocou de andar
#   sons.tocar("vitoria") / sons.tocar("derrota")
#   sons.alternar_mudo()       # tecla M
#   sons.iniciar_trilha()      # tema da Operação Bilionário (no começo da fase)
#   sons.atualizar_trilha(dt, desconfianca)   # a cada quadro: com a desconfiança alta,
#                                             # a música passa sozinha para a versão acelerada
#
# Se o computador não tiver placa de som ou faltar um arquivo, o jogo NÃO trava:
# o som simplesmente não toca.

import os

import pygame

PASTA_SONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "sons")
VOLUMES = {"revistar": 0.5, "alerta": 0.6, "clique": 0.5}     # alguns sons mais baixos


class Sons:
    def __init__(self, volume=0.7):
        self.volume = volume
        self.mudo = False
        self.sons = {}
        self.ligado = True
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
        except pygame.error:                    # sem placa de som: segue sem áudio
            self.ligado = False
            return
        if os.path.isdir(PASTA_SONS):
            for arquivo in os.listdir(PASTA_SONS):
                nome, ext = os.path.splitext(arquivo)
                if ext.lower() in (".wav", ".ogg") and not nome.startswith("musica"):   # música não é efeito
                    try:
                        self.sons[nome] = pygame.mixer.Sound(os.path.join(PASTA_SONS, arquivo))
                    except (pygame.error, FileNotFoundError):
                        pass
        self._aplicar_volume()

    def _aplicar_volume(self):
        for nome, som in self.sons.items():
            som.set_volume(0 if self.mudo else self.volume * VOLUMES.get(nome, 1.0))

    def tocar(self, nome):
        """Toca um efeito pelo nome do arquivo (sem a extensão)."""
        if self.ligado and not self.mudo and nome in self.sons:
            self.sons[nome].play()

    # ------------------------------------------------------------------ trilha dinâmica
    # Duas versões do mesmo tema tocam JUNTAS, no mesmo compasso: a furtiva (calma) e a
    # de perseguição (acelerada). O jogo só muda o volume de cada uma, então a troca é
    # suave e a música nunca perde o ritmo.
    LIGA_TENSA, DESLIGA_TENSA = 75, 60      # desconfiança que liga / desliga a versão acelerada

    def iniciar_trilha(self, calma="musica_furtiva.wav", tensa="musica_perseguicao.wav", volume=0.45):
        self.parar_trilha()
        self.volume_trilha = volume
        self._mistura, self._alvo = 0.0, 0.0
        if not self.ligado:
            return
        try:
            pygame.mixer.set_reserved(2)                      # 2 canais só para a música
            self._faixas = [pygame.mixer.Sound(os.path.join(PASTA_SONS, a)) for a in (calma, tensa)]
        except (pygame.error, FileNotFoundError):
            self._faixas = []
            return
        self._canais = [pygame.mixer.Channel(0), pygame.mixer.Channel(1)]
        for canal, faixa in zip(self._canais, self._faixas):
            canal.play(faixa, loops=-1)
        self._aplicar_trilha()

    def atualizar_trilha(self, dt, desconfianca):
        """Chame a cada quadro. Acima de 75% entra a versão acelerada; abaixo de 60%, volta a calma."""
        if desconfianca >= self.LIGA_TENSA:
            self._alvo = 1.0
        elif desconfianca <= self.DESLIGA_TENSA:
            self._alvo = 0.0
        passo = dt / 0.8                                      # a troca leva 0,8 segundo
        self._mistura += max(-passo, min(passo, self._alvo - self._mistura))
        self._aplicar_trilha()

    def _aplicar_trilha(self):
        if not getattr(self, "_faixas", None):
            return
        v = 0 if self.mudo else self.volume_trilha
        self._canais[0].set_volume(v * (1 - self._mistura))
        self._canais[1].set_volume(v * self._mistura)

    def parar_trilha(self):
        for canal in getattr(self, "_canais", []):
            canal.stop()
        self._canais, self._faixas = [], []

    # ------------------------------------------------------------------ música simples
    def musica(self, arquivo, volume=0.35):
        """Música de fundo em loop, de assets/sons/ (ex.: "minha_musica.ogg"). Para o tema com troca automática, use iniciar_trilha()."""
        caminho = os.path.join(PASTA_SONS, arquivo)
        if not self.ligado or not os.path.exists(caminho):
            return
        pygame.mixer.music.load(caminho)
        pygame.mixer.music.set_volume(0 if self.mudo else volume)
        pygame.mixer.music.play(-1)

    def parar_musica(self):
        if self.ligado:
            pygame.mixer.music.stop()

    def alternar_mudo(self):
        self.mudo = not self.mudo
        self._aplicar_volume()
        self._aplicar_trilha()
        if self.ligado:
            pygame.mixer.music.set_volume(0 if self.mudo else 0.35)
        return self.mudo
