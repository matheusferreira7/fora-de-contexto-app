# Fora de Contexto: detalhes

O resumo do projeto está no [README](README.md).

App companheiro do jogo de tabuleiro **Fora de Contexto**, um jogo de impostor para **4 a 10 pessoas**.

Cada jogador usa o próprio celular. O app entrega as cartas secretas, controla a vez e o tempo, recolhe os votos e calcula os pontos. O tabuleiro, os pinos e as cartas de modo continuam físicos: cada carta tem um QR code que o app lê para escolher o modo.

**Onde rodar:** o site foi publicado para a apresentação do trabalho e não está mais no ar. Para testar, rode [no computador](#no-computador-em-rede-local).

<p>
  <img src="prints/readme/01-cadastro.jpg" width="150" alt="Cadastro com as 16 cores dos pinos">
  <img src="prints/readme/02-carta-inocente.jpg" width="150" alt="Carta de um inocente">
  <img src="prints/readme/03-carta-impostor.jpg" width="150" alt="Carta do impostor">
  <img src="prints/readme/04-evento-caotico.jpg" width="150" alt="Evento Caótico com a pergunta da rodada">
  <img src="prints/readme/05-votacao.jpg" width="150" alt="Debate e votação">
  <img src="prints/readme/06-resultado.jpg" width="150" alt="Resultado com os pontos">
</p>

Cadastro, carta do inocente, carta do impostor, Evento Caótico, votação e resultado.

---

## Sumário

1. [Como testar](#como-testar)
2. [O jogo](#o-jogo)
3. [Uma partida no app](#uma-partida-no-app)
4. [Arquitetura](#arquitetura)
5. [Segurança: quem vê o quê](#segurança-quem-vê-o-quê)
6. [Testes e qualidade](#testes-e-qualidade)
7. [Hospedagem](#hospedagem)
8. [Arquivos](#arquivos)
9. [Como o projeto evoluiu](#como-o-projeto-evoluiu)
10. [Limitações conhecidas e próximos passos](#limitações-conhecidas-e-próximos-passos)

---

## Como testar

### Uma partida de teste

1. Ligue o servidor [no computador](#no-computador-em-rede-local) e abra o endereço que o terminal mostra em **4 aparelhos** na mesma rede Wi-Fi. Para testar sozinho num computador, use 4 navegadores separados, por exemplo Chrome, uma janela anônima do Chrome, Safari e uma janela privada do Safari. Cada navegador conta como um jogador.
2. Em cada um, digite um nome, escolha a cor do pino e toque em **Entrar na sala**.
3. Na sala, toque em **🎲 Aleatório**, ou em **Começar partida** para votar o modo.
4. Votem o tema, joguem as rodadas (o **Pronto** passa a vez) e votem em quem é o impostor.

### No computador, em rede local

```bash
cd fora-de-contexto        # a pasta extraída do .zip
python3 server.py
```

- **Requisito:** Python 3.9 ou mais novo. O servidor usa só a biblioteca padrão.
- **QR code (opcional):** `pip3 install segno` faz aparecer o QR da sala na tela. Sem ele, o jogo funciona igual.
- **Jogadores:** abram o endereço que o terminal mostra (`http://<ip-do-computador>:8765/`), na mesma rede Wi-Fi. No próprio computador, `http://localhost:8765/`.
- **Mesa (opcional):** `http://localhost:8765/mesa`, uma tela grande para projetar.
- **Câmera:** o **📷 Ler carta** precisa de https, então só funciona em `localhost` ou com o app hospedado em https.

### Testes automáticos

```bash
python3 server.py --test     # termina com "testes ok"
```

---

## O jogo

Todos recebem o mesmo segredo, menos o impostor. Em cada rodada, cada um, na sua vez, dá uma pista sem entregar o segredo. No fim, todos votam em quem acham que é o impostor. Os pontos andam os pinos no tabuleiro, e **vence quem chegar primeiro à casa 15**.

### Os 4 modos

| Modo | Inocentes recebem | Impostor recebe | Na sua vez |
|---|---|---|---|
| **Mal Dito** | a mesma palavra | "Você é o impostor" e o tema | diz uma palavra relacionada |
| **Sem Pé nem Cabeça** | a mesma pergunta | **outra pergunta**, sem saber que é diferente | responde em voz alta |
| **Fora do Esboço** | a mesma palavra | "Você é o impostor" e o tema | faz um traço contínuo na lousa |
| **Evento Caótico** | palavras diferentes do mesmo subtema | uma palavra de **outro subtema**, sem saber | responde à pergunta da rodada como se fosse a sua palavra |

- **Dica do impostor:** no Mal Dito e no Fora do Esboço, se o impostor for quem começa a rodada, só ele recebe uma palavra relacionada ao segredo. Assim ele não fica sem ter o que dizer. Nos outros dois modos o impostor não sabe que é, então não há dica.
- **O modo não repete** duas partidas seguidas, e quem foi impostor não é sorteado de novo na partida seguinte.
- **Regra do líder:** quem está mais avançado no tabuleiro escolhe o próximo modo pela cor da casa. O app mostra o líder no topo da tela.

### Tamanho da mesa e tempos

| Jogadores | Impostores | Rodadas |
|---|---|---|
| 4 a 6 | 1 | 3 |
| 7 a 10 | 2 | 2 |

- **Vez de cada jogador:** 1 minuto. O **Pronto** passa antes; se o tempo acabar, a vez passa sozinha.
- **Debate e votação:** juntos, em 2 minutos. Fecha quando todos votam ou quando o tempo acaba.

### Pontuação

Cada um vota no celular, e ninguém vota em si mesmo. Com 2 impostores, cada um vota em até 2 pessoas.

| Situação | Pontos |
|---|---|
| Acertou um impostor | **+1** por impostor acertado |
| Errou ou não votou | 0 |
| Impostor que enganou a maioria | **+2** |
| Impostor descoberto pela maioria | 0 |
| Com 2 impostores: impostor que acertou o outro | **+1** (no máximo 3 no total) |

"Maioria" é mais da metade de quem não é impostor. Empate não conta como maioria.

---

## Uma partida no app

```
QR do tabuleiro → cadastro (nome + cor do pino) → sala (4 a 10)
  → modo: carta física (📷), 🎲 Aleatório ou votação → votação do tema
  → rodadas (1 min por jogador) → debate e votação (2 min) → resultado e pontos
  → próxima partida … até alguém chegar à casa 15 → histórico
```

- **Menu principal:** o QR impresso no tabuleiro abre o site. Lá ficam o cadastro, os **grupos salvos** (a turma entra tocando no próprio nome), o **histórico** de jogos e as regras dos **modos**.
- **Cores dos pinos:** as 16 cores são as dos pinos físicos do manual, para cada jogador achar o seu no tabuleiro.
- **Cartas físicas:** cada uma tem um QR que abre `/carta/MODO`. O jogador lê pelo **📷 Ler carta** do app (ou pela câmera do celular), e o modo é escolhido sem votação.
- **Carta escondida:** a palavra fica tapada e só aparece **enquanto o jogador segura o olho**, para ninguém ver de relance. Selos dizem o que pode ser falado em voz alta (o tema) e o que é segredo (a palavra).
- **Placar sempre à vista:** no topo de cada celular aparecem os pontos, a posição e o líder. O resultado mostra os pontos da partida e o total.
- **Sem a mesa:** qualquer jogador conduz o jogo pelo celular. A **mesa** (`/mesa`) é uma tela opcional para projetar, com os mesmos controles.
- **Quem cai não trava o jogo:** a vez passa sozinha, qualquer um pode encerrar a rodada ou fechar a votação, e uma sala parada se esvazia sozinha depois de 30 minutos.

---

## Arquitetura

```
  Celulares (navegador)                       Servidor (server.py)
 ┌─────────────────────┐   POST /api/<ação>  ┌─────────────────────────────────┐
 │ index.html          │ ──────────────────► │ ThreadingHTTPServer             │
 │ app.js  (as telas)  │                     │  G: o estado da sala, em memória │
 │ style.css           │ ◄────────────────── │  LOCK: uma ação de cada vez      │
 └─────────────────────┘   GET /api/estado   │  tick(): os tempos andam sozinhos│
     a cada 1,2 s          (só a sua carta)  │  visao(): o que cada um pode ver │
                                             └───────────────┬─────────────────┘
                                                  sala.json  │  arquivo.json
                                              (partida atual)   (grupos e histórico)
```

**Decisões técnicas:**

- **Python só com a biblioteca padrão.** Não há nada para instalar, e o servidor roda em qualquer notebook ou numa hospedagem de 512 MB.
- **Front-end sem framework e sem build.** São três arquivos (`index.html`, `app.js`, `style.css`); o `app.js` desenha todas as telas.
- **Consulta periódica em vez de WebSocket.** Cada celular pergunta o estado a cada 1,2 s. O estado é pequeno, o atraso não se nota num jogo de turnos, e funciona em qualquer rede.
- **O relógio é do servidor.** A cada pedido, `tick()` confere os prazos. Nenhum celular controla o tempo, e o jogo anda mesmo que ninguém toque em nada.
- **Uma visão por jogador.** `visao()` monta a resposta de cada celular com a carta dele e nada mais. Os segredos dos outros nunca saem do servidor.
- **Persistência em JSON, com escrita atômica.** Cada mudança grava num arquivo temporário e depois troca. Reiniciar o servidor não perde a partida nem o histórico.
- **Nomes internos fixos.** Os modos se chamam `PALAVRA`, `PERGUNTA`, `DESENHO` e `PERSONALIDADE` no código porque esses nomes estão impressos nos QRs das cartas. Só os nomes na tela seguem o manual.

**Números:** `server.py` tem cerca de 810 linhas de jogo e 430 de testes; `app.js`, 890; `style.css`, 480. O conteúdo tem 40 palavras do Mal Dito, 40 do Fora do Esboço, 40 perguntas do Sem Pé nem Cabeça, 200 palavras do Evento Caótico em 25 subtemas, 30 perguntas de rodada e 80 dicas.

---

## Segurança: quem vê o quê

- Cada celular recebe um **token secreto** (`secrets.token_urlsafe`) ao entrar, e só esse token recebe a carta dele.
- **A mesa nunca recebe palavras nem identidades**, porque fica à vista de todos.
- **A mesa pede senha** no site (`SENHA_MESA`, comparada com `secrets.compare_digest`). Rodando no notebook sem senha, só o próprio notebook pode ser a mesa.
- **Só os arquivos do jogo são servidos**, a partir de uma lista fixa. `server.py`, `sala.json` (que tem os tokens) e `arquivo.json` não saem pela rede.
- **Nomes digitados aparecem sempre como texto**, nunca como HTML, o que evita injeção de código na tela dos outros.
- **As ações são validadas no servidor:** o Pronto só vale para quem está na vez e leva o número da vez (um toque duplo não pula ninguém); ninguém vota em si mesmo nem em mais pessoas do que há impostores; a carta física só vale para quem entrou na sala, antes de o modo ser escolhido.
- Toda resposta vai com `Cache-Control: no-store`, e a página carrega `app.js?v=N`. Assim, depois de uma atualização, nenhum navegador fica com a versão velha.

---

## Testes e qualidade

- **`python3 server.py --test`** roda mais de 120 verificações. Elas cobrem a pontuação com 1 e 2 impostores, o que cada um pode ver, os tempos, a votação, mesas de 4 a 10 jogadores, os 4 modos, grupos salvos, histórico, cartas físicas, saída de jogadores e partidas salvas por versões antigas.
- **Partidas completas:** antes de cada versão, também foram jogadas partidas inteiras pela API, com 4 e 8 jogadores nos 4 modos, e as telas foram conferidas no tamanho de celular.
- **Revisão de código (18/11):** usando como roteiro os guias de revisão geral, de Python e de segurança do ECC ([github.com/affaan-m/ECC](https://github.com/affaan-m/ECC)). Passaram: injeção, XSS, exposição de arquivos, tokens, senha e acesso concorrente. Ficaram 3 pontos a corrigir, listados nas [limitações](#limitações-conhecidas-e-próximos-passos).

---

## Hospedagem

O jogo ficou na **Square Cloud**, plano Hobby, para a apresentação do trabalho. Hoje o site não está mais no ar. Esta parte registra como a hospedagem foi feita.

- **Por que um endereço fixo:** os QRs das cartas e do tabuleiro são impressos, então o endereço não pode mudar. Antes, foram avaliados o túnel da Cloudflare (grátis, mas com endereço novo a cada vez) e o Render (só no cartão).
- **Configuração:** o `squarecloud.app` manda rodar o `server.py` com 512 MB. A porta vem da variável `PORT`.
- **Variáveis de ambiente** no painel: `SENHA_MESA` (a senha da mesa) e `URL_PUBLICA` (o endereço usado no QR da sala).
- **Para atualizar:** gerar o `.zip` e enviar pelo painel da aplicação. O mesmo `.zip` serve para o deploy: o README e as imagens vão junto, mas o servidor só entrega os arquivos da lista de públicos.

  ```bash
  zip -qr fora-de-contexto.zip squarecloud.app server.py app.js index.html style.css jsQR.js \
    requirements.txt fonts licencas README.md DETALHES.md HISTORICO.md prints/readme -x '*.DS_Store'
  ```

- **Cartas físicas:** o QR de cada carta aponta para `https://fora-de-contexto.squareweb.app/carta/MODO`, com `MODO` igual a `PALAVRA`, `PERGUNTA`, `DESENHO` ou `PERSONALIDADE`. O QR do tabuleiro é só o endereço do site. Com o site fora do ar, a câmera do celular não abre esses endereços; na partida, use **🎲 Aleatório** ou a votação do modo.

---

## Arquivos

| Arquivo | O que é |
|---|---|
| `server.py` | servidor, regras do jogo, conteúdo (temas, palavras, perguntas, dicas) e testes (`--test`) |
| `app.js` | todas as telas, do celular e da mesa |
| `style.css` | o visual |
| `index.html` | página única; o `app.js` desenha as telas dentro dela |
| `fonts/` | as fontes Anton e IBM Plex Sans, locais, para funcionar sem internet |
| `jsQR.js` | leitor de QR (jsQR 1.4.0), carregado só quando o navegador não tem um próprio, como no iPhone |
| `requirements.txt` | `segno`, opcional, que desenha o QR da sala |
| `squarecloud.app` | configuração da hospedagem |
| `licencas/` | as licenças das fontes e do jsQR |
| `HISTORICO.md` | o registro detalhado de cada versão |
| `prints/readme/` | as imagens do README |

Quando o servidor roda, ele cria o `sala.json` (a partida atual) e o `arquivo.json` (grupos salvos e histórico).

---

## Como o projeto evoluiu

O app foi construído em ciclos curtos. Cada ciclo partiu de um documento ou de um retorno de uso, terminou com os testes atualizados e uma versão no ar. A versão atual é a 23 (o `?v=23` do `index.html`). O detalhe de cada ciclo está no [HISTORICO.md](HISTORICO.md).

| Data | De onde veio | O que mudou |
|---|---|---|
| 14/10 | primeira versão | um modo só ("Quem Sou Eu?"), conduzido por uma tela no notebook |
| 20/10 | PDF da ideia do jogo | os 4 modos, votação do modo e do tema, pontuação; corrigida a tela em branco no Safari |
| 28/10 | cartas com QR precisam de endereço fixo | site no ar na Square Cloud, senha da mesa e QR das cartas físicas |
| 03/11 | manual do jogo e anotações da aula | nomes dos modos do manual, 1 minuto por jogador, dica do impostor, 2 impostores a partir de 7, jogo sem a mesa, menu, grupos salvos, histórico e leitura da carta pela câmera |
| 04/11 | teste de uso real | corrigidos problemas como a sala que ficava presa, a carta lida por vários celulares e o impostor saindo no resultado |
| 11/11 | dia da apresentação | o teste no site achou e corrigiu um bug: o primeiro jogador numa sala vazia havia dias era expulso |
| 17/11 | retorno do grupo e manual atualizado | pontuação única para todos os modos, carta escondida no olho, tabuleiro de 15 casas, placar no topo, modo que não repete |
| 17/11 | manual revisado (v5) | as 16 cores dos pinos, debate de 2 minutos, pergunta da rodada no Evento Caótico e impostor que não sabe no Sem Pé nem Cabeça |

---

## Limitações conhecidas e próximos passos

- **Uma sala por site:** dois grupos não jogam ao mesmo tempo no mesmo endereço.
- **Remover alguém só na sala de espera.** No meio da partida, quem sai é pulado pelo tempo, e pode sair pelo próprio celular na tela de resultado.
- **Quem troca de navegador no meio da partida** só volta na próxima. Fechar e reabrir a página no mesmo navegador funciona.
- **Conteúdo a revisar:** parte das palavras, perguntas e dicas foi escrita para o app e ainda precisa da revisão do grupo.
- **Da revisão de código de 18/11, três correções pequenas pendentes:**
  1. Limitar o tamanho dos pedidos ao servidor. Hoje um pedido gigante, feito de propósito, poderia ocupar a memória.
  2. Ao carregar um grupo salvo, conferir se a cor já está em uso. Hoje dois jogadores podem ficar com a mesma cor.
  3. Desligar a câmera se o jogador cancelar a leitura da carta enquanto ela ainda está abrindo.
- **📷 Ler carta** foi testado num iPhone; falta testar em mais aparelhos Android.
