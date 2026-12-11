# main.py
# Ponto de entrada do jogo: abre a Operação Bilionário completa
# (tela inicial, Rua dos Bilionários, as mansões, estrelas, senhas e tudo mais).
# Para executar:  python main.py
#
# O jogo inteiro está em teste.py (classe Jogo). O jogo.py e a pasta cenas/ são a
# estrutura da Etapa 1 e ficaram no projeto só como histórico.


def main():
    from teste import Jogo      # importar aqui já abre a janela do pygame
    Jogo().rodar()


# Este "if" garante que main() só roda quando executamos
# este arquivo diretamente (e não quando ele é importado).
if __name__ == "__main__":
    main()
