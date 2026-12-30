# Escrita Humana sem IA PT-BR

Escreve, revisa e reescreve textos em português do Brasil com voz humana natural, zerando cara de IA, clichês e tom robótico em textos curtos, mensagens cotidianas (WhatsApp, Instagram), artigos, relatórios, roteiros longos, PDFs editoriais, livros completos e textos com voz regional brasileira (capital e interior).

## Diferencial em português do Brasil (PT-BR)

A principal diferença e relevância desta skill é ser **nativamente construída e calibrada para o português do Brasil**, e não uma tradução ou adaptação genérica de guias em inglês. Por dominar a sintaxe viva (economia pronominal, tempos verbais, próclise, posição do adjetivo, prosódia), o ofício literário brasileiro, a diferenciação capital vs. interior (incluindo detalhamento individual dos 9 estados do Nordeste) e os tiques específicos de IA em PT-BR, ela tende a entregar resultados claramente superiores nessa língua em comparação a skills genéricas ou multilíngues.

## Arquitetura compacta e contexto enxuto

Esta skill passou por **compactação e otimização de instruções com carregamento progressivo sob demanda**, entregando alta precisão editorial **sem encher a janela de contexto**:
- O `SKILL.md` mantém apenas o núcleo positivo universal de PT-BR e o protocolo de controle.
- `references/obras-longas-e-generos.md` só é carregado em obras longas, ficção ou gênero específico.
- `references/variacoes-regionais-br.md` (e sua sub-referência `nordeste-por-estado.md`) só entram quando há voz regional brasileira.
- `references/catalogo-auditoria.md` nunca entra no contexto do escritor: fica isolado exclusivamente nos subagentes cegos do Time Red.

## Estrutura da skill

- `SKILL.md`
- `references/obras-longas-e-generos.md`
- `references/variacoes-regionais-br.md`
- `references/variacoes-regionais-br/nordeste-por-estado.md`
- `references/red-team-prompts.md`
- `references/catalogo-auditoria.md`
- `scripts/ptbr_lint.py`
- `LICENSE`

## Licença

Consulte o arquivo `LICENSE` neste diretório.
