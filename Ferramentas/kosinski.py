"""Compressão Kosinski (a do recurso de fonte do jogo)."""


def descomprimir(d, i):
    return ler(d, i)[0]


def ler(d, i):
    """(dados descompactados, posição logo depois do fluxo)"""
    saida = bytearray()
    desc, n = d[i] | d[i + 1] << 8, 16
    i += 2

    def bit():
        nonlocal desc, n, i
        b = desc & 1
        desc >>= 1
        n -= 1
        if n == 0:
            desc, n = d[i] | d[i + 1] << 8, 16
            i += 2
        return b

    while True:
        if bit():
            saida.append(d[i])
            i += 1
            continue
        if not bit():
            c = bit() << 1
            c |= bit()
            c += 2
            desloc = d[i] - 256
            i += 1
        else:
            lo, hi = d[i], d[i + 1]
            i += 2
            desloc = (((hi & 0xF8) << 5) | lo) - 0x2000
            c = hi & 7
            if c:
                c += 2
            else:
                c = d[i]
                i += 1
                if c == 0:
                    return bytes(saida), i
                if c == 1:
                    continue
                c += 1
        for _ in range(c):
            saida.append(saida[desloc])


def comprimir(dados, paridade=None):
    """Grava tudo como literal: maior que o original, mas válido.

    paridade=0 ou 1 força tamanho par ou ímpar (usa a instrução nula 00 F0 01).
    """
    for nulas in (0, 1):
        itens = [((1,), bytes([b])) for b in dados]
        itens += [((0, 1), b"\x00\xf0\x01")] * nulas
        itens.append(((0, 1), b"\x00\xf0\x00"))
        saida, corpo = bytearray(), bytearray()
        n = valor = 0
        for codigo, cauda in itens:
            for b in codigo:
                valor |= b << n
                n += 1
                if n == 16:
                    # o descompressor lê o próximo descritor assim que gasta o 16º bit
                    saida += bytes([valor & 255, valor >> 8]) + corpo
                    corpo, n, valor = bytearray(), 0, 0
            corpo += cauda
        saida += bytes([valor & 255, valor >> 8]) + corpo
        if paridade is None or len(saida) % 2 == paridade:
            break
    assert descomprimir(saida, 0) == bytes(dados)
    assert paridade is None or len(saida) % 2 == paridade
    return bytes(saida)
