# Histórico de mudanças

O registro detalhado de cada versão, do mais novo para o mais antigo. O resumo está no [DETALHES](DETALHES.md#como-o-projeto-evoluiu).

## O que mudou (17/11/2026, manual v5: regras)

Três regras do manual v5 que o app ainda não seguia:

- **Debate e votação em 2 minutos** (era 1min30).
- **Evento Caótico:** volta a **pergunta da rodada**, igual para todos e lida em voz alta. Cada um responde **como se fosse a sua palavra**. Com 2 impostores, **cada um recebe um subtema diferente**. As perguntas são as 30 de antes (10 por rodada).
- **Sem Pé nem Cabeça:** o impostor recebe outra pergunta **sem saber que é diferente**. A tela dele é igual à dos inocentes, e por isso ele não recebe mais a dica (ela entregaria que é o impostor). As 40 dicas das perguntas saíram.
- Prints em `prints/manual-v5/`.

## O que mudou (17/11/2026, manual v5: pinos)

O manual revisado (`Manual_Fora_de_Contexto_Revisado_v5.pdf`) mostra os **16 pinos** do jogo. No cadastro, o jogador agora escolhe exatamente essas cores, medidas na foto dos pinos (pág. 2), na mesma ordem:

Vermelho `#d34448`, Laranja `#ff872b`, Amarelo `#fffc5c`, Verde-claro `#7eea45`, Verde-escuro `#006b35`, Azul-claro `#00aefe`, Azul `#0068de`, Lilás `#9e85d1`, Roxo `#6a49a9`, Rosa `#ffb0b0`, Rosa-claro `#fbf2f6`, Marrom `#663424`, Bege `#c4b498`, Branco `#fefefe`, Cinza `#a2a9b3`, Preto `#0b1727`.

- Ao tocar numa cor, aparece **"Seu pino: Rosa-claro"**, porque branco e rosa-claro quase não se distinguem na tela.
- As bolinhas têm um contorno claro, para o preto, o marrom e o roxo aparecerem no fundo escuro.
- Grupos salvos antes desta versão continuam com as cores antigas; para usar os pinos novos, cadastrem o grupo de novo.
- Prints em `prints/pinos-manual-v5/`.

## O que mudou (17/11/2026, manual novo)

O grupo mandou o manual atualizado (`Manual_Fora_de_Contexto_Regras_Atualizadas.pdf`) e uma lista de ajustes.

### Do manual novo
- **Tabuleiro de 15 casas:** vence quem chega primeiro à casa 15 (antes, 30).
- **Debate de 1 minuto e 30 segundos** (antes, 2 min).
- **Fora do Esboço:** cada jogador faz um traço contínuo, com **até 1 minuto na sua vez**, e toca em Pronto. Tem 3 rodadas (4 a 6 jogadores) ou 2 (7 a 10), como os outros modos. Antes era um cronômetro único de 3 ou 5 min.
- **Evento Caótico:** na sua vez, cada um **dá uma pista sobre a sua palavra**. As perguntas desse modo saíram.
- **Regra do líder:** o app mostra quem está na frente; ele escolhe o próximo modo pela cor da casa do tabuleiro.

### Da lista de ajustes
- **Cores das cartas** nas caixas de modo (votação do modo, Modos de jogo e a mesa), com os tons medidos no manual.
- **Pontuação no topo** de cada celular durante o jogo: "Você: 3/15 · 2º lugar · Líder: Ana (5)".
- **O mesmo modo não repete** duas partidas seguidas (votação, Aleatório e carta).
- **Olho de segurar:** a palavra, o subtema, a pergunta secreta e a dica começam tapados ("• • • • •") e só aparecem **enquanto o dedo segura o olho**. Soltou, tapa de novo.
- O que pode ser dito: só o tema tem **🔊 Pode falar**; a palavra, o subtema e as perguntas são **🤫 segredo** (o selo "Leia em voz alta" saiu junto com a pergunta do Evento Caótico).

---

## O que mudou (17/11/2026)

Mudanças pedidas depois da apresentação.

### Evento Caótico em ordem
- Antes, todos respondiam ao mesmo tempo. Agora o app decide quem responde, como nos outros modos: 1 minuto por jogador, e **Pronto** passa a vez.
- Quem está na vez **lê a pergunta em voz alta** e responde no papel da sua palavra.

### Rodadas
- Mal Dito, Sem Pé nem Cabeça e Evento Caótico: **3 rodadas** com 4 a 6 jogadores e **2** com 7 a 10. O Fora do Esboço continua com o tempo de desenho separado.
- O Sem Pé nem Cabeça ganhou **3 perguntas novas por tema**, com dica, porque 3 rodadas pedem 3 perguntas para os inocentes e outras 3 para os impostores. Elas precisam de revisão.

### Pontuação igual em todos os modos
- Quem acerta o impostor ganha **1**. O impostor que engana a maioria ganha **2**. Com 2 impostores, o impostor que acerta o outro ganha mais **1** (até **3**).
- Saiu a regra antiga do Evento Caótico, que dava 2 pontos para quem votava junto com o grupo.

### Cartão da palavra (acessibilidade)
- **Tema grande** no topo do cartão, com o selo **🔊 Pode falar**. No celular, o tema saiu do cabeçalho pequeno.
- **Subtema** do Evento Caótico também grande, com **🤫 Não diga em voz alta**.
- A **palavra-chave**, a pergunta secreta e o "Impostor" têm o selo **🤫 Não diga em voz alta**. A pergunta do impostor no Sem Pé nem Cabeça tem **🤫 Não leia, só responda**, e a pergunta do Evento Caótico tem **🔊 Leia em voz alta**.
- **Olho de esconder**, como em aplicativo de banco: aberto com a palavra à mostra, riscado com ela tapada. Tapa a palavra, o subtema, a pergunta secreta e a dica com "• • • • •". O tema continua visível. Vale até tocar de novo, inclusive na votação.

---

## O que mudou (03/11/2026)

O app passou a seguir o **manual do jogo** (o PDF do Canva) e a lista de ajustes combinada depois dele.

### Nomes dos modos (do manual)
- Palavra virou **Mal Dito**, Pergunta virou **Sem Pé nem Cabeça**, Desenho virou **Fora do Esboço** e Personalidade virou **Evento Caótico**.
- Os nomes internos e os endereços dos QRs (`/carta/PALAVRA`…) **não mudaram**, então as cartas impressas continuam valendo.
- As descrições e instruções de cada modo foram reescritas pelo manual. Por exemplo, no Sem Pé nem Cabeça a resposta agora é **em voz alta**, e não mais na lousinha.

### A vez de cada um
- A cada rodada, **o app sorteia quem começa**, e a vez segue em roda.
- **1 minuto por jogador**, com o botão **Pronto** no celular de quem está na vez (e na mesa). Quando o tempo acaba, a vez passa sozinha. Depois do último, a próxima rodada começa sozinha.
- **Dica para o impostor que começa:** uma palavra relacionada ao segredo, por exemplo Pinguim → "gelo". As dicas estão em `DICAS`, no `server.py`, e foram escritas para o app. Elas precisam de revisão.
- **Fora do Esboço:** turnos sequenciais sob um **cronômetro global** (3 ou 5 min), com o botão **Passar a vez**, sem 1 min por pessoa.
- Antes, os rounds eram avançados pela mesa e os timers só informavam.

### Debate e votação juntos
- O debate e a votação viraram uma etapa só, de **2 minutos**, que fecha quando todos votam. Sumiram a tela de debate separada e o botão "Abrir votação".
- Antes, o debate durava 2 ou 4 minutos, e a votação vinha depois.

### Votação com 2 impostores
- Antes, cada um votava em 1 pessoa, mesmo com 2 impostores. Agora vota em **até 2 pessoas**, como diz o manual: marca no celular, que mostra "Escolha até 2 pessoas (1 de 2)", e toca em **Confirmar voto**. Tocar num nome marcado desmarca, e marcar um terceiro troca o mais antigo.
- **Pontuação:** +1 por impostor acertado, até +2.
- **O impostor que acertar o outro impostor ganha +1.**
- Com 1 impostor, nada muda: um toque já vota.

### Tamanho da mesa
- Agora são **de 4 a 10 jogadores**, e antes não havia máximo.
- Há **2 impostores a partir de 7 jogadores**. Antes eram a partir de 6.
- **Mal Dito e Sem Pé nem Cabeça:** 2 rodadas com 4 a 6 jogadores e 1 rodada com 7 a 10. Antes eram sempre 3.
- **Fora do Esboço:** 3 min com 4 a 6 jogadores e 5 min com 7 a 10. Antes eram 2 min.
- **Evento Caótico:** os inocentes ficam num **único subtema**, cada um com uma palavra diferente, e cada impostor vem de um subtema **isolado**, diferente do dos inocentes e do outro impostor. Antes, de 5 jogadores em diante, os inocentes eram divididos em 2 grupos.
  - Cada subtema passou a ter **8 palavras**, porque com 10 jogadores há 8 inocentes e ninguém pode repetir.

### Jogar sem a mesa
- **O jogo roda só com os celulares.** Tudo o que só a mesa fazia, qualquer jogador da sala pode fazer: começar, fechar votação, encerrar a rodada, próxima partida, revanche e remover quem sumiu.
- **Saiu a "quantidade de jogadores".** A sala aceita de 4 a 10, e começa quando alguém aperta Começar.
- **Carta lida no lobby, com todos na sala, já começa a partida.**
- O debate com votação **fecha sozinho quando os 2 minutos acabam**.
- A mesa continua existindo, como tela opcional para projetar.

### Menu Principal, grupos salvos e histórico (do manual)
- **Menu Principal:** o QR do tabuleiro abre o endereço principal. Nele ficam o cadastro, "Carregar um grupo salvo", o **Histórico** e os **Modos de jogo**.
- **Grupo salvo:** salva os nomes e as cores da turma. Ao carregar, os nomes viram vagas e cada celular toca no seu nome.
- **Histórico:** guarda cada jogo, com data, grupo, vencedor, placar e partidas. O jogo entra quando alguém chega a 30, ou como "interrompido" quando a sala recomeça ou é esvaziada no meio.
- Tudo isso fica em `arquivo.json`, que "Esvaziar mesa" não apaga.

### Anotações da aula
- **📷 Ler carta:** lê o QR da carta pela câmera, dentro do app. **🎲 Aleatório:** sorteia o modo.
- **Sair da sala**, no celular.
- **Sem Pé nem Cabeça:** os impostores recebem **outra pergunta**, a mesma para os dois, em cada rodada. O resultado mostra as duas perguntas.
- **Evento Caótico:** todos respondem ao mesmo tempo, com **Pronto**. Quando todos apertam, o jogo pula para a próxima rodada (1 min por rodada). Os 2 impostores ficam no **mesmo** subtema, com palavras diferentes, e só existem 2 subtemas na partida.

### Problemas achados na validação (e corrigidos)
- **Sala presa:** se todos saíssem, ou se a partida ficasse parada, ninguém mais conseguia entrar. Agora há o **Recomeçar a sala**, e a sala se esvazia sozinha depois de 30 min.
- **Carta lida por vários celulares:** a carta sobrava nos outros celulares e pulava a escolha do modo na partida seguinte.
- **Impostor saindo no resultado:** a tela de resultado quebrava para todos, e o nome sumia.
- **Dois celulares no mesmo nome do grupo:** o segundo virava um jogador novo, com nome de cor. Agora aparece "esse nome já foi escolhido".
- **Menos de 4 depois de alguém sair:** o jogo seguia com 3. Agora volta para a sala.
- **Partida salva numa versão anterior:** no meio de uma rodada do Sem Pé nem Cabeça, ela travava o servidor. Agora a partida volta à escolha do modo, com o placar.
- **Menu Principal parado:** não se atualizava sozinho. Agora mostra as vagas do grupo e a situação da sala, sem apagar o nome que está sendo digitado nem fechar o teclado.
- **Câmera no Android:** quando o leitor do navegador não acha o QR, o jsQR tenta também.
- **O nome do grupo** agora aparece no resultado, na hora de salvar.

### Compatibilidade
- Uma partida salva no meio de uma rodada, numa versão anterior, volta à escolha do modo, com jogadores e placar.

### Testes novos
- A vez: quem pode apertar Pronto, o toque duplo, o minuto que passa sozinho e a próxima rodada depois do último.
- A dica: só o impostor que começa recebe, e toda palavra e pergunta tem dica.
- O desenho: a vez gira, e o cronômetro global abre o debate.
- O debate e a votação: 2 min, e o tempo só informa.
- Os tamanhos de 5 a 10: impostores, rodadas, tempo do desenho, subtemas isolados, palavras sem repetir e o máximo de 10.
- Até 2 votos, e o ponto do impostor que acerta o outro.
- Sem mesa: começar com 4, remover, Sair (e não no meio da partida), a carta e o Aleatório no lobby, e a votação que fecha no fim do tempo.
- Grupo salvo: vagas, tocar no nome, sem duplicar. Histórico: entra uma vez só e fica no `arquivo.json`.
- Sem Pé nem Cabeça: os impostores com outra pergunta, a mesma para os dois. Evento Caótico: Pronto de todos.

---

## O que mudou (28/10/2026)

### No ar, na Square Cloud
- O jogo foi publicado em **https://fora-de-contexto.squareweb.app**, no plano Hobby, pago no Pix.
- Antes disso, foram avaliados o túnel da Cloudflare, de graça e com endereço que muda a cada vez, e o Render Starter, a US$ 7/mês e só no cartão. Nenhuma das opções baratas tem servidor no Brasil e aceita Pix ao mesmo tempo.
- O servidor passou a ler `PORT`, `SENHA_MESA` e `URL_PUBLICA` do ambiente.
- Foi criado o `squarecloud.app`, a configuração da Square Cloud.

### Senha da mesa
- Na nuvem, a mesa não pode ser reconhecida pelo `localhost`, então ela passou a pedir uma senha (`SENHA_MESA`).
- A tela de senha avisa "Senha errada. Tente de novo." quando a senha não confere.
- **Correção:** o campo de senha não deixava digitar. O atalho da tecla Enter cancelava as outras teclas.

### QR das cartas físicas
- Cada carta tem um QR que abre `/carta/MODO` no celular de quem lê. O celular guarda a carta, e ela escolhe o modo assim que a mesa abre a escolha do jogo, pulando essa votação.
- **A carta escolhe só o modo.** O tema continua sendo votado nos celulares, e não existe carta "surpresa".
- O QR precisa de endereço fixo (por isso a Square Cloud), e quem lê é o celular do jogador.
- `python3 server.py --cartas URL` gera a folha `cartas.html`. Os 4 QRs também estão no `qr-cartas.zip`, em PNG e SVG.
- Os QRs antigos de `qr-provisorio/` tinham só um texto de teste e não são usados.

### Modo online de graça (túnel)
- `python3 server.py --online` liga o túnel da Cloudflare e coloca o endereço público no QR da mesa. Pelo túnel, a mesa continua só no notebook.

### Outros
- O `index.html` passou a carregar `/app.js` e `/style.css` com caminho absoluto. Sem isso, a página `/carta/...` abria em branco.
- **Testes novos:** a carta escolhe o modo e abre a votação do tema; ela não vale fora da escolha do jogo nem para quem não entrou; outra carta não troca o modo depois de escolhido; e um QR inválido é ignorado.

---

## O que mudou (20/10/2026)

O ponto de partida foi a versão de 14/10, que tinha só as regras do "Quem Sou Eu?", com o jogo inteiro sendo um modo só.

### 4 modos de jogo (do PDF)
- Foram criados os modos **Palavra**, **Pergunta** e **Desenho**, cada um com 5 temas e conteúdo próprio. O impostor recebe só o tema e "Você é o impostor!".
- O antigo jogo inteiro virou o modo **Personalidade (evento caótico)**.
- Desenho tem **1 round**; os outros têm 3.
- A **pontuação do PDF** vale para Palavra, Pergunta e Desenho, e o Personalidade mantém a do manual.
- O resultado revela a palavra ou as perguntas, e o histórico registra o modo de cada partida.

### Votação de jogo e tema
- Os celulares votam primeiro no jogo e depois no tema. Ganha o mais votado, e empate é sorteado.
- A mesa mostra quem já votou, sem dizer em quê, e pode fechar a votação antes.

### Pedidos da lista do App Companion
- **Subtema** do Personalidade aparece junto com a identidade de cada um.
- **Tema geral** aparece em todas as telas: carta, lembrete do debate e da votação, resultado.
- **Mínimo de 4 jogadores e nenhum máximo.** Até 5 há 1 impostor, e acima de 5 há **2 impostores**. Cada pessoa vota em 1, e cada impostor é pontuado separadamente.
- **Debate:** 2 min até 5 jogadores e 4 min acima disso.
- **Cor do peão sorteada** para quem não escolhe.

### Mesa
- Botões **Recomeçar com os mesmos jogadores** e **Esvaziar mesa** em todas as telas.

### Correções
- **A mesa ficava em branco no Safari.** O navegador usava o `app.js` antigo guardado em cache. Agora toda resposta vai com `no-store`, e a página carrega `app.js?v=N`.
- No celular, "PERSONALIDADE" não cabia no cartão de escolha, e agora o título diminui em telas estreitas.
- Uma partida salva por uma versão anterior (com 1 impostor e sem modos) continua abrindo.

### Testes
- `python3 server.py --test` cobre os pontos abaixo, entre outros:
  - as duas pontuações, com 1 e com 2 impostores;
  - a votação de jogo e tema, incluindo toque duplo e opção inválida;
  - o que cada um pode ver (mesa, impostor, quem está de fora);
  - grupos de 4 a 10 jogadores;
  - timer do debate, cores sorteadas e o recomeço pela mesa;
  - partida salva de versão antiga.
