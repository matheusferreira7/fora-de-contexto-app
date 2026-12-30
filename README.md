# Fora de Contexto

Webapp que funciona junto com um **jogo de tabuleiro de impostor**, para 4 a 10 pessoas. O tabuleiro, os pinos e as cartas ficam na mesa. O celular de cada jogador guarda o segredo, marca a vez e o tempo, recolhe os votos e calcula os pontos.

**Tecnologias:** Python (só a biblioteca padrão), JavaScript, HTML e CSS, sem framework.

<p>
  <img src="prints/readme/01-cadastro.jpg" width="150" alt="Cadastro com as 16 cores dos pinos">
  <img src="prints/readme/02-carta-inocente.jpg" width="150" alt="Carta de um inocente">
  <img src="prints/readme/03-carta-impostor.jpg" width="150" alt="Carta do impostor">
  <img src="prints/readme/04-evento-caotico.jpg" width="150" alt="Evento Caótico com a pergunta da rodada">
  <img src="prints/readme/05-votacao.jpg" width="150" alt="Debate e votação">
  <img src="prints/readme/06-resultado.jpg" width="150" alt="Resultado com os pontos">
</p>

## Sobre o projeto

O Fora de Contexto foi o trabalho final da matéria de **métodos ágeis e desenvolvimento de software**. O desafio era criar, em grupo, um jogo de tabuleiro que funcionasse ao mesmo tempo com um app. Nós escolhemos fazer um webapp: ele abre no navegador, e ninguém precisa instalar nada.

**Meu papel:** fiquei responsável por construir o app, pela minha experiência com programação e com IA. Escolhi Python para o servidor porque é uma linguagem que domino.

**Uso de IA:** desenvolvi o app com o auxílio do Claude, da Anthropic. A construção e a escolha da linguagem foram minhas.

**Como evoluiu:** o app cresceu em ciclos curtos, de setembro a novembro de 2026. As versões vieram das mudanças no manual, do retorno do grupo e de testes de uso. O [histórico](HISTORICO.md) mostra o que mudou a partir de outubro.

## Como funciona uma partida

1. **Entrar:** cada pessoa lê o QR code do tabuleiro, digita o nome e escolhe a cor do seu pino.
2. **Modo e tema:** o QR code de uma carta física define o modo, e o grupo vota o tema. Também dá para sortear ou votar o modo.
3. **Carta secreta:** a palavra só aparece enquanto o jogador segura o olho na tela.
4. **Rodadas:** o app sorteia quem começa, e cada um tem 1 minuto por vez.
5. **Debate e votação:** o grupo tem 2 minutos para descobrir quem está fora de contexto.
6. **Resultado:** os pontos viram casas no tabuleiro. Vence quem chegar primeiro à casa 15.

### Os 4 modos

| Modo | O que os inocentes recebem | O que o impostor recebe | Na sua vez |
|---|---|---|---|
| 🟡 **Mal Dito** | a mesma palavra | só o tema | dizer uma palavra relacionada |
| 🔵 **Sem Pé nem Cabeça** | a mesma pergunta | outra pergunta, sem saber | responder em voz alta |
| 🟣 **Evento Caótico** | palavras diferentes do mesmo subtema | uma palavra de outro subtema, sem saber | responder à pergunta da rodada como se fosse a sua palavra |
| 🔴 **Fora do Esboço** | a mesma palavra | só o tema | fazer um traço contínuo na lousa |

Com 4 a 6 pessoas, há 1 impostor e 3 rodadas. Com 7 a 10, são 2 impostores e 2 rodadas. A pontuação completa está em [DETALHES.md](DETALHES.md#pontuação).

## Como foi construído

```mermaid
flowchart LR
    A["Celulares<br/>JavaScript, HTML e CSS"] -->|"ação do jogador"| B["Servidor em Python<br/>regras, vez, tempo e votos"]
    B -->|"só a carta daquele jogador"| A
    B --> C[("Arquivos JSON<br/>partida, grupos e histórico")]
```

- **Cada celular só recebe a própria carta.** Ao entrar, o jogador ganha um código secreto (token), e o servidor monta uma resposta diferente para cada um. Durante as rodadas, os segredos dos outros não saem do servidor.
- **As regras ficam no servidor.** Ele confere a vez, os votos e o tempo. Um celular não consegue passar na frente nem votar em si mesmo.
- **Uma ação de cada vez.** Uma trava (`LOCK`) evita que dois celulares alterem a partida ao mesmo tempo.
- **Consulta a cada 1,2 s em vez de WebSocket.** É mais simples, e o atraso quase não se nota num jogo de turnos.
- **A partida sobrevive a uma reinicialização.** O servidor grava num arquivo temporário e só depois troca pelo definitivo.

## Como rodar

Você precisa do Python 3.9 ou mais novo. Não há nada obrigatório para instalar.

```bash
python3 server.py            # no Windows: python server.py
```

- **No computador:** abra `http://localhost:8765/`.
- **Nos celulares:** na mesma rede Wi-Fi, abra o endereço que aparece no terminal.
- **Para testar sozinho:** use 4 navegadores ou perfis separados. Cada um conta como um jogador.
- **Sem o tabuleiro:** toque em **🎲 Aleatório** ou vote o modo na tela. A leitura das cartas pela câmera só funciona com https ou em `localhost`.
- **QR code da sala (opcional):** instale com `pip install segno`.

### Testes

```bash
python3 server.py --test     # termina com "testes ok"
```

São mais de 120 verificações: pontuação, tempos, votação, mesas de 4 a 10 jogadores e o que cada um pode ver.

## Limitações e próximos passos

- Só existe uma sala por servidor: dois grupos não jogam ao mesmo tempo.
- Falta limitar o tamanho dos pedidos que o servidor aceita.
- Falta conferir cores repetidas ao carregar um grupo salvo.
- Falta desligar a câmera quando a leitura da carta é cancelada enquanto ela ainda está abrindo.

## Mais detalhes

- [DETALHES.md](DETALHES.md): regras completas, arquitetura, segurança e hospedagem.
- [HISTORICO.md](HISTORICO.md): as mudanças de cada versão, a partir de outubro.

## Créditos

- **Jogo de tabuleiro e manual:** criados em grupo, para o trabalho final da matéria.
- **Leitor de QR code:** [jsQR](https://github.com/cozmo/jsQR).
- **Fontes:** [Anton](https://fonts.google.com/specimen/Anton) e [IBM Plex Sans](https://fonts.google.com/specimen/IBM+Plex+Sans).

As licenças do leitor e das fontes estão na pasta [licencas](licencas).
