##############################################################################
###                       P Y T H O N   C R A S H                          ###
##############################################################################
#### versão 0.1 Alpha (em desenvolvimento)                                 ###
##############################################################################
### By Professor Filipo (github.com/ProfessorFilipo)                       ###
##############################################################################
import pygame
import sys
import random
import os

# =============================================================================
# BLOCO 1: INICIALIZAÇÃO E CONFIGURAÇÕES GERAIS
# Responsável por iniciar a engine, definir cores, tela e variáveis de estado.
# =============================================================================
pygame.init()
pygame.mixer.init()
pygame.font.init()

LARGURA_TELA = 800
ALTURA_TELA = 650
ALTURA_PLACAR = 50
TITULO = "Python Crash - Aula 04: Configuração Dinâmica de Áudio e Efeitos Visuais"

COR_FUNDO_PADRAO = (30, 41, 59)
COR_CABECA = (34, 197, 94)
COR_CORPO = (22, 163, 74)
COR_MACA = (239, 68, 68)
COR_BOMBA = (244, 63, 94)
COR_TEXTO = (248, 250, 252)

VELOCIDADE_STROBO = 150
CORES_STROBO = [
    (239, 68, 68),  # Vermelho
    (34, 197, 94),  # Verde
    (59, 130, 246),  # Azul
    (234, 179, 8)  # Amarelo
]

tela = pygame.display.set_mode((LARGURA_TELA, ALTURA_TELA))
pygame.display.set_caption(TITULO)
relogio = pygame.time.Clock()
fonte_game = pygame.font.SysFont("Arial", 24, bold=True)

score = 0
vidas = 3
fase_atual = 1
vidas_ganhas_consecutivas = 0
pontos_acumulados_proxima_vida = 0

tam_personagem = 50
velocidade_base = tam_personagem

pos_x = 0
pos_y = 0
dir_x = 0
dir_y = 0
corpo_cobra = []
cobra_viva = True

# =============================================================================
# BLOCO 2: CONFIGURAÇÃO DINÂMICA DE FASES E DIFICULDADE
# Dicionário central que dita as regras, áudios e metas de cada nível.
# =============================================================================
CONFIG_FASES = {
    1: {"fps": 7, "chance_bomba": 0.15, "tempo_item": 6000, "musica": "Pixel adventures.mp3", "meta_vidas": 1, "meta_score": 50},
    2: {"fps": 8, "chance_bomba": 0.25, "tempo_item": 5000, "musica": "8bit Bossa.mp3", "meta_vidas": 2, "meta_score": 70},
    3: {"fps": 9, "chance_bomba": 0.35, "tempo_item": 4500, "musica": "2012_november_fakeAwake04 back to A minor.wav", "meta_vidas": 3, "meta_score": 90},
    4: {"fps": 10, "chance_bomba": 0.45, "tempo_item": 4000, "musica": "fight_looped.wav", "meta_vidas": 4, "meta_score": 110},
    5: {"fps": 12, "chance_bomba": 0.60, "tempo_item": 5000, "musica": "Orbital Colossus.mp3", "meta_vidas": None, "meta_score": None}
}

FASE_MAXIMA = max(CONFIG_FASES.keys()) # identifica qual é a "última" fase.

# =============================================================================
# BLOCO 3: CARREGAMENTO DE ASSETS (IMAGENS E SONS)
# Carrega arquivos de mídia com tratamento de erro (Fallback).
# =============================================================================
sprites = {}
usa_sprites = True
pasta_imagens = "Imagens"

arquivos_sprites = {
    "cabeca": "matue.png",
    "morta": "snake_green_xx.png",
    "corpo": "corpox.png",
    "maca_vermelha": "apple_alt.png",
    "maca_verde": "apple_green.png",
    "bomba": "bomb.png"
}

print("[INFO] Carregando recursos visuais...")
for chave, arquivo in arquivos_sprites.items():
    caminho = os.path.join(pasta_imagens, arquivo)
    img = pygame.image.load(caminho).convert_alpha()

    if chave == "cabeca":
        sprites[chave] = pygame.transform.scale(img, (80, 80))

    else:
        sprites[chave] = pygame.transform.scale(img, (tam_personagem, tam_personagem))

pasta_sons = "Sons"

som_morte = None
try:
    caminho_som = os.path.join(pasta_sons, "morreu.mp3")
    som_morte = pygame.mixer.Sound(caminho_som)
    print("[INFO] Efeito sonoro 'morreu.mp3' carregado com sucesso!")
except (FileNotFoundError, pygame.error):
    print("[Aviso] Arquivo de som 'Sons/morreu.mp3' não encontrado. O jogo rodará em modo silencioso para mortes.")

som_mordida = None
try:
    caminho_mordida = os.path.join(pasta_sons, "crunchybite.ogg")
    som_mordida = pygame.mixer.Sound(caminho_mordida)
    print("[INFO] Efeito sonoro 'crunchybite.ogg' carregado com sucesso!")
except (FileNotFoundError, pygame.error):
    print("[Aviso] Arquivo de som 'Sons/crunchybite.ogg' não encontrado. Som de nutrição desativado.")


# Carregar imagem de fundo
try:
    fundo = pygame.image.load(os.path.join("Imagens", "xtranho.webp")).convert()
    fundo = pygame.transform.scale(fundo, (LARGURA_TELA, ALTURA_TELA))
except (FileNotFoundError, pygame.error):
    fundo = None
    print("[Aviso] Não foi possível carregar a imagem de fundo.")



# =============================================================================
# BLOCO 4: MECÂNICAS DE JOGO (GERENCIAMENTO DE ITENS, ÁUDIO E COLISÕES)
# Funções que controlam as regras de negócio antes e durante a partida.
# =============================================================================
musica_atual_tocando = None

def gerenciar_musica_fase(fase):
    """Carrega e reproduz a música correspondente à fase de forma resiliente."""
    global musica_atual_tocando
    arquivo_fase = CONFIG_FASES[fase].get("musica")

    if arquivo_fase != musica_atual_tocando:
        musica_atual_tocando = arquivo_fase
        if arquivo_fase:
            caminho_musica = os.path.join(pasta_sons, arquivo_fase)
            try:
                pygame.mixer.music.load(caminho_musica)
                pygame.mixer.music.play(-1)
                print(f"[INFO] Música alterada para Fase {fase}: '{arquivo_fase}'")
            except (FileNotFoundError, pygame.error) as e:
                print(
                    f"[Aviso] Falha ao carregar música '{caminho_musica}'. O jogo continuará sem áudio de fundo para esta fase. ({e})")
        else:
            pygame.mixer.music.stop()


momento_geracao = 0
pos_fruta = None
tipo_fruta = None
pos_bomba = None
bomba_ativa = False


def gerar_posicao_aleatoria():
    colunas = LARGURA_TELA // tam_personagem
    linhas = ALTURA_TELA // tam_personagem
    while True:
        x = random.randint(0, colunas - 1) * tam_personagem
        y = random.randint(0, linhas - 1) * tam_personagem
        if [x, y] not in corpo_cobra:
            return x, y


def spawnar_itens():
    global pos_fruta, tipo_fruta, pos_bomba, bomba_ativa, momento_geracao
    momento_geracao = pygame.time.get_ticks()
    chance_bomba = CONFIG_FASES[fase_atual]["chance_bomba"]

    if random.random() < chance_bomba:
        pos_bomba = gerar_posicao_aleatoria()
        bomba_ativa = True
        if random.random() < 0.50:
            pos_fruta = gerar_posicao_aleatoria()
            tipo_fruta = random.choice(["vermelha", "verde"])
        else:
            pos_fruta = None
            tipo_fruta = None
    else:
        pos_fruta = gerar_posicao_aleatoria()
        tipo_fruta = random.choice(["vermelha", "verde"])
        pos_bomba = None
        bomba_ativa = False


def reiniciar_posicao_cobra():
    global pos_x, pos_y, dir_x, dir_y, corpo_cobra, cobra_viva
    pos_x = (LARGURA_TELA // 2) // tam_personagem * tam_personagem
    pos_y = ((ALTURA_TELA + ALTURA_PLACAR) // 2) // tam_personagem * tam_personagem
    dir_x = velocidade_base
    dir_y = 0
    corpo_cobra = [
        [pos_x, pos_y],
        [pos_x - tam_personagem, pos_y],
        [pos_x - (2 * tam_personagem), pos_y]
    ]
    cobra_viva = True


def aplicar_morte_por_colisao(motivo):
    global vidas, vidas_ganhas_consecutivas, pontos_acumulados_proxima_vida
    vidas -= 1
    vidas_ganhas_consecutivas = 0
    pontos_acumulados_proxima_vida = 0
    print(f"[MORTE] Motivo: {motivo} | Vidas restantes: {vidas}")
    if som_morte:
        som_morte.play()
    if vidas > 0:
        reiniciar_posicao_cobra()
        spawnar_itens()


def aplicar_morte_por_bomba():
    global score, vidas, vidas_ganhas_consecutivas, pontos_acumulados_proxima_vida
    vidas -= 1
    vidas_ganhas_consecutivas = 0
    score = max(0, score - 100)
    pontos_acumulados_proxima_vida = 0
    print(f"[EXPLOSÃO] Atingiu uma bomba! Vidas restantes: {vidas} | Score atual: {score}")
    if som_morte:
        som_morte.play()
    if vidas > 0:
        reiniciar_posicao_cobra()
        spawnar_itens()


# Setup Inicial antes do loop
reiniciar_posicao_cobra()
spawnar_itens()
gerenciar_musica_fase(fase_atual)

# =============================================================================
# BLOCO 5: O GAME LOOP (EVENTOS, ATUALIZAÇÃO E RENDERIZAÇÃO)
# O coração do jogo. Roda continuamente a cada frame atualizando a tela.
# =============================================================================
rodando = True
while rodando:
    tempo_atual = pygame.time.get_ticks()
    config_fase_atual = CONFIG_FASES[fase_atual]
    tempo_limite_item = config_fase_atual["tempo_item"]

    # --- 5.1: PROCESSAMENTO DE EVENTOS (Inputs do Usuário) ---
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            rodando = False

        elif evento.type == pygame.KEYDOWN:
            if vidas <= 0:
                score = 0
                vidas = 3
                fase_atual = 1
                vidas_ganhas_consecutivas = 0
                pontos_acumulados_proxima_vida = 0
                reiniciar_posicao_cobra()
                spawnar_itens()
                gerenciar_musica_fase(fase_atual)
                continue

            if evento.key in [pygame.K_LEFT, pygame.K_a] and dir_x == 0:
                dir_x = -velocidade_base;
                dir_y = 0
            elif evento.key in [pygame.K_RIGHT, pygame.K_d] and dir_x == 0:
                dir_x = velocidade_base;
                dir_y = 0
            elif evento.key in [pygame.K_UP, pygame.K_w] and dir_y == 0:
                dir_x = 0;
                dir_y = -velocidade_base
            elif evento.key in [pygame.K_DOWN, pygame.K_s] and dir_y == 0:
                dir_x = 0;
                dir_y = velocidade_base

    # --- 5.2: LÓGICA DE ATUALIZAÇÃO DO JOGO (Física e Regras) ---
    if vidas > 0:
        if tempo_atual - momento_geracao > tempo_limite_item:
            spawnar_itens()

        proximo_x = pos_x + dir_x
        proximo_y = pos_y + dir_y

        # Validação de Colisões
        if proximo_x < 0 or proximo_x > LARGURA_TELA - tam_personagem or proximo_y < 0 or proximo_y > ALTURA_TELA - tam_personagem:
            aplicar_morte_por_colisao("Colisão com a Parede")
            continue

        nova_cabeca = [proximo_x, proximo_y]

        if nova_cabeca in corpo_cobra:
            aplicar_morte_por_colisao("Auto-colisão com o Corpo")
            continue

        colidiu_com_bomba = False
        if bomba_ativa:
            if nova_cabeca == list(pos_bomba):
                colidiu_com_bomba = True
            else:
                for parte in corpo_cobra:
                    if parte == list(pos_bomba):
                        colidiu_com_bomba = True
                        break

        if colidiu_com_bomba:
            aplicar_morte_por_bomba()
            continue

        pos_x = proximo_x
        pos_y = proximo_y
        corpo_cobra.insert(0, nova_cabeca)

        # Lógica de Nutrição e Dificuldade Dinâmica [MELHORIA APLICADA]
        comeu_fruta = False
        if pos_fruta and nova_cabeca == list(pos_fruta):
            comeu_fruta = True

            if som_mordida:
                som_mordida.play()

            score += 10
            pontos_acumulados_proxima_vida += 10

            if pontos_acumulados_proxima_vida >= 100:
                pontos_acumulados_proxima_vida -= 100
                if vidas < 6:
                    vidas += 1
                    vidas_ganhas_consecutivas += 1

            # Verifica as metas dinâmicas da fase atual para avançar
            if fase_atual < FASE_MAXIMA:
                meta_vidas_fase = CONFIG_FASES[fase_atual]["meta_vidas"]
                meta_score_fase = CONFIG_FASES[fase_atual]["meta_score"]

                if vidas_ganhas_consecutivas >= meta_vidas_fase or score >= meta_score_fase:
                    fase_atual += 1
                    vidas_ganhas_consecutivas = 0
                    gerenciar_musica_fase(fase_atual)

            spawnar_itens()

        if not comeu_fruta:
            corpo_cobra.pop()

    # --- 5.3: RENDERIZAÇÃO GRÁFICA (Desenho na Tela) ---
    if fase_atual == FASE_MAXIMA and vidas > 0:
        indice_cor = (tempo_atual // VELOCIDADE_STROBO) % len(CORES_STROBO)
        cor_fundo_atual = CORES_STROBO[indice_cor]
    else:
        cor_fundo_atual = COR_FUNDO_PADRAO

    if fundo:
        tela.blit(fundo, (0, 0))
    else:
        tela.fill(cor_fundo_atual)

    if pos_fruta:
        if usa_sprites:
            sprite_maca = sprites["maca_vermelha"] if tipo_fruta == "vermelha" else sprites["maca_verde"]
            tela.blit(sprite_maca, pos_fruta)
        else:
            pygame.draw.rect(tela, COR_MACA,
                             (pos_fruta[0] + 5, pos_fruta[1] + 5, tam_personagem - 10, tam_personagem - 10))

    if bomba_ativa and pos_bomba:
        if usa_sprites:
            tela.blit(sprites["bomba"], pos_bomba)
        else:
            pygame.draw.rect(tela, COR_BOMBA,
                             (pos_bomba[0] + 5, pos_bomba[1] + 5, tam_personagem - 10, tam_personagem - 10))

    for indice, parte in enumerate(corpo_cobra):
        if indice == 0:
            if usa_sprites:
                sprite_cabeca = sprites["cabeca"] if vidas > 0 else sprites["morta"]
                tela.blit(sprite_cabeca, (parte[0] - 15, parte[1] - 15))
            else:
                cor_cabeca_atual = COR_CABECA if vidas > 0 else (127, 136, 140)
                pygame.draw.rect(tela, cor_cabeca_atual, (parte[0], parte[1], tam_personagem, tam_personagem))
        else:
            if usa_sprites:
                tela.blit(sprites["corpo"], (parte[0], parte[1]))
            else:
                pygame.draw.rect(tela, COR_CORPO, (parte[0] + 2, parte[1] + 2, tam_personagem - 4, tam_personagem - 4))

    # =========================
    # HUD FINO NO TOPO
    # =========================

    # Barra superior fina
    pygame.draw.rect(
        tela,
        (15, 23, 42),
        (0, 0, LARGURA_TELA, ALTURA_PLACAR)
    )

    pygame.draw.line(
        tela,
        (34, 197, 94),
        (0, ALTURA_PLACAR),
        (LARGURA_TELA, ALTURA_PLACAR),
        2
    )

    # Textos sem emoji
    texto_score = fonte_game.render(
        f"SCORE: {score}",
        True,
        (248, 250, 252)
    )

    texto_vidas = fonte_game.render(
        f"VIDAS: {vidas}",
        True,
        (248, 250, 252)
    )

    if fase_atual < 5:
        texto_fase = fonte_game.render(
            f"FASE: {fase_atual}",
            True,
            (248, 250, 252)
        )
    else:
        texto_fase = fonte_game.render(
            "FASE FINAL",
            True,
            (239, 68, 68)
        )

    # Colocação dos textos
    tela.blit(texto_score, (25, 10))
    tela.blit(texto_vidas, (260, 10))
    tela.blit(texto_fase, (500, 10))

    # GAME OVER
    if vidas <= 0:
        texto_game_over = fonte_game.render(
            "GAME OVER - Pressione uma tecla",
            True,
            (239, 68, 68)
        )

        tela.blit(
            texto_game_over,
            (LARGURA_TELA // 2 - 230, ALTURA_TELA // 2)
        )
    pygame.display.flip()
    relogio.tick(config_fase_atual["fps"])

pygame.quit()
sys.exit()