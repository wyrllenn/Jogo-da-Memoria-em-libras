import arcade
import random
import os
import string
import wave
import math
import struct

LARGURA = 1024
ALTURA = 768

def faz_onda(freq, tempo):
    lista = []
    amostras = int(44100 * tempo)
    for i in range(amostras):
        v = 0.5 * math.sin(2 * math.pi * freq * (i / 44100))
        pacote = struct.pack('<h', int(v * 32767.0))
        lista.append(pacote)
    return b''.join(lista)

def grava_wav(nome, notas):
    pasta = os.path.dirname(os.path.abspath(__file__))
    arquivo = os.path.join(pasta, nome)
    if os.path.exists(arquivo): return arquivo
    
    print("criando som " + nome)
    arq = wave.open(arquivo, 'w')
    arq.setnchannels(1)
    arq.setsampwidth(2)
    arq.setframerate(44100)
    dados = b''
    for f, t in notas:
        dados += faz_onda(f, t)
    arq.writeframes(dados)
    arq.close()
    return arquivo

def pegar_sons():
    s = {}
    s['virar'] = grava_wav("s1.wav", [(800, 0.05)])
    s['acerto'] = grava_wav("s2.wav", [(523, 0.1), (1046, 0.2)])
    s['erro'] = grava_wav("s3.wav", [(150, 0.3)])
    s['vitoria'] = grava_wav("s4.wav", [(523, 0.1), (659, 0.1), (783, 0.1), (1046, 0.3), (783, 0.1), (1046, 0.4)])
    return s

class Menu(arcade.View):
    def on_show_view(self):
        arcade.set_background_color(arcade.color.AMAZON)
    
    def on_draw(self):
        self.clear()
        arcade.draw_text("Jogo da Memória", LARGURA/2, ALTURA/2 + 60, arcade.color.WHITE, 70, anchor_x="center", bold=True)
        arcade.draw_text("Datilologia (LIBRAS)", LARGURA/2, ALTURA/2 - 10, arcade.color.GOLD, 40, anchor_x="center", bold=True)
        arcade.draw_text("Associe a Letra ao Sinal Manual", LARGURA/2, ALTURA/2 - 60, arcade.color.LIGHT_GRAY, 20, anchor_x="center")
        arcade.draw_text("Pressione ENTER para começar", LARGURA/2, ALTURA/2 - 120, arcade.color.WHITE, 20, anchor_x="center")
    
    def on_key_press(self, tecla, _):
        if tecla == arcade.key.ENTER:
            j = Jogo()
            j.montar()
            self.window.show_view(j)

class TelaFim(arcade.View):
    def __init__(self, som):
        super().__init__()
        self.som = som
        if self.som: arcade.play_sound(self.som)
    
    def on_show_view(self):
        arcade.set_background_color(arcade.color.GOLD)
    
    def on_draw(self):
        self.clear()
        arcade.draw_text("PARABÉNS!", LARGURA/2, ALTURA/2+40, arcade.color.BLACK, 60, anchor_x="center", bold=True)
        arcade.draw_text("Você completou o jogo!", LARGURA/2, ALTURA/2-20, arcade.color.BLACK, 30, anchor_x="center")
        arcade.draw_text("Pressione ENTER para jogar de novo", LARGURA/2, ALTURA/2-100, arcade.color.BLACK, 20, anchor_x="center")
    
    def on_key_press(self, tecla, _):
        if tecla == arcade.key.ENTER:
            novo = Jogo()
            novo.montar()
            self.window.show_view(novo)

class Carta(arcade.Sprite):
    def __init__(self, letra, eh_imagem=False):
        super().__init__(scale=1.0)
        self.letra = letra
        self.eh_imagem = eh_imagem
        self.virada = False
        
        pasta = os.path.dirname(os.path.abspath(__file__))
        self.fundo = arcade.make_soft_square_texture(100, arcade.color.DARK_SLATE_GRAY, outer_alpha=255)
        
        if self.eh_imagem:
            nome_arq = f"D{letra}.jpg"
            caminho_comp = os.path.join(pasta, nome_arq)
            if not os.path.exists(caminho_comp):
                self.frente = arcade.make_soft_square_texture(100, arcade.color.RED, outer_alpha=255)
            else:
                try: self.frente = arcade.load_texture(caminho_comp)
                except: self.frente = arcade.make_soft_square_texture(100, arcade.color.RED, outer_alpha=255)
        else:
            self.frente = arcade.make_soft_square_texture(100, arcade.color.WHITE, outer_alpha=255)
        
        self.texture = self.fundo

    def atualizar(self):
        if self.virada:
            self.texture = self.frente
            if self.eh_imagem:
                self.width = 100
                self.height = 100
        else:
            self.texture = self.fundo
            self.width = 100
            self.height = 100

class Jogo(arcade.View):
    def __init__(self):
        super().__init__()
        self.lista_cartas = None
        self.selecionadas = []
        self.pontos = 0
        self.travado = False
        self.sons = pegar_sons()
        
        try:
            self.s_virar = arcade.load_sound(self.sons['virar'])
            self.s_acerto = arcade.load_sound(self.sons['acerto'])
            self.s_erro = arcade.load_sound(self.sons['erro'])
            self.s_win = arcade.load_sound(self.sons['vitoria'])
        except:
            print("erro ao carregar som")
            self.s_virar = None
            self.s_acerto = None
            self.s_erro = None
            self.s_win = None

    def tocar(self, som):
        if som: arcade.play_sound(som)

    def on_show_view(self):
        arcade.set_background_color(arcade.color.AMAZON)

    def montar(self):
        self.lista_cartas = arcade.SpriteList()
        self.selecionadas = []
        self.pontos = 0
        
        alfabeto = list(string.ascii_uppercase)
        letras_jogo = random.sample(alfabeto, 18)
        
        baralho = []
        for l in letras_jogo:
            baralho.append(Carta(l, False))
            baralho.append(Carta(l, True))
        random.shuffle(baralho)
        
        larg_grid = 6 * 110 - 10
        alt_grid = 6 * 110 - 10
        inicio_x = (LARGURA - larg_grid) / 2 + 50
        inicio_y = (ALTURA - alt_grid) / 2 + 50
        
        indice = 0
        for i in range(6):
            for j in range(6):
                if indice < len(baralho):
                    pos_x = inicio_x + 110 * j
                    pos_y = inicio_y + 110 * i
                    
                    c = baralho[indice]
                    c.center_x = pos_x
                    c.center_y = pos_y
                    self.lista_cartas.append(c)
                    indice += 1

    def esconder_cartas(self, delta_tempo):
        c1 = self.selecionadas[0]
        c2 = self.selecionadas[1]
        
        c1.virada = False
        c1.atualizar()
        c2.virada = False
        c2.atualizar()
        
        self.selecionadas = []
        self.travado = False

    def on_draw(self):
        self.clear()
        self.lista_cartas.draw()
        
        for c in self.lista_cartas:
            if c.virada and not c.eh_imagem:
                arcade.draw_text(c.letra, c.center_x, c.center_y, arcade.color.BLACK, 50, anchor_x="center", anchor_y="center", bold=True)
            elif c.virada and c.eh_imagem:
                pasta = os.path.dirname(os.path.abspath(__file__))
                if not os.path.exists(os.path.join(pasta, f"D{c.letra}.jpg")):
                    arcade.draw_text(f"({c.letra})", c.center_x, c.center_y, arcade.color.WHITE, 30, anchor_x="center", anchor_y="center")

    def on_mouse_press(self, x, y, botao, teclas):
        if self.travado: return
        
        cliques = arcade.get_sprites_at_point((x, y), self.lista_cartas)
        if len(cliques) == 0: return
        
        carta = cliques[0]
        if carta.virada: return
        
        carta.virada = True
        carta.atualizar()
        self.selecionadas.append(carta)

        if len(self.selecionadas) == 2:
            a = self.selecionadas[0]
            b = self.selecionadas[1]
            
            if a.letra == b.letra:
                self.tocar(self.s_acerto)
                self.selecionadas = []
                self.pontos += 1
                
                if self.pontos == 18:
                    tela = TelaFim(self.s_win)
                    self.window.show_view(tela)
            else:
                self.tocar(self.s_erro)
                self.travado = True
                arcade.schedule_once(self.esconder_cartas, 1.0)

janela = arcade.Window(LARGURA, ALTURA, "Jogo da Memória: Datilologia (Libras)")
menu = Menu()
janela.show_view(menu)
arcade.run()