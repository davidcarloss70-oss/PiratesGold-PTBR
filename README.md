# Pirates! Gold (Mega Drive) em português do Brasil

**Versão em teste.** Tradução de fã de *Pirates! Gold* (Sega Genesis, versão americana). Projeto de [davidcarloss70-oss](https://github.com/davidcarloss70-oss), com tradução, programação e testes assistidos por IA (Claude).

![Telas traduzidas](Testes/telas.png)

## Como jogar

1. Use uma cópia limpa da ROM americana. Confira o SHA-256, `3c92fa1cd7d8ad869122f8729d7f3d1da9557975b4b6b81dffd6085916a20e33`.
2. Aplique [o patch BPS](Patches/PiratesGold-PTBR.bps) com um aplicador de BPS (como o Floating IPS). Quem tem Python 3 pode colocar a ROM em `ROM/Pirates! Gold (USA).md` e rodar `python Ferramentas/patch.py`.
3. Comece uma partida nova. Estados salvos do emulador feitos antes do patch ainda mostram a versão antiga.

O repositório não contém a ROM original nem a traduzida.

## O que está em português

- Diálogos, menus e mensagens da tabela de textos do jogo (810 trechos), com acentos.
- Os letreiros "Bem-vindo" e "Opções", e a placa "Seguir" da cabine.
- O painel da batalha naval, com a ordem das palavras ajustada.
- Vagas de salvamento e aviso de pausa.

Sobrenomes, cidades e personagens históricos ficaram como no original.

## Testes e pendências

Testado no emulador Genesis Plus GX **apenas no começo do jogo**: menus, abertura, primeiro duelo, navegação, batalha naval e cabine. Cidades, governador, taverna, comércio e finais ainda não foram vistos na tela, e não houve teste em console real. Pode haver texto cortado, concordância estranha ou travamento.

Ainda em inglês:

- as unidades "TONS" e "DAYS" na tela da tripulação;
- as palavras pintadas no cenário ("GOODS", "FOOD", "SUGAR");
- o nome do jogo e o aviso de região exibido em consoles de outra região.

Encontrou um problema? Abra uma *issue* com uma foto da tela.

## Editar e recompilar

Requer Python 3.11 ou mais novo, sem bibliotecas extras. Coloque a ROM em `ROM/`.

- `Editor.bat` (ou `python Ferramentas/editor.py`) abre o editor em português: buscar, editar, salvar e **Gerar ROM**.
- `python Ferramentas/compilar.py` gera `Edicoes/PiratesGold-PTBR.md` e o patch.

| Arquivo | Conteúdo |
| --- | --- |
| `Textos/pt/*.txt` | traduções, no formato `chave\|texto`; `\r` quebra a linha |
| `Ferramentas/textos.py` | leitura da tabela de textos; rodado direto, lista o inglês em `Textos/original.txt` |
| `Ferramentas/fonte.py` | acentos desenhados na fonte do jogo |
| `Ferramentas/letreiros.py` | redesenho dos letreiros |
| `Ferramentas/kosinski.py` | compressão usada pelo jogo |
