"""Cria e aplica o patch BPS, que não carrega o conteúdo original da ROM:
o que já existe nela (mesmo que mude de lugar) vira uma instrução de cópia.

Uso: python Ferramentas/patch.py   (aplica Patches/ na ROM de ROM/)
"""
import struct
import zlib

import textos

PATCH = textos.RAIZ / "Patches" / "PiratesGold-PTBR.bps"
CHAVE = 8  # menor trecho procurado na ROM original


def _numero(n):
    saida = bytearray()
    while True:
        x, n = n & 0x7F, n >> 7
        if not n:
            saida.append(0x80 | x)
            return bytes(saida)
        saida.append(x)
        n -= 1


def criar(origem, destino):
    indice = {}
    for i in range(len(origem) - CHAVE + 1):
        indice.setdefault(origem[i:i + CHAVE], []).append(i)

    def tamanho(a, i, j):
        """quantos bytes de a a partir de i repetem os de destino a partir de j"""
        n, fim = 0, min(len(a) - i, len(destino) - j)
        while n + 32 <= fim and a[i + n:i + n + 32] == destino[j + n:j + n + 32]:
            n += 32
        while n < fim and a[i + n] == destino[j + n]:
            n += 1
        return n

    saida = bytearray(b"BPS1" + _numero(len(origem)) + _numero(len(destino)) + _numero(0))
    literal = bytearray()
    cursor = [0, 0]  # posições relativas de SourceCopy e TargetCopy

    def acao(tipo, n):
        saida.extend(_numero((n - 1) << 2 | tipo))

    def despejar():
        if literal:
            acao(1, len(literal))
            saida.extend(literal)
            literal.clear()

    def copiar(tipo, de, n):
        acao(tipo, n)
        k = tipo - 2
        passo = de - cursor[k]
        saida.extend(_numero(abs(passo) << 1 | (passo < 0)))
        cursor[k] = de + n

    j = 0
    while j < len(destino):
        mesmo = tamanho(origem, j, j) if j < len(origem) else 0
        melhor, onde = 0, 0
        for i in indice.get(destino[j:j + CHAVE], [])[:64]:
            n = tamanho(origem, i, j)
            if n > melhor:
                melhor, onde = n, i
        repetido = 0
        if j:  # byte repetido (preenchimento)
            while j + repetido < len(destino) and destino[j + repetido] == destino[j - 1]:
                repetido += 1
        maior = max(mesmo, melhor, repetido)
        if maior < 4:
            literal.append(destino[j])
            j += 1
            continue
        despejar()
        if mesmo == maior:
            acao(0, maior)
        elif repetido == maior:
            copiar(3, j - 1, maior)
        else:
            copiar(2, onde, maior)
        j += maior
    despejar()
    saida += struct.pack("<2I", zlib.crc32(origem), zlib.crc32(destino))
    saida += struct.pack("<I", zlib.crc32(saida))
    return bytes(saida)


def aplicar(origem, patch):
    assert patch[:4] == b"BPS1" and zlib.crc32(patch[:-4]) == struct.unpack("<I", patch[-4:])[0], \
        "patch corrompido"
    pos = 4

    def numero():
        nonlocal pos
        valor, peso = 0, 1
        while True:
            x = patch[pos]
            pos += 1
            valor += (x & 0x7F) * peso
            if x & 0x80:
                return valor
            peso <<= 7
            valor += peso

    tam_origem, tam_destino, meta = numero(), numero(), numero()
    pos += meta
    crc_origem, crc_destino = struct.unpack("<2I", patch[-12:-4])
    assert len(origem) == tam_origem and zlib.crc32(origem) == crc_origem, \
        "esta não é a ROM esperada (Pirates! Gold, versão americana)"
    saida = bytearray()
    cursor = [0, 0]
    while pos < len(patch) - 12:
        x = numero()
        tipo, n = x & 3, (x >> 2) + 1
        if tipo == 0:
            saida += origem[len(saida):len(saida) + n]
        elif tipo == 1:
            saida += patch[pos:pos + n]
            pos += n
        else:
            passo = numero()
            k = tipo - 2
            cursor[k] += -(passo >> 1) if passo & 1 else passo >> 1
            if tipo == 2:
                saida += origem[cursor[k]:cursor[k] + n]
            else:  # pode ler o que acabou de escrever
                for i in range(n):
                    saida.append(saida[cursor[k] + i])
            cursor[k] += n
    assert len(saida) == tam_destino and zlib.crc32(saida) == crc_destino, "resultado incorreto"
    return bytes(saida)


if __name__ == "__main__":
    destino = textos.RAIZ / "Edicoes" / "PiratesGold-PTBR.md"
    rom = aplicar(textos.ORIGINAL.read_bytes(), PATCH.read_bytes())
    destino.parent.mkdir(exist_ok=True)
    destino.write_bytes(rom)
    print("ROM traduzida em", destino)
