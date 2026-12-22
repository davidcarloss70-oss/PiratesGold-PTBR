"""Letreiros desenhados: o "B" de "Bem-vindo" e o título "Opções :".

Cada recurso é: cabeçalho de 8 bytes (blocos, primeiro bloco, largura, altura,
paleta, opções), blocos 4bpp em Kosinski, um mapa de montagem e, às vezes,
as paletas de cores. O mapa
original é comprimido; aqui ele é gravado cru (opção 0x20 desligada).
"""
import struct

import fonte
import kosinski

TABELA = 0x5DE1C
W_GRANDE, OPTIONS, CABINE = 22, 24, 35
# blocos da cabine (fundo) onde está o texto da placa "Continue"
PRIMEIRO_CABINE, BLOCOS_PLACA = 0x80, range(0x398, 0x3A0)
MAPA_CRU = 0x20
# "Options :" traz as 4 paletas (64 cores de 9 bits) depois do mapa
PALETAS_OPTIONS = slice(0x6DF15, 0x6DF15 + 72)

# cores da paleta: 0 fundo, 9 amarelo, A laranja, B vermelho
CORES = {".": 0, "y": 9, "o": 10, "R": 11}

B_GRANDE = """
................................
................................
................................
................................
................................
................................
................................
................................
..........RRRRRRRRRRRRR.........
.......RRRRRRRRRRRRRRRRRR.......
.....RRRR..RRRRR....RRRRRR......
....RRR....RRRRR.....RRRRRR.....
....RR.....RRRRR......RRRRR.....
....RR.....RRRRR......RRRRR.....
....RRR....RRRRR.....RRRRR......
.....RR....RRRRR....RRRRR.......
...........RRRRRRRRRRRR.........
...........RRRRRRRRRRRRRR.......
...........RRRRR....RRRRRR......
...........RRRRR.....RRRRRR.....
...........RRRRR......RRRRRR....
...........RRRRR......RRRRRR....
...........RRRRR......RRRRRR....
...........RRRRR......RRRRR.....
..RR.......RRRRR.....RRRRRR.....
..RRR.....RRRRRR....RRRRRR......
...RRRRRRRRRRRRRRRRRRRRR........
....RRRRRRR..RRRRRRRRR..........
................................
................................
................................
................................
"""


def ler(rom, indice):
    """(cabeçalho, blocos descompactados)"""
    p = struct.unpack_from(">I", rom, TABELA + 4 * indice)[0]
    return bytes(rom[p:p + 8]), kosinski.descomprimir(rom, p + 8)


def desenhar(blocos, inicio, mapa):
    """Imagem (lista de linhas) montada a partir dos blocos e do mapa."""
    imagem = [[0] * (len(mapa[0]) * 8) for _ in range(len(mapa) * 8)]
    for r, linha in enumerate(mapa):
        for c, bloco in enumerate(linha):
            if not bloco:
                continue
            base = (bloco - inicio) * 32
            for y in range(8):
                for x in range(8):
                    b = blocos[base + y * 4 + x // 2]
                    imagem[r * 8 + y][c * 8 + x] = b >> 4 if x % 2 == 0 else b & 15
    return imagem


def contornar(forma):
    """Pinta uma silhueta como o jogo: miolo vermelho, bordas claras."""
    def cheio(x, y):
        return 0 <= y < len(forma) and 0 <= x < len(forma[0]) and forma[y][x]

    saida = []
    for y, linha in enumerate(forma):
        nova = []
        for x, v in enumerate(linha):
            if not v:
                nova.append(0)
            elif not cheio(x - 1, y) or not cheio(x, y - 1):
                nova.append(10)
            elif not cheio(x + 1, y) or not cheio(x, y + 1):
                nova.append(9)
            else:
                nova.append(11)
        saida.append(nova)
    return saida


def opcoes(original):
    """Monta "Opções :" com as letras de "Options :"."""
    def recorte(x0, x1):
        return [linha[x0:x1] for linha in original]

    o = recorte(64, 80)
    silhueta = [[bool(v) for v in linha] for linha in o]

    c = [linha[:] for linha in silhueta]  # o aberto à direita
    for y in range(11, 17):
        for x in range(9, 16):
            c[y][x] = False
    cedilha = {20: (7, 9), 21: (7, 9), 22: (8, 11), 23: (9, 12), 24: (9, 12), 25: (6, 11)}
    for y, (a, b) in cedilha.items():
        for x in range(a, b):
            c[y][x] = True

    e = [linha[:] for linha in silhueta]  # o com traço no meio e boca embaixo
    for y in (13, 14):
        for x in range(5, 13):
            e[y][x] = True
    for y in (15, 16):
        for x in range(10, 16):
            e[y][x] = False

    til = [[False] * 16 for _ in original]
    for y, colunas in {1: (6, 7, 8, 12), 2: (5, 6, 7, 8, 9, 11, 12), 3: (4, 5, 6, 9, 10, 11),
                       4: (4, 10)}.items():
        for x in colunas:
            til[y][x] = True
    o_til = [[a or b for a, b in zip(linha, acento)]
             for linha, acento in zip(o, contornar(til))]

    partes = [recorte(0, 31), recorte(31, 48), contornar(c), o_til, contornar(e),
              recorte(98, 114), recorte(118, 128)]
    # Espaçamento entre as partes escolhido para caber nos 46 blocos do jogo
    # (negativo = as letras se encostam um pixel).
    linhas = []
    for y in range(len(original)):
        linha = list(partes[0][y])
        for folga, parte in zip((-1, -1, 0, 0, -1, 1), partes[1:]):
            if folga < 0:
                junta = [a or b for a, b in zip(linha[folga:], parte[y][:-folga])]
                linha = linha[:folga] + junta + parte[y][-folga:]
            else:
                linha += [0] * folga + parte[y]
        linhas.append((linha + [0] * 128)[:128])
    return linhas


def fatiar(imagem, inicio, limite):
    """Corta em blocos de 8x8, sem repetir, e devolve (blocos, mapa)."""
    blocos, mapa = [], []
    for y0 in range(0, len(imagem), 8):
        for x0 in range(0, len(imagem[0]), 8):
            bloco = bytes(imagem[y][x] << 4 | imagem[y][x + 1]
                          for y in range(y0, y0 + 8) for x in range(x0, x0 + 8, 2))
            if not any(bloco):
                mapa.append(0)
                continue
            if bloco not in blocos:
                blocos.append(bloco)
            mapa.append(inicio + blocos.index(bloco))
    assert len(blocos) <= limite, f"{len(blocos)} blocos; o jogo reserva {limite}"
    return blocos, mapa


def recurso(cabecalho, imagem, cauda=b""):
    quantos, inicio, largura, altura, paleta, opcoes_ = struct.unpack(">HHBBBB", cabecalho)
    assert paleta == 0 and len(imagem) == altura * 8 and len(imagem[0]) == largura * 8
    blocos, mapa = fatiar(imagem, inicio, quantos)
    return (struct.pack(">HHBBBB", len(blocos), inicio, largura, altura, paleta,
                        opcoes_ & ~MAPA_CRU)
            + kosinski.comprimir(b"".join(blocos), paridade=0)
            + struct.pack(f">{len(mapa)}H", *mapa) + cauda)


# mapa original de "Options :" (16 x 4), como o jogo o monta na tela
_MAPA_OPTIONS = [
    [0xC8, 0xC9, 0xCA, 0xCB, 0xCC, 0xCD, 0xCE, 0xCF, 0xD0, 0xD1, 0xD2, 0xD3, 0xD0, 0xD4, 0, 0xD2],
    [0xD5, 0, 0, 0xD6, 0xD7, 0xD8, 0xD9, 0xDA, 0xDB, 0xDC, 0xDD, 0xDE, 0xDF, 0xE0, 0, 0xE1],
    [0xE2, 0xE3, 0xE4, 0xE5, 0xE6, 0xE7, 0xE8, 0xE8, 0xE9, 0xEA, 0xEB, 0xEC, 0xED, 0xEE, 0, 0xEF],
    [0xF0, 0xF1, 0xF2, 0xF3, 0xF4, 0xF5] + [0] * 10,
]


def placa(rom):
    """Troca o "Continue" da placa da cabine por "Seguir" (mapa e paletas iguais)."""
    p, proximo = struct.unpack_from(">2I", rom, TABELA + 4 * CABINE)
    blocos, fim = kosinski.ler(rom, p + 8)
    blocos = bytearray(blocos)
    letras = kosinski.descomprimir(rom, struct.unpack_from(">I", rom, fonte.PONTEIRO)[0] + 8)

    # área de 64 x 8 pixels formada pelos 8 blocos da placa
    area = [[0] * 64 for _ in range(8)]
    for c, bloco in enumerate(BLOCOS_PLACA):
        base = (bloco - PRIMEIRO_CABINE) * 32
        for y in range(8):
            for x in range(8):
                b = blocos[base + y * 4 + x // 2]
                area[y][c * 8 + x] = b >> 4 if x % 2 == 0 else b & 15

    for linha in area:  # apaga o texto antigo (fundo da placa = cor 6)
        linha[1:63] = [6] * 62
    for cor, desvio in ((2, 1), (10, 0)):  # sombra e depois a letra
        for n, letra in enumerate("Seguir"):
            base = (ord(letra) - fonte.PRIMEIRO_BLOCO) * 32
            for y in range(8):
                for x in range(8):
                    b = letras[base + y * 4 + x // 2]
                    tinta = (b >> 4 if x % 2 == 0 else b & 15) == fonte.TINTA
                    if tinta and y + desvio < 8:
                        area[y + desvio][8 + n * 8 + x + desvio] = cor

    for c, bloco in enumerate(BLOCOS_PLACA):
        base = (bloco - PRIMEIRO_CABINE) * 32
        blocos[base:base + 32] = bytes(area[y][c * 8 + x] << 4 | area[y][c * 8 + x + 1]
                                       for y in range(8) for x in range(0, 8, 2))
    return (bytes(rom[p:p + 8]) + kosinski.comprimir(blocos, paridade=fim % 2)
            + bytes(rom[fim:proximo]))


def montar(rom):
    """{índice na tabela: recurso novo}"""
    cabecalho_w, _ = ler(rom, W_GRANDE)
    b = [[CORES[c] for c in linha] for linha in B_GRANDE.split()]
    b = contornar([[bool(v) for v in linha] for linha in b])

    cabecalho_o, blocos = ler(rom, OPTIONS)
    titulo = opcoes(desenhar(blocos, 0xC8, _MAPA_OPTIONS))
    return {
        W_GRANDE: recurso(cabecalho_w, b),
        OPTIONS: recurso(cabecalho_o, titulo, bytes(rom[PALETAS_OPTIONS])),
        CABINE: placa(rom),
    }
