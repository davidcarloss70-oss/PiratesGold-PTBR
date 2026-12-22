"""Gera a ROM traduzida em Edicoes/ a partir da ROM original e de Textos/pt."""
import re
import struct

import fonte
import letreiros
import patch
import textos

DESTINO = textos.RAIZ / "Edicoes" / "PiratesGold-PTBR.md"
CODIGOS = re.compile(r"%[-0-9]*[a-z]|\$[0-9]")


def traducoes():
    saida = {}
    for arquivo in sorted((textos.RAIZ / "Textos" / "pt").glob("*.txt")):
        for linha in arquivo.read_text(encoding="utf-8").split("\n"):
            if not linha:
                continue
            chave, texto = linha.split("|", 1)
            assert chave not in saida, f"chave repetida: {chave}"
            saida[chave] = (texto.replace("\\r", "\r").replace("\\n", "\n")
                            .replace("\\xD1", "-"))
    return saida


def conferir(original, traduzido):
    for chave, texto in original.items():
        assert chave in traduzido, f"sem tradução: {chave} {texto!r}"
        a, b = CODIGOS.findall(texto), CODIGOS.findall(traduzido[chave])
        assert a == b, f"{chave}: códigos {a} viraram {b}"
    assert set(traduzido) <= set(original), set(traduzido) - set(original)


# Painel da batalha naval: (endereço, bytes originais, bytes novos)
AJUSTES = [
    (0x156BA, "2773", "0000"),          # tira o "'s" depois do nome do jogador
    (0x16862, "2773", "0000"),
    (0x15766, "1d40ffc0", "4e714e71"),  # não força maiúscula em "da Inglaterra"
    (0x16900, "1d40ffe0", "4e714e71"),
    (0x1576C, "0013", "0014"),          # tipo do navio em cima, nação embaixo
    (0x157B6, "0014", "0013"),
    (0x16906, "0013", "0014"),
    (0x16936, "0014", "0013"),
]


# Textos presos no código, fora da tabela. A tradução não pode ser maior.
SOLTOS = [
    (0x6426, "  Game ", "  Jogo "),
    (0x6433, "Unused Slot     ", "Vaga livre      "),
    (0x13C06, "  Game ", "  Jogo "),
    (0x13C13, "Unused Slot     ", "Vaga livre      "),
    (0x13C26, "  Exit without loading.", "  Sair sem carregar."),
    (0xE1AC, "Game Paused...", "Em pausa..."),
]


def montar():
    rom = bytearray(textos.ORIGINAL.read_bytes())
    traduzido = traducoes()
    conferir(textos.extrair(bytes(rom)), traduzido)
    p = textos.ponteiros(rom)
    fonte_nova = fonte.montar(rom)
    letreiros_novos = letreiros.montar(rom)

    blocos = []
    for n in range(textos.TOTAL - 1):
        bloco = bytes(rom[p[n]:p[n + 1]])
        if n in textos.EXPEDICOES:  # nome em campo fixo dentro de um registro
            nome = bloco.split(b"\0")[0]
            campo = len(nome)
            while bloco[campo] == 0:
                campo += 1
            novo = fonte.codificar(traduzido[f"{n}.0"])
            assert len(novo) < min(campo, 22), f"{n}: nome longo demais ({traduzido[f'{n}.0']})"
            bloco = novo.ljust(campo, b"\0") + bloco[campo:]
        elif textos.PRIMEIRO <= n < textos.FIM:
            cabecalho, frases = textos.partes(bloco)
            frases = [fonte.codificar(traduzido[f"{n}.{k}"]) if f"{n}.{k}" in traduzido else f
                      for k, f in enumerate(frases)]
            bloco = cabecalho + b"\0".join(frases)
            if not cabecalho:
                assert len(bloco) < 0x400, f"{n}: passa do buffer do jogo ({len(bloco)})"
        # O processador trava ao ler palavras em endereço ímpar: cada bloco
        # precisa terminar com a mesma paridade do original.
        if (len(bloco) ^ (p[n + 1] - p[n])) & 1:
            bloco += b"\0"
        blocos.append(bloco)

    for onde, antes, depois in AJUSTES:
        antes, depois = bytes.fromhex(antes), bytes.fromhex(depois)
        assert rom[onde:onde + len(antes)] == antes, f"ROM diferente em {onde:#x}"
        rom[onde:onde + len(antes)] = depois

    for onde, antes, depois in SOLTOS:
        antes, depois = antes.encode("ascii") + b"\0", fonte.codificar(depois)
        assert rom[onde:onde + len(antes)] == antes, f"ROM diferente em {onde:#x}"
        assert len(depois) < len(antes), depois
        rom[onde:onde + len(antes)] = depois.ljust(len(antes), b"\0")

    livre = len(rom)
    rom += b"\xff" * len(rom)  # 1 MB -> 2 MB

    def anexar(dados):
        nonlocal livre
        onde = livre
        rom[onde:onde + len(dados)] = dados
        livre += len(dados) + (len(dados) & 1)
        return onde

    struct.pack_into(">I", rom, fonte.PONTEIRO, anexar(fonte_nova))
    for indice, dados in letreiros_novos.items():
        struct.pack_into(">I", rom, letreiros.TABELA + 4 * indice, anexar(dados))
    # Os blocos precisam ficar em sequência: o jogo tira o tamanho da diferença
    # entre um ponteiro e o seguinte.
    inicio = anexar(b"".join(blocos))
    novos = [inicio]
    for bloco in blocos:
        novos.append(novos[-1] + len(bloco))
    struct.pack_into(f">{textos.TOTAL}I", rom, textos.TABELA, *novos)

    struct.pack_into(">I", rom, 0x1A4, len(rom) - 1)  # o jogo confere o checksum até aqui
    soma = sum(struct.unpack(f">{(len(rom) - 0x200) // 2}H", rom[0x200:])) & 0xFFFF
    struct.pack_into(">H", rom, 0x18E, soma)
    DESTINO.parent.mkdir(exist_ok=True)
    DESTINO.write_bytes(rom)
    original = textos.ORIGINAL.read_bytes()
    dados = patch.criar(original, bytes(rom))
    assert patch.aplicar(original, dados) == rom
    patch.PATCH.parent.mkdir(exist_ok=True)
    patch.PATCH.write_bytes(dados)
    print(len(traduzido), "textos ->", DESTINO, "checksum", hex(soma))


if __name__ == "__main__":
    montar()
