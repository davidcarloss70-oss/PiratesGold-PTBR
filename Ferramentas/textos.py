"""Leitura da tabela de textos do jogo.

Os textos são 412 blocos em sequência, acessados por uma tabela de ponteiros.
Um bloco é uma frase solta, uma lista (00, quantidade, frases) ou um registro
de tamanho fixo que começa pelo nome. Cada trecho traduzível ganha a chave
"bloco.parte".
"""
import re
import struct
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ORIGINAL = RAIZ / "ROM" / "Pirates! Gold (USA).md"
TABELA, TOTAL = 0x1FADC, 412
PRIMEIRO, FIM = 14, 408          # blocos de texto corrido
EXPEDICOES = range(385, 407)     # registros: nome em campo fixo
NOMES_PROPRIOS = range(299, 303)  # sobrenomes


def ponteiros(rom):
    return list(struct.unpack_from(f">{TOTAL}I", rom, TABELA))


def partes(bloco):
    """(cabeçalho, frases) de um bloco de texto."""
    if len(bloco) > 2 and bloco[0] == 0 and bloco[1]:
        resto = bloco[2:].split(b"\0")
        if len(resto) > bloco[1]:
            return bloco[:2], resto
    return b"", bloco.split(b"\0")


def escrever(b):
    return "".join("\\r" if c == 13 else "\\n" if c == 10 else chr(c) if 32 <= c < 127 else f"\\x{c:02X}"
                   for c in b)


def extrair(rom):
    p = ponteiros(rom)
    itens = {}
    for n in range(PRIMEIRO, FIM):
        bloco = rom[p[n]:p[n + 1]]
        if n in EXPEDICOES:
            itens[f"{n}.0"] = escrever(bloco.split(b"\0")[0])
            continue
        if n in NOMES_PROPRIOS:
            continue
        for k, frase in enumerate(partes(bloco)[1]):
            if re.search(rb"[A-Za-z]", re.sub(rb"%[-0-9]*[a-z]|\$[0-9]", b"", frase)):
                itens[f"{n}.{k}"] = escrever(frase)
    return itens


if __name__ == "__main__":
    itens = extrair(ORIGINAL.read_bytes())
    (RAIZ / "Textos" / "original.txt").write_text(
        "".join(f"{k}\t{v}\n" for k, v in itens.items()), encoding="utf-8", newline="\n")
    print(len(itens), "trechos,", sum(map(len, itens.values())), "caracteres")
