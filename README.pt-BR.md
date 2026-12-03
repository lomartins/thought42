<p align="center"><a href="README.md">English</a> | <b>Português (Brasil)</b></p>

<p align="center">
  <img src="assets/banner.svg" alt="thought42: o Deep Thought, um computador dourado de cabeça inclinada presa pelos cantos de baixo por duas hastes com gancho, com um braço dobrado apoiando por baixo, mostra 42 do alto de uma pirâmide de degraus para uma multidão. Ache a pergunta real. Depois mereça a resposta." width="100%">
</p>

<p align="center">
  <b>Seu agente responde rápido demais. O thought42 faz ele pesquisar antes.</b><br>
  Uma Agent Skill para Claude Code, Codex, Cursor, OpenCode, Gemini CLI e Hermes.
</p>

<p align="center">
  <a href="https://github.com/lomartins/thought42/stargazers"><img src="https://img.shields.io/github/stars/lomartins/thought42?style=flat&logo=github&label=stars&color=E3AE3F" alt="GitHub stars"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/lomartins/thought42?color=173F78" alt="MIT license"></a>
  <a href="https://github.com/lomartins/thought42/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/lomartins/thought42/ci.yml?branch=main&label=CI" alt="CI status"></a>
  <img src="https://img.shields.io/badge/Agent%20Skills-SKILL.md-16132A" alt="Agent Skills format">
</p>

---

Em *O Guia do Mochileiro das Galáxias*, um computador gigante chamado Deep Thought (o Pensador Profundo) trabalha por 7,5 milhões de anos e responde "42". Ninguém consegue usar essa resposta, porque ninguém sabia qual era a pergunta.

Os agentes de código têm o problema oposto. Respondem em segundos, com dados de treino de meses atrás e fontes que nunca abriram.

O **thought42** resolve as duas metades: achar a pergunta de verdade, depois merecer a resposta e mostrar de onde ela veio. Antes de responder qualquer coisa que valha pesquisa, seu agente:

1. descobre a **pergunta real** por trás da que você digitou,
2. divide em **subperguntas** e vai atrás de **fontes primárias** (dados, documentação, artigos, código, produtos),
3. procura o **melhor argumento contra** a própria resposta,
4. **para por uma regra escrita**, não por uma sensação de "já deu",
5. responde **primeiro e sem rodeio**, com nível de confiança, ressalvas e uma citação em cada afirmação.

Depois, um script confere as citações antes de você ver a resposta.

## Veja funcionando

Fizemos uma pergunta simples a uma sessão nova de agente, com o thought42 instalado e mais nada alterado:

> **What are the best skills to learn for the coming years with AI?**
> (Quais são as melhores habilidades para aprender nos próximos anos com IA?)

Antes de responder, o agente reescreveu a pergunta como *"onde colocar um tempo limitado de estudo para que renda e empregabilidade se sustentem até cerca de 2030?"*, dividiu em 7 subperguntas e foi ler.

| O que ele fez | Quantidade |
|---|---|
| Subperguntas | 7 (4 respondidas, 2 parciais, 1 marcada como sem resposta) |
| Fontes lidas e citadas | 22, de 16 sites diferentes |
| Fontes primárias (nota A) | 15 |
| Frases factuais sem citação | 0 (conferido pelo `citecheck.py`) |
| Fontes contrárias tratadas | sim: estudos que defendem que o impacto no emprego é pequeno |

A pergunta foi feita em inglês, e o agente respondeu em português, porque o perfil dele pede português do Brasil. Este é o miolo da resposta original, copiado como saiu:

> **Resposta:** [inference] Aposte em três coisas, nesta ordem: (1) fluência prática em IA no seu próprio ofício (usar, delegar a agentes, conferir o resultado); (2) julgamento: pensamento analítico e crítico, controle de qualidade do que a IA entrega; (3) habilidades humanas e de liderança (comunicação, empatia, criatividade). Quase ninguém precisa saber construir modelos; o prêmio está em aplicar IA bem em qualquer área.[17][7][9]
>
> **Por quê**
> 1. Quem tem habilidade em IA ganha mais, e o sinal aparece em duas bases independentes.[2][7] ... (confiança: média)
> 2. O valor está fora de TI.[7] 51% das vagas que pedem IA estavam fora de TI e ciência da computação em 2024.[7] ... (confiança: média; a base de vagas é dos EUA)
> 3. Julgamento e habilidades humanas sobem à medida que a IA absorve tarefas rotineiras.[1][9] ... (confiança: alta)

Cada motivo veio com números datados, nível de confiança e citações, e as ressalvas apontaram os estudos que discordam. Uma subpergunta (dados do Brasil) não tinha bons dados, e a resposta disse isso em vez de chutar.

**[Leia a execução completa: pergunta, notas, registro de fontes e resposta →](examples/best-ai-skills/README.pt-BR.md)**

## Instalação

Escolha seu agente. Cada linha abaixo foi conferida com a documentação atual do agente ou com o `--help`, em 2026-12-03.

| Agente | Uma linha |
|---|---|
| **Qualquer agente** ([skills CLI](https://github.com/vercel-labs/skills)) | `npx skills add lomartins/thought42 -g` |
| **Claude Code** (plugin) | `/plugin marketplace add lomartins/thought42` e depois `/plugin install thought42@thought42` |
| **Codex** | `npx skills add lomartins/thought42 -g -a codex` |
| **Cursor** | `npx skills add lomartins/thought42 -g -a cursor` |
| **OpenCode** | `npx skills add lomartins/thought42 -g -a opencode` |
| **Gemini CLI** | `gemini skills install https://github.com/lomartins/thought42.git --path skills/thought42 --consent` |
| **Hermes** | `hermes skills install lomartins/thought42/skills/thought42 --category research --yes` |

<details>
<summary>Instalação manual (sem gerenciador de pacotes)</summary>

```bash
git clone --depth 1 https://github.com/lomartins/thought42
mkdir -p ~/.agents/skills && cp -r thought42/skills/thought42 ~/.agents/skills/
```

Codex, Cursor, OpenCode e Gemini CLI leem `~/.agents/skills`. No Claude Code, copie para `~/.claude/skills/`. Para um projeto só, copie para `.agents/skills/` ou `.claude/skills/` dentro dele.

</details>

Os scripts só precisam de Python 3.10+ e bash. Sem chaves de API, sem servidor, sem pacotes extras.

## Começo rápido

Pergunte ao seu agente algo que mereça uma resposta de verdade:

```text
What are the best skills to learn for the coming years with AI?
Should we move our mobile app from React Native to Kotlin Multiplatform?
How does Cursor's tab completion decide what to suggest?
Which open-source vector database should a 5-person team pick today?
```

A skill dispara sozinha em perguntas assim. Para forçar, chame pelo nome: *"Use thought42: ..."*. Para ir fundo, diga *"deep research"* e ela muda para o modo durável, descrito abaixo.

## Como funciona

```mermaid
flowchart LR
    Q[Pergunta] --> F[Achar a pergunta real]
    F --> S[Subperguntas]
    S --> G[Coletar amplo, depois fundo<br/>fontes primárias primeiro]
    G --> N[Notas + registro de fontes]
    N --> C[Passada contrária]
    C --> R{Regra de suficiência}
    R -- ainda não --> G
    R -- vale --> A[Resposta primeiro<br/>confiança + citações]
    A --> V[citecheck.py]
    V -- falha --> A
```

**A regra de suficiência** é o coração do projeto. O agente só pode parar quando as cinco condições valem:

| Regra | Significado |
|---|---|
| Cobertura | toda subpergunta está respondida, parcial ou declarada sem resposta, com evidência |
| Independência | toda afirmação de que a resposta depende tem duas fontes independentes, uma delas primária, ou é marcada como fonte única |
| Saturação | as últimas fontes novas não mudaram a resposta |
| Dissenso | a visão contrária mais forte foi encontrada e tratada |
| Atualidade | tudo que depende do tempo tem data e é recente o bastante |

**A profundidade acompanha a pergunta.**

| Modo | Para | O que acontece |
|---|---|---|
| Rápido | fatos e conselhos de baixo risco | uma sessão, no mínimo 8 fontes de 5 sites |
| Padrão | decisões, comparações, "os próximos anos" | arquivo de notas, passada contrária, no mínimo 20 fontes de 10 sites |
| Durável | pesquisa de várias horas, muitos produtos, relatórios que as pessoas usam para agir | trilhas em paralelo, notas compartilhadas, síntese, revisão rigorosa com ciclos de correção, pontos de checagem humanos, um runner que retoma de onde parou |

### O que vem dentro

```text
skills/thought42/
  SKILL.md                        o contrato, os modos, o fluxo, as regras fixas
  references/
    question-framing.md           achar a pergunta por trás da pergunta
    sources.md                    notas das fontes, onde mora a evidência primária, páginas bloqueadas
    notes-and-verification.md     linhas de achados, conferência de números, registro de conflitos
    sufficiency.md                a regra de parada e a ficha de profundidade
    answer-format.md              modelo de resposta primeiro e escala de confiança
    teardown-and-reverse-engineering.md   produtos, apps, APIs, binários
    durable-mode.md               execuções de várias horas: trilhas, síntese, revisão, portões
  scripts/
    ledger.py                     registro de fontes com ids estáveis (JSON Lines)
    citecheck.py                  reprova um rascunho com afirmações sem citação ou ids quebrados
    t42-run.sh                    runner durável para pipelines em etapas que podem ser retomadas
```

### Os scripts

**`citecheck.py`** lê uma resposta pronta e sai com código diferente de zero se uma frase factual não tiver citação, se uma citação apontar para uma fonte que não existe ou se a resposta tiver menos fontes que o mínimo:

```console
$ python3 citecheck.py examples/best-ai-skills/answer.md --min-sources 20 --min-domains 10
citecheck: OK claims=37 cited=27 marker_only=10 uncited=0 sources_cited=22/22 domains=16
```

`marker_only` conta as frases que o agente marcou como `[inference]` ou `[unverified]` em vez de citar: o raciocínio dele mesmo, com a etiqueta certa.

**`ledger.py`** guarda uma linha JSON por fonte, remove duplicatas pela URL e gera o bloco de Fontes. Assim a citação é escrita na hora em que a página é lida, nunca reconstruída de memória.

**`t42-run.sh`** roda uma pesquisa longa como um pipeline de etapas, para qualquer agente de linha de comando:

```text
agent = claude -p --model {model} --effort {effort} --permission-mode acceptEdits < {prompt}

stage track-a  prompts/track-a.md  wave=1 model=sonnet effort=medium out=tracks/a/REPORT.md
stage track-b  prompts/track-b.md  wave=1 model=sonnet effort=medium out=tracks/b/REPORT.md
stage synth    prompts/synth.md    wave=2 model=opus   effort=high   out=synth/REPORT.md checkpoint
stage review   prompts/review.md   wave=3 model=opus   effort=high   verdict=review/VERDICT fix=fix rounds=3
stage fix      prompts/fix.md      wave=0 model=opus   effort=high
check cites    wave=4 :: python3 citecheck.py synth/REPORT.md --min-sources 40
```

Ele usa um pidfile como trava, mostra o status ao vivo pelo processo e pela idade do log, retoma depois de uma queda ou reinício, grava marcas de etapa concluída, espera o fim de limites de uso lendo erros estruturados (e não palavras soltas no log), escolhe modelo e esforço por etapa, pausa em pontos de checagem humanos, repete ciclos de revisão e correção e avisa você quando termina ou para.

## Comparação com ferramentas de pesquisa de uma tacada

Projetos como [gpt-researcher](https://github.com/assafelovic/gpt-researcher), [dzhng/deep-research](https://github.com/dzhng/deep-research) e [open_deep_research](https://github.com/langchain-ai/open_deep_research) funcionam como aplicativos independentes: você inicia um script, ele roda um ciclo de pesquisa e entrega um relatório. O thought42 vive dentro do agente que você já usa.

| | Apps de pesquisa de uma tacada | thought42 |
|---|---|---|
| Onde roda | no próprio app ou script, com chaves de API próprias | dentro do agente que você já usa |
| Quando roda | quando você o inicia | sempre que uma pergunta merece pesquisa, por gatilho |
| O que muda | gera um relatório | muda o jeito como o agente responde tudo |
| Parada | configuração de profundidade ou amplitude, número de iterações | uma regra de suficiência escrita, que o agente precisa mostrar que cumpriu |
| Citações | coletadas pelo pipeline | uma por frase, e depois conferidas por um script |
| Execuções longas | um processo só | pipeline em etapas que retoma de onde parou, com ciclos de revisão e pontos de checagem |
| Dependências | pacotes Python ou Node, chaves de API de busca | nenhuma além de Python e bash |

Escolha um deles se quiser um app de pesquisa com interface própria. Escolha o thought42 se quiser que o seu próprio agente de código pare de chutar.

## FAQ

**Isso deixa toda resposta lenta?**
Não. Perguntas triviais e perguntas sobre o seu código ou a sua conversa são respondidas direto. A pesquisa acontece quando a resposta depende de fatos de fora. Peça "uma resposta rápida" e ele usa o modo Rápido e diz o que uma passada mais funda acrescentaria.

**Quais modelos funcionam?**
Qualquer modelo que o seu agente rode e que consiga buscar e ler a web. O fluxo é só instrução em texto mais scripts da biblioteca padrão, nada específico de modelo.

**Meu agente não tem acesso à web.**
Mesmo assim ele define a pergunta, separa o que sabe do que precisaria conferir e marca o que não foi verificado. A resposta avisa isso logo no começo.

**Funciona em outros idiomas além do inglês?**
Sim. Ele responde no idioma em que você perguntou e busca em outros idiomas quando a geografia importa.

**Posso usar só os scripts?**
Pode. `citecheck.py`, `ledger.py` e `t42-run.sh` são independentes e cada um tem seu `--help`.

**Por que "42"?**
Porque uma resposta perfeita para uma pergunta desconhecida não vale nada. O logo é o próprio Deep Thought, curvado sob a cabeça pesada e inclinada, com a tela ainda mostrando a resposta famosa, e o trabalho inteiro da skill é a parte que a história pulou: a pergunta.

**Isso é oficial?**
Não. O thought42 é uma homenagem não oficial a *O Guia do Mochileiro das Galáxias*, de Douglas Adams, e não tem ligação com o espólio de Adams nem com qualquer detentor de direitos. A arte é original.

## Como contribuir

Issues e pull requests são bem-vindos, principalmente: notas de instalação para mais agentes, melhores rotas de fontes para áreas específicas e execuções reais para [`examples/`](examples/). Rode os testes antes de mandar um PR:

```bash
python3 -m unittest discover -s tests && bash tests/test_runner.sh
```

## Histórico de estrelas

<a href="https://star-history.com/#lomartins/thought42&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=lomartins/thought42&type=Date&theme=dark">
    <img alt="Star history chart" src="https://api.star-history.com/svg?repos=lomartins/thought42&type=Date">
  </picture>
</a>

Se o thought42 evitou que você recebesse uma resposta errada e cheia de confiança, **[deixe uma estrela](https://github.com/lomartins/thought42/stargazers)**. Isso ajuda outras pessoas a encontrar o projeto.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" height="40" alt="thought42">
  </picture><br>
  <sub>Licença MIT. Feito por <a href="https://github.com/lomartins">Luisa Martins</a>. Homenagem não oficial a Douglas Adams, sem ligação com o espólio dele nem com qualquer detentor de direitos.</sub>
</p>
