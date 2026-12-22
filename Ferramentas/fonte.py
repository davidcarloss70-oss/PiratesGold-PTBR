"""Acentos na fonte 8x8 do jogo (recurso Kosinski com 97 blocos a partir do 0x1F)."""
import struct

import kosinski

PONTEIRO = 0xB756C + 3 * 4
PRIMEIRO_BLOCO = 0x1F
FUNDO, TINTA = 1, 2

AGUDO = ["....##..", "...##..."]
GRAVE = ["..##....", "...##..."]
CIRC = ["...##...", "..#..#.."]
TIL = ["..##.#..", ".#.##..."]

# letra -> (caractere que os textos não usam, letra base, acento das linhas 0 e 1)
ACENTOS = {
    "á": ("#", "a", AGUDO), "ã": ("&", "a", TIL), "é": ("*", "e", AGUDO),
    "ê": ("<", "e", CIRC), "í": (">", "i", AGUDO), "ó": ("[", "o", AGUDO),
    "õ": ("\\", "o", TIL), "ú": ("]", "u", AGUDO), "ç": ("_", "c", None),
    "à": ("=", "a", GRAVE), "â": ("@", "a", CIRC), "ô": ("^", "o", CIRC),
}
# maiúsculas: o acento ocupa a linha 0 e a letra perde uma linha do meio
MAIUSCULAS = {"É": ("X", "E", "....##.."), "Í": ("`", "I", "....##.."), "Á": ("+", "A", "....##..")}
TODOS = {**ACENTOS, **MAIUSCULAS}
RESERVADOS = {v[0] for v in TODOS.values()}


def codificar(texto):
    saida = bytearray()
    for c in texto:
        if c in TODOS:
            saida.append(ord(TODOS[c][0]))
        elif c in RESERVADOS or not (c in "\r\n" or 32 <= ord(c) < 123):
            raise ValueError(f"caractere sem desenho na fonte: {c!r} em {texto!r}")
        else:
            saida.append(ord(c))
    return bytes(saida)


def montar(rom):
    """Recurso da fonte (cabeçalho + dados comprimidos) já com os acentos."""
    recurso = struct.unpack_from(">I", rom, PONTEIRO)[0]
    tiles = bytearray(kosinski.descomprimir(rom, recurso + 8))
    assert len(tiles) == 97 * 32

    def posicao(c):
        return (ord(c) - PRIMEIRO_BLOCO) * 32

    for slot, base, acento in ACENTOS.values():
        i = posicao(base)
        px = [[tiles[i + y * 4 + x // 2] >> (4 if x % 2 == 0 else 0) & 15 for x in range(8)]
              for y in range(8)]
        linhas = dict(enumerate(acento)) if acento else {7: "...##..."}
        for y, desenho in linhas.items():
            px[y] = [TINTA if p == "#" else FUNDO for p in desenho]
        j = posicao(slot)
        for y in range(8):
            for x in range(0, 8, 2):
                tiles[j + y * 4 + x // 2] = px[y][x] << 4 | px[y][x + 1]
    for slot, base, acento in MAIUSCULAS.values():
        i, j = posicao(base), posicao(slot)
        linhas = [tiles[i + y * 4:i + y * 4 + 4] for y in range(8)]
        cores = [TINTA if p == "#" else FUNDO for p in acento]
        topo = bytes(cores[x] << 4 | cores[x + 1] for x in range(0, 8, 2))
        tiles[j:j + 32] = b"".join([topo] + [linhas[y] for y in (0, 1, 2, 4, 5, 6, 7)])
    return bytes(rom[recurso:recurso + 8]) + kosinski.comprimir(tiles)
