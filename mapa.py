
import json
import os
import pygame

def ler_propriedades(obj):
    return {p["name"]: p["value"] for p in obj.get("properties", [])}

SEM_ACENTO = str.maketrans("áàâãéêíóôõúç", "aaaaeeiooouc")

def caminho_da_imagem(caminho, mapa):
    """A imagem do andar: a da camada de imagem do Tiled (se o mapa tiver uma) ou <nome>.png."""
    for camada in mapa.get("layers", []):
        if camada.get("type") == "imagelayer" and camada.get("image"):
            return os.path.join(os.path.dirname(caminho), camada["image"])
    return caminho + ".png"

class Andar:
    def __init__(self, caminho):
        self.caminho = caminho
        with open(caminho + ".tmj", encoding="utf-8") as arquivo:
            mapa = json.load(arquivo)
        self.imagem = pygame.image.load(caminho_da_imagem(caminho, mapa)).convert()
        
        self.paredes = []
        self.salas = []
        self.itens_livres = []
        self.esconderijos = []
        self.passagens = []
        self.pontos = {}
        self.cameras = []
        self.patrulhas = []
        self.portas = {}
        self.entregas = {}
        self.inicios = {}
        self.saida = None
        self.visual_saida = None
        self.elevador = None
        self.visual_elevador = "porta"
        self.entrega = None
        props_mapa = ler_propriedades(mapa)
        self.titulo = props_mapa.get("andar", "")
        self.mansao = props_mapa.get("mansao", "")
        self.inicio = None
        for camada in mapa['layers']:
            if camada['type'] != 'objectgroup':
                continue
            for obj in camada['objects']:
                classe = obj.get('type') or obj.get('class', "")
                rect = pygame.Rect(obj["x"], obj["y"], obj["width"], obj["height"])
                props = ler_propriedades(obj)
                if classe == "parede":
                    self.paredes.append(rect)
                elif classe == "sala":
                    self.salas.append((obj["name"], rect))
                elif classe == "item_livre":
                    self.itens_livres.append(rect)
                elif classe == "inicio":
                    if "mansao" in props:
                        self.inicios[props["mansao"]] = (obj["x"], obj["y"])
                    else:
                        self.inicio = (obj["x"], obj["y"])
                elif classe == "entrega":
                    self.entrega = rect   
                    self.entregas[props.get("mansao", "")] = rect 
                elif classe == "porta":
                    self.portas[props.get("mansao", "")] = rect
                elif classe == "saida":
                    self.saida = rect
                    self.visual_saida = props.get("visual")   # "porta_lateral": o jogo desenha a porta
                elif classe == "esconderijo":
                    tipo = str(props.get("tipo", "gaveta")).lower().translate(SEM_ACENTO)   # "armário" = "armario"
                    self.esconderijos.append({"nome": obj["name"], "rect": rect, "tipo": tipo,
                                              "tempo_busca": float(props.get("tempo_busca", 1.0))})
                elif classe == "camera":
                    self.cameras.append({"rect": rect,"posicao": (props["cam_x"], props["cam_y"]),"intervalo": props.get("intervalo", 3.0)})
                elif classe == "patrulha":
                    pontos =[(obj["x"] + p["x"], obj["y"] + p["y"]) for p in obj["polyline"]]
                    self.patrulhas.append({"quem": props.get("quem", "seguranca"), "pontos": pontos})
                elif classe == "passagem":
                    self.passagens.append({
                        "nome": obj["name"],
                        "rect": rect,
                        "destino": props.get("destino", ""),
                        "senha": props.get("senha", False),
                    })
                elif classe == "ponto":
                    self.pontos[obj["name"]] = (
                        int(obj["x"] + obj.get("width", 0) / 2),
                        int(obj["y"] + obj.get("height", 0) / 2),
                    )
                elif classe == "elevador":
                    self.elevador = rect
                    self.visual_elevador = props.get("visual", "porta")



    def patrulhas_da_fase(self, fase):
        quem_nao = {"3a": "jesen", "3b": "esposa"}.get(fase)
        resultado = []
        for p in self.patrulhas:
            if p["quem"] != quem_nao:
                resultado.append(p)
        return resultado        