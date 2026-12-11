# ferramentas/gerar_sons.py
# Gera os efeitos sonoros do jogo (arquivos .wav) só com matemática, sem baixar nada.
# Rodar uma vez:  python ferramentas/gerar_sons.py
# Os arquivos vão para assets/sons/.
import math
import os
import random
import struct
import wave

TAXA = 22050                      # amostras por segundo
PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "sons")


def nota(freq, dur, vol=0.5, forma="seno", ataque=0.01, queda=None):
    """Uma nota: lista de amostras entre -1 e 1, com volume que cai no fim."""
    n = int(TAXA * dur)
    queda = dur if queda is None else queda
    amostras = []
    for i in range(n):
        t = i / TAXA
        fase = (freq * t) % 1.0
        if forma == "seno":
            v = math.sin(2 * math.pi * fase)
        elif forma == "quadrada":
            v = 0.6 if fase < 0.5 else -0.6
        elif forma == "triangulo":
            v = 4 * abs(fase - 0.5) - 1
        elif forma == "serra":
            v = 2 * fase - 1
        else:                                         # ruído
            v = random.uniform(-1, 1)
        env = min(1.0, t / ataque) * max(0.0, 1 - t / queda) ** 1.5
        amostras.append(v * vol * env)
    return amostras


def silencio(dur):
    return [0.0] * int(TAXA * dur)


def mistura(*faixas):
    n = max(len(f) for f in faixas)
    return [sum(f[i] for f in faixas if i < len(f)) for i in range(n)]


def deslize(f0, f1, dur, vol=0.5, forma="triangulo"):
    """Nota que escorrega de f0 até f1 (efeito 'trombone')."""
    n, fase, saida = int(TAXA * dur), 0.0, []
    for i in range(n):
        t = i / n
        f = f0 + (f1 - f0) * t
        fase = (fase + f / TAXA) % 1.0
        v = 4 * abs(fase - 0.5) - 1 if forma == "triangulo" else math.sin(2 * math.pi * fase)
        saida.append(v * vol * min(1.0, i / 200) * (1 - t) ** 0.6)
    return saida


def salvar(nome, amostras):
    os.makedirs(PASTA, exist_ok=True)
    pico = max(1e-6, max(abs(a) for a in amostras))
    escala = 0.9 / pico if pico > 0.9 else 1.0
    with wave.open(os.path.join(PASTA, nome + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, a * escala)) * 32767)) for a in amostras))
    print("criado", nome + ".wav")


random.seed(7)
DO, MI, SOL, LA, DO2, MI2, SOL2 = 523, 659, 784, 880, 1047, 1319, 1568

# pegar um item comum: plim-plim subindo
salvar("coletar", nota(MI2, 0.07, forma="quadrada", vol=0.3) + nota(LA * 2, 0.16, forma="quadrada", vol=0.3))
# item raro: arpejo brilhante
salvar("raro", mistura(sum([nota(f, 0.09, forma="quadrada", vol=0.28) for f in (DO2, MI2, SOL2, DO2 * 2)], []),
                       silencio(0.3) + nota(DO2 * 2, 0.5, vol=0.25)))
# revistando: ruído de papel/gaveta
salvar("revistar", mistura(nota(0, 0.22, forma="ruido", vol=0.25, ataque=0.03), nota(180, 0.22, vol=0.15)))
# gaveta vazia: "bonk" descendo
salvar("vazio", nota(330, 0.1, forma="triangulo", vol=0.5) + nota(220, 0.22, forma="triangulo", vol=0.5))
# desconfiança alta: bip-bip de alarme
salvar("alerta", nota(980, 0.11, forma="quadrada", vol=0.3) + silencio(0.06) + nota(980, 0.11, forma="quadrada", vol=0.3))
# flagrou! (desconfiança subiu de repente)
salvar("flagrado", deslize(900, 500, 0.25, vol=0.45, forma="seno"))
# elevador / escada: plim de duas notas
salvar("elevador", mistura(nota(SOL2 / 2, 0.9, vol=0.4), silencio(0.25) + nota(MI2 / 2, 1.0, vol=0.4)))
# entregou os itens / venceu a fase
salvar("vitoria", sum([nota(f, d, forma="quadrada", vol=0.28) for f, d in
                       ((DO, 0.12), (MI, 0.12), (SOL, 0.12), (DO2, 0.24), (SOL, 0.12), (DO2, 0.5))], []))
# perdeu (desconfiança cheia): trombone triste
salvar("derrota", deslize(392, 370, 0.3) + deslize(370, 349, 0.3) + deslize(349, 330, 0.3) + deslize(330, 260, 0.9))
# clique de menu
salvar("clique", nota(1200, 0.04, forma="quadrada", vol=0.25))
# atalho da apresentação (F2/F3)
salvar("atalho", nota(660, 0.06, vol=0.35) + nota(990, 0.1, vol=0.35))


# ------------------------------------------------------------------ tema da Operação Bilionário (2 versões)
# As duas versões têm o MESMO andamento e a MESMA duração, para o jogo poder trocar
# de uma para a outra no meio da música sem perder o compasso.
BPM_TEMA = 150
TEMPO = 60 / BPM_TEMA                      # duração de uma semínima
COMPASSOS = 8
hz = lambda n: 440 * 2 ** ((n - 69) / 12)  # número MIDI -> frequência

# Ré menor: Dm | Bb | Gm | A  (duas voltas)
ACORDES = [(50, [62, 65, 69]), (46, [58, 62, 65]), (43, [55, 58, 62]), (45, [57, 61, 64])]
# melodia original do tema: (nota MIDI ou None para pausa, duração em semínimas)
MELODIA = [
    (74, 1), (None, .5), (77, .5), (76, .5), (74, .5), (69, 1),
    (70, 1), (69, .5), (67, .5), (69, 2),
    (74, 1), (None, .5), (77, .5), (79, .5), (81, .5), (79, .5), (77, .5),
    (76, 1), (73, 1), (74, 2),
]


def compor_tema(intensa):
    total = int(TAXA * TEMPO * 4 * COMPASSOS)
    faixa = [0.0] * total

    def poe(amostras, inicio_s, ganho=1.0):
        i0 = int(inicio_s * TAXA)
        for k, a in enumerate(amostras):
            if 0 <= i0 + k < total:
                faixa[i0 + k] += a * ganho

    for c in range(COMPASSOS):
        raiz, acorde = ACORDES[c % 4]
        base = c * 4 * TEMPO
        if intensa:
            volta_final = c % 4 == 3
            # baixo em semicolcheias pulando de oitava (motor da perseguição)
            for k in range(16):
                n = raiz + (12 if k % 2 else 0) + (7 if k in (6, 14) else 0)
                poe(nota(hz(n), TEMPO / 4 * 0.8, vol=0.30 if k % 4 == 0 else 0.22, forma="serra", queda=TEMPO / 4), base + k * TEMPO / 4)
            # bumbo em todo tempo + um extra antes do 3 (batida de corrida)
            for k in (0, 1, 2, 2.75, 3):
                poe(deslize(150, 42, 0.15, vol=0.6, forma="seno"), base + k * TEMPO)
            # caixa forte no 2 e no 4; no fim da volta, rufada acelerando
            for k in (1, 3):
                poe(nota(0, 0.14, vol=0.32, forma="ruido", ataque=0.002), base + k * TEMPO)
                poe(nota(200, 0.08, vol=0.16, forma="triangulo"), base + k * TEMPO)
            if volta_final:
                for k in range(12):
                    poe(nota(0, 0.06, vol=0.10 + k * 0.02, forma="ruido", ataque=0.001), base + 2 * TEMPO + k * TEMPO / 6)
            # chimbal em semicolcheias, acentuado no contratempo
            for k in range(16):
                poe(nota(0, 0.03, vol=0.10 if k % 4 == 2 else 0.05, forma="ruido", ataque=0.001), base + k * TEMPO / 4)
            # prato no começo de cada volta
            if c % 4 == 0:
                poe(nota(0, 1.4, vol=0.16, forma="ruido", ataque=0.002, queda=1.4), base)
            # "metais" curtos no contratempo, empurrando para frente
            for k in (0.5, 1.5, 2.5, 3.5):
                for n in acorde:
                    poe(nota(hz(n), TEMPO * 0.22, vol=0.055, forma="serra", queda=TEMPO * 0.25), base + k * TEMPO)
            # sirene subindo por baixo e ruído crescendo antes de recomeçar (sobe a tensão)
            if volta_final:
                poe(deslize(hz(raiz + 12), hz(raiz + 24), TEMPO * 4, vol=0.08, forma="seno"), base)
                ruido = nota(0, TEMPO * 4, vol=0.12, forma="ruido", ataque=TEMPO * 3.8, queda=TEMPO * 6)
                poe(ruido, base)
        else:
            # versão furtiva: baixo em semínimas, bem baixinho, e um tique-taque
            for k in range(4):
                poe(nota(hz(raiz), TEMPO * 0.6, vol=0.26, forma="triangulo", queda=TEMPO * 0.7), base + k * TEMPO)
            for k in range(8):
                poe(nota(0, 0.025, vol=0.05 if k % 2 else 0.035, forma="ruido", ataque=0.001), base + k * TEMPO / 2)
            for k in (0, 0.4):                                                # bumbo de coração: tum-tum
                poe(deslize(110, 45, 0.18, vol=0.38 if k == 0 else 0.28, forma="seno"), base + k * TEMPO)
            poe(deslize(110, 45, 0.18, vol=0.3, forma="seno"), base + 2 * TEMPO)
            for n in acorde:                                                  # fundo longo e suave
                poe(nota(hz(n - 12), TEMPO * 4, vol=0.035, forma="seno", ataque=0.6, queda=TEMPO * 4.2), base)
            for k in (1.5, 3.5):                                              # pizzicatos de suspense
                poe(nota(hz(acorde[c % 3]), 0.09, vol=0.08, forma="triangulo"), base + k * TEMPO)

    # melodia: na intensa, toca nas duas voltas, em oitava dupla; na furtiva, só na 2ª volta, suave
    voltas = (0, 1) if intensa else (1,)
    for v in voltas:
        t = v * 16 * TEMPO
        for n, dur in MELODIA:
            if n is not None:
                d = dur * TEMPO
                if intensa:
                    poe(nota(hz(n), d * 0.9, vol=0.13, forma="serra", queda=d * 1.1), t)
                    poe(nota(hz(n + 12), d * 0.9, vol=0.06, forma="quadrada", queda=d * 1.1), t)
                    poe(nota(hz(n - 12), d * 0.9, vol=0.09, forma="triangulo", queda=d * 1.1), t)
                else:
                    poe(nota(hz(n - 12), d * 0.9, vol=0.10, forma="triangulo", ataque=0.03, queda=d * 1.2), t)
            t += dur * TEMPO
    return faixa


salvar("musica_furtiva", compor_tema(False))
salvar("musica_perseguicao", compor_tema(True))
