<p align="center"><a href="README.md">English</a> | <b>Português (Brasil)</b></p>

# Exemplo: "What are the best skills to learn for the coming years with AI?"

Uma execução real e sem edição do thought42. Nada aqui foi escrito ou ajeitado à mão, exceto este README.

| | |
|---|---|
| Pergunta | `What are the best skills to learn for the coming years with AI?` (enviada em inglês) |
| Agente | Hermes, sessão de uma tacada, skill instalada como skill de usuário comum |
| Modelo | `claude-sonnet-5-5` |
| Data | 2026-12-03 |
| Tempo total | cerca de 4,5 minutos |
| Modo escolhido pelo agente | Padrão |
| Subperguntas | 7 (4 respondidas, 2 parciais, 1 sem resposta: dados específicos do Brasil) |
| Fontes lidas e citadas | 22 (nota A: 15, B: 6, C: 1) de 16 sites |
| `citecheck.py` | `OK claims=37 cited=27 marker_only=10 uncited=0 sources_cited=22/22 domains=16` |

**Por que a resposta está em português.** O agente que rodou pertence a uma usuária brasileira, e o perfil dele manda responder em português do Brasil. A skill responde no idioma de quem pergunta, então foi o que ele fez. O enquadramento e as notas estão em inglês porque o agente os escreveu para si mesmo.

## Arquivos

| Arquivo | O que é |
|---|---|
| [`question.md`](question.md) | O enquadramento: pergunta feita e pergunta real, como seria uma boa resposta, suposições, modo, subperguntas com status |
| [`notes.md`](notes.md) | Um achado por linha, com id da fonte, nota e tipo |
| [`sources.jsonl`](sources.jsonl) | O registro de fontes gerado pelo `ledger.py`: URL, título, nota, tipo, trecho curto, observação |
| [`answer.md`](answer.md) | A resposta que a usuária recebeu, com citação por frase e o bloco de Fontes |
| [`citecheck.txt`](citecheck.txt) | Saída do `citecheck.py answer.md --min-sources 20 --min-domains 10` |

## A resposta

O [`answer.md`](answer.md) original já está em português do Brasil, então não precisa de tradução. Leia direto nele. Os números entre colchetes apontam para o bloco de Fontes no fim do arquivo.

## O que olhar

- **O enquadramento** transformou "melhores habilidades" em "onde colocar um tempo limitado de estudo para que renda e empregabilidade se sustentem até cerca de 2030", e disse isso antes de buscar.
- **A passada contrária** trouxe fontes que defendem que o impacto no trabalho é pequeno, e a resposta explica por que a lista continua de pé mesmo nessa visão.
- **A lacuna assumida:** uma subpergunta ficou sem resposta, e a resposta diz isso em vez de preencher o buraco.
