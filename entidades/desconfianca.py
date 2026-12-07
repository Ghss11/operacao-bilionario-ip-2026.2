from dados.dados_fases import TAXA_DESCIDA_DESCONFIANCA


class GerenciadorDesconfianca:
    """Controla a barra de desconfiança (sobe apenas ao ser flagrada vasculhando e desce devagar)."""

    def __init__(self, taxa_descida=TAXA_DESCIDA_DESCONFIANCA):
        self.nivel = 0.0
        self.taxa_descida = taxa_descida

    @property
    def estourada(self):
        return self.nivel >= 100.0

    def resetar(self):
        self.nivel = 0.0

    def atualizar(self, dt, taxa_aumento_total, multiplicador_fase=1.0, imortal=False):
        if taxa_aumento_total > 0 and not imortal:
            self.nivel = min(100.0, self.nivel + taxa_aumento_total * multiplicador_fase * dt)
        elif taxa_aumento_total <= 0:
            self.nivel = max(0.0, self.nivel - self.taxa_descida * dt)