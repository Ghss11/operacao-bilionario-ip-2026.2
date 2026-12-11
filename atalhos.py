# atalhos.py
# Teclas de atalho para a APRESENTAÇÃO (para não precisar jogar tudo ao vivo):
#   F2  pula para a próxima fase        F3  reinicia a fase atual
#   F4  modo imortal (a desconfiança não sobe)
#   M   liga/desliga o som              F11 tela cheia
#   I   esconde / mostra a lista de tarefas
#
# Uso na cena da fase:
#   self.atalhos = Atalhos(self, hud=self.hud, sons=self.sons)
#   ...
#   def tratar_eventos(self, eventos):
#       self.atalhos.tratar(eventos)
#
# A cena só precisa ter os métodos  proxima_fase()  e  reiniciar_fase()
# e o atributo  imortal  (True/False). Se algum não existir ainda, o atalho
# só mostra um aviso e o jogo continua.

import pygame


class Atalhos:
    def __init__(self, cena, hud=None, sons=None):
        self.cena = cena
        self.hud = hud
        self.sons = sons
        self.teclas = {
            pygame.K_F2: self.proxima_fase,
            pygame.K_F3: self.reiniciar,
            pygame.K_F4: self.imortal,
            pygame.K_m: self.mudo,
            pygame.K_F11: self.tela_cheia,
            pygame.K_i: self.lista,
        }

    def tratar(self, eventos):
        """Confere os eventos do quadro. Devolve True se algum atalho foi usado."""
        usado = False
        for evento in eventos:
            if evento.type == pygame.KEYDOWN and evento.key in self.teclas:
                self.teclas[evento.key]()
                usado = True
        return usado

    # ------------------------------------------------------------------ ações
    def _avisar(self, texto):
        if self.hud:
            self.hud.avisar(texto)
        if self.sons:
            self.sons.tocar("atalho")

    def _chamar(self, metodo, aviso):
        acao = getattr(self.cena, metodo, None)
        if acao is None:
            self._avisar(f"(a cena ainda não tem {metodo}())")
            return
        acao()
        self._avisar(aviso)

    def proxima_fase(self):
        self._chamar("proxima_fase", "F2 · Próxima fase")

    def reiniciar(self):
        self._chamar("reiniciar_fase", "F3 · Fase reiniciada")

    def imortal(self):
        self.cena.imortal = not getattr(self.cena, "imortal", False)
        self._avisar("F4 · Modo imortal " + ("LIGADO" if self.cena.imortal else "desligado"))

    def mudo(self):
        if self.sons:
            mudo = self.sons.alternar_mudo()
            if self.hud:
                self.hud.avisar("Som desligado" if mudo else "Som ligado")

    def lista(self):
        if self.hud:
            self.hud.alternar_lista()

    def tela_cheia(self):
        try:
            pygame.display.toggle_fullscreen()
        except pygame.error:
            self._avisar("Tela cheia não disponível")
