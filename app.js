/* Fora de Contexto — app da mesa e dos jogadores (modos Mal Dito, Sem Pé nem Cabeça, Fora do Esboço
 * e Evento Caótico; no código, PALAVRA, PERGUNTA, DESENHO e PERSONALIDADE).
 *
 * A mesma página tem dois modos:
 *  - MESA (/mesa, só no notebook que roda o servidor): mostra o QR, conduz a partida e
 *    fica à vista de todos — por isso nunca recebe as identidades.
 *  - JOGADOR (/, no celular): ao entrar, o servidor (server.py) dá a este celular um token
 *    secreto e, com ele, manda só a carta deste jogador. Em Palavra, Pergunta e Desenho o
 *    impostor recebe só o tema; no Evento Caótico ninguém sabe quem é o impostor, nem ele.
 *
 * Fluxo das telas: entrar → lobby → modo → tema → rodadas (a vez de cada um) → debate e votação → resultado → (fim)
 */

/* =========================================================
   1. Estado local
   ========================================================= */

const MESA = location.pathname === "/mesa";     // o notebook: conduz o jogo, não joga

let TOKEN = MESA ? null : localStorage.getItem("fdc_token");  // minha senha na sala; sobrevive a recarregar
let ME = null;                                   // meu id na sala; vem do servidor junto com o estado

let E = null;        // último estado recebido do servidor
let versaoVista = -1; // versão já desenhada, para não redesenhar à toa
let QR = null;       // o SVG do QR, buscado uma vez só (a mesa redesenha a cada jogador que entra)
let fimDoTempo = null; // quando o cronômetro da fase acaba, no relógio deste aparelho
let suspeitos = [];    // com 2 impostores: quem eu já marquei na votação, antes de confirmar
let segurando = false; // o dedo no olho: a palavra aparece só enquanto segura
const rascunho = { nome: "", cor: null, erro: "" };   // o cadastro sobrevive quando a tela se redesenha
let MENU = null;       // "historico" ou "modos": telas do Menu Principal, por cima do jogo

// Carta física: o QR abre /carta/MODO. Guardo e volto para "/". Lida por quem já está na sala, com
// todos cadastrados, a partida já começa; senão, a carta vale quando a escolha do jogo abrir.
if (location.pathname.startsWith("/carta/")) {
  guardarCarta(decodeURIComponent(location.pathname.split("/")[2]), TOKEN !== null);
  history.replaceState(null, "", "/");
}
function guardarCarta(modo, agora) {
  localStorage.setItem("fdc_carta", JSON.stringify({ modo, agora, em: Date.now() }));
}
/** A carta guardada vale por 10 minutos: não pode sobrar de ontem e decidir a partida de hoje. */
function cartaLida() {
  const carta = JSON.parse(localStorage.getItem("fdc_carta") || "null");
  if (carta && Date.now() - carta.em > 10 * 60 * 1000) {
    localStorage.removeItem("fdc_carta");
    return null;
  }
  return carta;
}

const app = document.getElementById("app");
document.body.classList.toggle("mesa", MESA);

const eu = () => E.jogadores.find(j => j.id === ME);
const nomeDe = id => (E.jogadores.find(j => j.id === id) || {}).nome;
/** Dá para começar: 4 ou mais na sala, e ninguém de um grupo salvo ainda sem dono. */
const podeComecar = () => E.jogadores.length >= E.min_jogadores && !E.jogadores.some(j => j.reservado);

/** Carta lida pela câmera do app (ou o botão Aleatório): na sala, já vale; fora dela, fica guardada. */
function usarCarta(modo) {
  if (ME !== null && E && (E.fase === "modo" || (E.fase === "lobby" && podeComecar()))) return mandarCarta(modo);
  guardarCarta(modo, false);
  render();
}

/** Manda a carta; se o modo foi o da última partida, o servidor recusa e o aviso aparece embaixo do botão. */
let avisoCarta = "";
const mandarCarta = modo => api("carta", { modo }).then(r => { avisoCarta = r.erro || ""; render(); });

function esquecerJogador() {
  localStorage.removeItem("fdc_token");
  TOKEN = ME = null;
}

/* =========================================================
   2. Atalhos de DOM
   ========================================================= */

function el(tag, props = {}, ...filhos) {
  const n = Object.assign(document.createElement(tag), props);
  filhos.flat().forEach(f => n.append(f));
  return n;
}

function bolinha(cor) {
  const d = el("div", { className: "dot" });
  d.style.background = cor;
  return d;
}

/** Uma linha "bolinha + nome + o que vier depois", usada no lobby, no resultado e no fim. */
function linhaJogador(jogador, texto, ...direita) {
  return el("div", { className: "box" },
    el("div", { className: "row" },
      bolinha(jogador.cor),
      el("span", { className: "cresce", textContent: texto }),
      direita));
}

const textoDim = (texto, className = "dim") => el("p", { className, textContent: texto });

const pts = n => n === 1 ? "1 pt" : `${n} pts`;

/** O botão que avança o jogo: qualquer celular da sala aperta (a mesa é opcional). */
const rodape = (botao, rota) => el("button", { textContent: botao, onclick: () => api(rota) });

/** Cronômetro da fase: a vez do jogador (passa sozinho), o desenho (global) ou o debate (só informa). */
const cronometro = () => E.restam === undefined ? "" : el("div", { className: "timer" });

function atualizarCronometros() {
  const s = fimDoTempo === null ? 0 : Math.max(0, Math.round((fimDoTempo - Date.now()) / 1000));
  document.querySelectorAll(".timer").forEach(t => {
    t.textContent = s ? `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}` : "Tempo esgotado";
    t.classList.toggle("acabou", !s);
  });
}
setInterval(atualizarCronometros, 250);

/* =========================================================
   3. Conversa com o servidor
   ========================================================= */

/** Cabeçalho que diz ao servidor quem está perguntando. */
const quemSou = () => (MESA ? { "X-Mesa": "1", "X-Senha": localStorage.getItem("fdc_senha_mesa") || "" }
  : TOKEN === null ? {} : { "X-Token": TOKEN });

/** Envia uma ação e já aplica o estado que voltou. */
function api(rota, dados) {
  return fetch("/api/" + rota, { method: "POST", headers: quemSou(), body: JSON.stringify(dados || {}) })
    .then(r => r.json())
    .then(estado => {
      if (estado.token) {         // acabei de entrar: guardo a senha da minha vaga
        TOKEN = estado.token;
        localStorage.setItem("fdc_token", TOKEN);
      }
      aplicar(estado, true);
      return estado;
    });
}

function aplicar(estado, forcar) {
  E = estado;
  ME = E.eu;
  fimDoTempo = E.restam === undefined ? null : Date.now() + E.restam * 1000;
  if (TOKEN !== null && ME === null) {
    esquecerJogador();          // a mesa me removeu ou esvaziou a sala: minha vaga não existe mais
  }
  // a cor do meu peão marca a borda da tela: cada um sabe que o celular é o seu
  document.body.style.setProperty("--eu", (ME !== null && eu() || {}).cor || "transparent");
  const carta = cartaLida();
  if (carta && ME !== null && (E.fase === "modo" || (carta.agora && E.fase === "lobby" && podeComecar()))) {
    localStorage.removeItem("fdc_carta");
    return mandarCarta(carta.modo);
  }
  if (carta && carta.agora) guardarCarta(carta.modo, false);   // lida sem todos na sala: espera a escolha
  // Vários celulares leram a mesma carta: o modo já foi escolhido, então a dos outros não pode valer na próxima.
  if (carta && ["tema", "pergunta", "votacao"].includes(E.fase)) localStorage.removeItem("fdc_carta");
  const versao = `${E.v}${E.parada ? "p" : ""}`;
  // No cadastro, com o teclado aberto: redesenhar agora fecharia o teclado. Fica para o próximo ciclo.
  const digitando = TOKEN === null && !MESA && document.activeElement.tagName === "INPUT";
  if ((forcar || (versao !== versaoVista && !digitando)) && !MENU) {
    versaoVista = versao;
    render();
  }
  atualizarCronometros();
}

/** Pergunta o estado de tempos em tempos — é o que sincroniza a mesa e os celulares. */
async function poll() {
  try {
    aplicar(await fetch("/api/estado", { headers: quemSou() }).then(r => r.json()));
  } catch (e) { /* servidor fora do ar: tenta de novo no próximo ciclo */ }
  setTimeout(poll, 1200);
}

/* =========================================================
   4. Roteador de telas
   ========================================================= */

const TELAS = {
  lobby: telaLobby,
  modo: telaEscolha,
  tema: telaEscolha,
  pergunta: telaPergunta,
  votacao: telaVotacao,
  resultado: telaResultado,
  fim: telaFim,
};

const TELAS_DA_MESA = {
  lobby: mesaLobby,
  modo: mesaEscolha,
  tema: mesaEscolha,
  pergunta: mesaPergunta,
  votacao: mesaVotacao,
  resultado: telaResultado,
  fim: telaFim,
};

function render() {
  app.innerHTML = "";
  if (!E || E.fase !== "votacao") suspeitos = [];   // a marcação vale só para esta votação
  if (MENU) return (MENU === "historico" ? telaHistorico : telaModos)();
  if (E === null) return app.append(textoDim("Conectando à sala…"));
  if (!MESA && TOKEN === null) return telaEntrar();
  if (MESA && !E.mesa) return mesaNegada();
  if (!MESA && E.fase !== "lobby") app.append(placarTopo());
  (MESA ? TELAS_DA_MESA : TELAS)[E.fase]();
  if (!MESA && (E.fase === "resultado" || E.fase === "fim")) app.append(avisoDaCarta());   // sem botão de carta aqui
  if (MESA && E.fase !== "lobby") app.append(controlesDaMesa());
  if (!MESA && SAIR_EM.includes(E.fase)) app.append(botaoSair());
}

/** "Ana", "Ana e Bruno", "Ana, Bruno e Caio". */
const listaNomes = js => js.length < 2 ? js.map(j => j.nome).join("")
  : `${js.slice(0, -1).map(j => j.nome).join(", ")} e ${js[js.length - 1].nome}`;

/** Os pontos de quem está na frente: o líder escolhe o próximo modo pela casa do tabuleiro (manual novo). */
function lideres() {
  const maior = Math.max(...E.jogadores.map(j => j.pts));
  return maior > 0 ? E.jogadores.filter(j => j.pts === maior) : [];
}

/** No topo de cada celular, sem sair da sala: os meus pontos, a minha posição e o líder. */
function placarTopo() {
  const meu = eu();
  if (!meu) return "";
  const lugar = 1 + E.jogadores.filter(j => j.pts > meu.pts).length;
  const lider = lideres();
  return el("div", { className: "placar-topo" },
    el("span", {}, "Você: ", el("b", { textContent: `${meu.pts}/${E.meta}` }), ` · ${lugar}º lugar`),
    el("span", { className: "dim-texto", textContent: lider.length
      ? `Líder: ${listaNomes(lider)} (${lider[0].pts})` : "Todos empatados" }));
}

/** Quem escolhe o próximo modo: o líder, pela cor e símbolo da casa onde está. Na 1ª partida, todos juntos. */
const quemEscolheModo = () => {
  const lider = lideres();
  return textoDim(lider.length
    ? `${listaNomes(lider)} ${lider.length > 1 ? "estão" : "está"} na frente: a casa do tabuleiro escolhe o modo. Leiam a carta dessa cor.`
    : "Primeira partida: escolham juntos o modo.", "dim txt");
};

/** A carta guardada no celular, esperando a escolha do jogo. */
function avisoDaCarta() {
  const carta = cartaLida();
  return carta ? textoDim(`Carta lida: ${carta.modo === "ALEATORIO" ? "Aleatório" : NOME_MODO[carta.modo] || carta.modo}.`
    + " Ela vale quando a escolha do jogo abrir.", "dim txt") : "";
}

/** Sair da sala: fora da partida (no meio de uma rodada ou votação o botão some). */
const SAIR_EM = ["lobby", "modo", "tema", "resultado", "fim"];
const botaoSair = () => el("div", { className: "row controles" },
  el("button", { className: "ghost mini", textContent: "Sair da sala",
    onclick: () => confirm("Sair da sala? Seus pontos ficam para trás.") && api("sair") }));

/** Histórico e modos de jogo: as telas do Menu Principal. */
const linksDoMenu = () => el("div", { className: "row links" },
  el("button", { className: "ghost mini", textContent: "Histórico", onclick: () => { MENU = "historico"; render(); } }),
  el("button", { className: "ghost mini", textContent: "Modos de jogo", onclick: () => { MENU = "modos"; render(); } }));

const voltarDoMenu = () => el("button", { className: "ghost", textContent: "← Voltar",
  onclick: () => { MENU = null; render(); } });

/** 📷 Ler carta e 🎲 Aleatório: escolhem o modo sem votação. */
const botoesDaCarta = () => el("div", { className: "list" },
  el("div", { className: "row botoes-carta" },
    el("button", { className: "ghost", textContent: "📷 Ler carta", onclick: lerCarta }),
    el("button", { className: "ghost", textContent: "🎲 Aleatório", onclick: () => usarCarta("ALEATORIO") })),
  avisoDaCarta(),
  avisoCarta && E.fase === "modo" ? textoDim(avisoCarta, "dim txt erro") : "");

/** Abre a câmera traseira e procura o QR de uma carta. Usa o leitor do navegador (Android) ou o jsQR
 *  (iPhone), baixado só na hora. A câmera só abre em https ou no localhost. */
function lerCarta() {
  const video = el("video", { playsInline: true, muted: true, autoplay: true });
  const aviso = textoDim("Aponte para o QR da carta", "dim txt");
  let stream = null, ativo = true;
  const tela = el("div", { className: "camera" }, video, aviso,
    el("button", { className: "ghost", textContent: "Cancelar", onclick: () => fechar() }));
  const fechar = () => { ativo = false; stream && stream.getTracks().forEach(t => t.stop()); tela.remove(); };
  const achou = texto => {
    const m = /\/carta\/([A-Z]+)/.exec(texto);
    if (!m) { aviso.textContent = "Esse QR não é de uma carta do jogo"; return false; }
    fechar();
    usarCarta(m[1]);
    return true;
  };
  document.body.append(tela);
  navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } }).then(async s => {
    stream = s;
    video.srcObject = s;
    await video.play();
    let nativo = null;
    try { nativo = new BarcodeDetector({ formats: ["qr_code"] }); } catch (e) { /* iPhone: fica só com o jsQR */ }
    await carregarJsQR();
    const canvas = document.createElement("canvas");
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    while (ativo) {
      let texto = nativo && ((await nativo.detect(video).catch(() => []))[0] || {}).rawValue;
      if (!texto && video.videoWidth) {     // quadro reduzido: o jsQR fica rápido no celular
        canvas.width = Math.min(640, video.videoWidth);
        canvas.height = Math.round(canvas.width * video.videoHeight / video.videoWidth);
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        texto = (jsQR(ctx.getImageData(0, 0, canvas.width, canvas.height).data, canvas.width, canvas.height) || {}).data;
      }
      if (texto && achou(texto)) return;
      await new Promise(r => setTimeout(r, 200));
    }
  }).catch(() => {
    aviso.textContent = "Não deu para abrir a câmera. Permita o acesso, ou leia o QR com a câmera do próprio celular.";
  });
}

let jsQRCarregado = null;
const carregarJsQR = () => jsQRCarregado || (jsQRCarregado = new Promise((ok, erro) =>
  document.head.append(el("script", { src: "/jsQR.js", onload: ok, onerror: erro }))));

/** Em qualquer tela da mesa: recomeçar do zero (o lobby já tem o "Esvaziar mesa"). */
function controlesDaMesa() {
  return el("div", { className: "row controles" },
    el("button", { className: "ghost mini", textContent: "↺ Recomeçar com os mesmos jogadores",
      onclick: () => confirm("Recomeçar do zero? O placar volta a 0 e todos continuam na mesa.") && api("nova_partida") }),
    el("button", { className: "ghost mini", textContent: "Esvaziar mesa",
      onclick: () => confirm("Tirar todo mundo da mesa?") && api("esvaziar") }));
}

/** O QR da sala (com legenda opcional), para os outros entrarem apontando a câmera.
 *  Só aparece quando o desenho chega — sem o segno no servidor, some sem deixar buraco. */
function qrDaSala(legenda) {
  const caixa = el("div", { className: "qr" });
  const partes = legenda ? [textoDim(legenda), caixa] : [caixa];
  const mostrar = svg => { caixa.innerHTML = svg; partes.forEach(p => p.hidden = false); };
  partes.forEach(p => p.hidden = true);
  if (QR) mostrar(QR);
  else fetch("/qr.svg")
    .then(r => r.ok ? r.text() : Promise.reject())
    .then(svg => mostrar(QR = svg))
    .catch(() => {});
  return partes;
}

/* Os nomes do manual. As chaves (PALAVRA...) ficam: vão nos QRs impressos das cartas. */
const NOME_MODO = { PALAVRA: "Mal Dito", PERGUNTA: "Sem Pé nem Cabeça", DESENHO: "Fora do Esboço",
  PERSONALIDADE: "Evento Caótico" };
const PERSONALIDADE = () => E.modo === "PERSONALIDADE";
const DESENHO = () => E.modo === "DESENHO";

const INSTRUCAO = {
  PALAVRA: "Na sua vez, diga uma única palavra relacionada ao segredo, sem revelá-lo, e toque em Pronto.",
  PERGUNTA: "Na sua vez, responda à sua pergunta em voz alta, sem lê-la, e toque em Pronto.",
  DESENHO: "Na sua vez, faça um traço contínuo na lousa (até 1 minuto) e toque em Pronto.",
  PERSONALIDADE: "Na sua vez, leia a pergunta em voz alta e responda como se você fosse a sua palavra, sem dizer qual é. Depois, toque em Pronto.",
};

/** A rodada é feita em vezes: o app sorteia quem começa e segue a roda. */
const vezDe = () => E.ordem[E.vez];
const quemComeca = () => textoDim(`Quem começa: ${nomeDe(E.ordem[0])}`);

/** No celular o tema já está em destaque no cartão; na mesa (que não tem cartão), vai no cabeçalho. */
const cabecalhoRound = () => textoDim([NOME_MODO[E.modo], E.rounds > 1 ? `Rodada ${E.rodada} de ${E.rounds}` : "",
  MESA ? `Tema: ${E.tema}` : ""].filter(Boolean).join(" · "));


/** Com 7 ou mais jogadores são 2 impostores; todos sabem disso pela regra. */
const tituloVotacao = () => E.qtd_impostores === 2 ? "Quem são os 2 impostores?" : "Quem é o impostor?";
const avisoDoisImpostores = () => E.qtd_impostores === 2 ? textoDim("Nesta partida são 2 impostores", "dim txt") : "";

/** O que pode ser dito em voz alta (o tema, a pergunta do Caótico) e o que é segredo (a palavra, o subtema, a pergunta do Sem Pé). */
const selo = (pode, texto) => el("span", { className: pode ? "selo fala" : "selo segredo",
  textContent: texto || (pode ? "🔊 Pode falar" : "🤫 Não diga em voz alta") });
const OCULTO = "• • • • •";

/** O olho, como em aplicativo de banco: a palavra, o subtema, a pergunta secreta e a dica ficam tapados
 *  ("• • • • •") e só aparecem enquanto o dedo segura o olho. Soltou, tapa de novo. */
const OLHO = '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>';
const OLHO_RISCADO = '<path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/>'
  + '<path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/>'
  + '<path d="M14.12 14.12a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/>';

/** Um segredo na tela: o texto e a máscara, e o CSS mostra um ou outro (sem redesenhar enquanto o dedo segura). */
const segredo = texto => el("span", { className: "segredo" },
  el("span", { className: "real", textContent: texto }), el("span", { className: "mascara", textContent: OCULTO }));

function revelar(sim) {
  segurando = sim;
  document.querySelectorAll(".identidade, .box.dica").forEach(c => c.classList.toggle("revelado", sim));
}
["pointerup", "pointercancel", "blur"].forEach(ev => window.addEventListener(ev, () => segurando && revelar(false)));

function botaoOlho() {
  const b = el("button", { className: "olho", type: "button", ariaLabel: "Segure para ver a palavra", title: "Segure para ver",
    innerHTML: `<svg class="fechado" viewBox="0 0 24 24" aria-hidden="true">${OLHO_RISCADO}</svg>`
      + `<svg class="aberto" viewBox="0 0 24 24" aria-hidden="true">${OLHO}</svg>` });
  b.addEventListener("pointerdown", e => { e.preventDefault(); revelar(true); });
  b.addEventListener("keydown", e => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); revelar(true); } });
  b.addEventListener("keyup", () => revelar(false));
  b.addEventListener("contextmenu", e => e.preventDefault());     // segurar não abre o menu do celular
  return b;
}

/** O tema em destaque: é o que todos podem falar. */
const temaGrande = () => el("div", { className: "tema-grande" },
  el("div", { className: "rotulo" }, textoDim("Tema"), selo(true)),
  el("div", { className: "tema", textContent: E.tema }));

/** A carta secreta deste celular. Grande na rodada; menor como lembrete na votação. A carta do impostor tem
 *  o mesmo formato da dos outros (rótulo, uma palavra, aviso), para ninguém descobrir quem é olhando de longe. */
function minhaIdentidade(pequena) {
  const principal = E.impostor ? "Impostor" : E.identidade;
  const rotulo = E.impostor ? "Você é o" : PERSONALIDADE() ? "Você é" : E.modo === "PERGUNTA" ? "Sua pergunta" : "Palavra-chave";
  const tamanho = principal.length > 28 ? " long" : principal.length > 14 ? " medio" : "";
  return el("div", { className: (pequena ? "box identidade pequena" : "big identidade") + (segurando ? " revelado" : "") },
    temaGrande(),
    E.subtema ? el("div", { className: "subtema-grande" },
      el("div", { className: "rotulo" }, textoDim("Subtema"), selo(false)),
      el("div", { className: "subtema" }, segredo(E.subtema))) : "",
    el("div", { className: "rotulo" }, textoDim(rotulo), selo(false)),
    el("div", { className: "palavra-linha" },   // o olho fica colado na palavra que ele esconde
      el("div", { className: "word" + tamanho }, segredo(principal)),
      botaoOlho()),
    textoDim("Segure o olho para ver", "dim dica-olho"),
    pequena ? "" : textoDim(E.impostor ? "Você só sabe o tema. Disfarce!" : "Não mostre a tela para ninguém"));
}

/* =========================================================
   5. Telas do jogador (celular)
   ========================================================= */

/** Menu Principal (o QR do tabuleiro abre aqui): cadastro na sala, grupo salvo, histórico e modos. */
function telaEntrar() {
  const nome = el("input", { placeholder: "Seu nome (opcional)", maxLength: 16, autocomplete: "off", value: rascunho.nome,
    oninput: () => { rascunho.nome = nome.value; } });
  const botao = el("button", { textContent: "Entrar na sala" });
  const paleta = el("div", { className: "cores" });
  const erro = textoDim(rascunho.erro, "dim txt erro");
  // branco e rosa-claro quase não se distinguem na tela: o nome do pino escolhido aparece na dica
  const nomeDaCor = hex => (E.cores_livres.find(([h]) => h === hex) || [])[1];
  const dica = textoDim(nomeDaCor(rascunho.cor) ? `Seu pino: ${nomeDaCor(rascunho.cor)}` : "Digite seu nome ou escolha a cor do seu pino");
  const semVaga = E.fase !== "lobby" || E.jogadores.length >= E.max_jogadores;
  const reservadas = E.jogadores.filter(j => j.reservado);

  // As cores livres = os pinos que ainda sobram (os 16 do manual). Quem já tinha escolhido continua marcado.
  E.cores_livres.forEach(([hex, nomeCor]) => {
    const b = el("button", { className: rascunho.cor === hex ? "cor marcada" : "cor", title: nomeCor, ariaLabel: nomeCor, type: "button" });
    b.style.background = hex;
    b.onclick = () => {
      rascunho.cor = hex;
      dica.textContent = `Seu pino: ${nomeCor}`;
      paleta.querySelectorAll(".cor").forEach(x => x.classList.toggle("marcada", x === b));
    };
    paleta.append(b);
  });

  // toque duplo no botão criaria dois jogadores, e o fantasma travaria as votações
  const entrarCom = async dados => {
    if (botao.disabled) return;
    botao.disabled = true;
    const r = await api("entrar", dados).catch(() => ({ erro: "Sem conexão com a sala" }));
    botao.disabled = false;
    rascunho.erro = r.erro || "";
    if (TOKEN === null) render();       // a tela já foi redesenhada pelo api(): o erro aparece na nova
  };
  botao.onclick = () => entrarCom({ nome: nome.value, cor: rascunho.cor });
  nome.addEventListener("keydown", e => { if (e.key === "Enter") botao.onclick(); });

  app.append(
    el("h1", { innerHTML: 'FORA DE <span>CONTEXTO</span>' }),
    avisoDaCarta(),
    reservadas.length ? el("div", { className: "list" },
      textoDim(`Grupo ${E.grupo}: toque no seu nome`, "dim txt"),
      reservadas.map(j => el("button", { className: "ghost", onclick: () => entrarCom({ vaga: j.id }) },
        el("div", { className: "row" }, bolinha(j.cor), el("span", { className: "cresce", textContent: j.nome }))))) : "",
    ...(semVaga ? [textoDim(E.fase !== "lobby" ? "A partida já começou. Só dá para entrar no lobby."
      : `A sala está completa (${E.max_jogadores} jogadores).`, "dim txt erro")] : [dica, nome, paleta, botao]),
    erro,
    // Ninguém da partida dá sinal de vida: sem isso, quem chega ficaria preso numa partida velha.
    E.parada && E.fase !== "lobby" ? el("button", { className: "ghost", textContent: "Recomeçar a sala",
      onclick: () => confirm("Ninguém está jogando esta partida. Recomeçar a sala do zero?") && api("esvaziar") }) : "",
    E.fase === "lobby" && E.grupos.length ? el("details", { className: "box" },
      el("summary", { textContent: "Carregar um grupo salvo" }),
      el("div", { className: "list" }, E.grupos.map(g => el("button", { className: "ghost mini", textContent: g,
        onclick: () => api("carregar_grupo", { nome: g }) })))) : "",
    linksDoMenu(),
    el("div", { className: "spacer" }),
    ...qrDaSala("Outros jogadores: apontem a câmera aqui"));
}

/** Grupo salvo: guarda a turma (nomes e cores) para a próxima vez; no lobby, carrega um grupo. */
function botoesDoGrupo() {
  const salvar = el("button", { className: "ghost mini", textContent: E.grupo ? `Salvar grupo (${E.grupo})` : "Salvar grupo",
    onclick: () => {
      const nome = prompt("Nome do grupo (ex.: Galera da facul):", E.grupo || "");
      if (nome && nome.trim()) api("salvar_grupo", { nome: nome.trim() });
    } });
  const carregar = E.fase === "lobby" && E.grupos.length ? el("details", { className: "box" },
    el("summary", { textContent: "Carregar um grupo salvo" }),
    el("div", { className: "list" }, E.grupos.map(g => el("div", { className: "row" },
      el("button", { className: "ghost mini cresce", textContent: g, onclick: () => api("carregar_grupo", { nome: g }) }),
      MESA ? el("button", { className: "ghost mini", textContent: "apagar",
        onclick: () => confirm(`Apagar o grupo ${g}?`) && api("apagar_grupo", { nome: g }) }) : "")))) : "";
  return el("div", { className: "list" }, el("div", { className: "row controles" }, salvar), carregar);
}

/** O que falta para começar, em palavras. */
function faltaParaComecar() {
  const reservadas = E.jogadores.filter(j => j.reservado).length;
  const faltam = E.min_jogadores - E.jogadores.length;
  return reservadas ? `Esperando ${reservadas} do grupo ${reservadas === 1 ? "entrar" : "entrarem"}`
    : faltam > 0 ? `${faltam === 1 ? "Falta" : "Faltam"} ${faltam} para começar` : "Começar partida";
}

/** A sala: quem entrou, começar (ou ler a carta, que já começa), grupo salvo e o QR para chamar os outros. */
function telaLobby() {
  const n = E.jogadores.length;
  const lista = el("div", { className: "list" }, E.jogadores.map(j => linhaJogador(j,
    j.nome + (j.id === ME ? " (você)" : "") + (j.reservado ? " · aguardando" : ""),
    j.id !== ME ? el("button", { className: "ghost mini", textContent: "remover",
      onclick: () => confirm(`Tirar ${j.nome} da sala?`) && api("remover", { id: j.id }) }) : "")));

  app.append(
    el("h2", { textContent: "Sala" }),
    textoDim(`${n} ${n === 1 ? "jogador" : "jogadores"} · de ${E.min_jogadores} a ${E.max_jogadores}`),
    lista,
    el("button", { textContent: faltaParaComecar(), disabled: !podeComecar(), onclick: () => api("comecar") }),
    textoDim("Ou leiam a carta do modo: com todos na sala, a partida já começa.", "dim txt"),
    botoesDaCarta(),
    botoesDoGrupo(),
    ...qrDaSala("Chame os outros: apontem a câmera aqui"),
    linksDoMenu());
}

/** O que está em votação: primeiro o modo (ou a carta, ou o Aleatório), depois o tema do modo. */
const tituloEscolha = () => E.fase === "modo"
  ? `Partida ${E.partida + 1} · qual modo?`
  : `${NOME_MODO[E.modo]} · qual tema?`;

/** As regras de cada modo, do manual (tela "Modos de jogo" do Menu Principal). */
const REGRA_MODO = {
  PALAVRA: "Os inocentes recebem a mesma palavra; o impostor só vê o seu papel. Na sua vez, diga uma única palavra relacionada ao segredo, sem revelá-lo.",
  PERGUNTA: "Os inocentes recebem a mesma pergunta secreta; o impostor recebe uma diferente, sem saber que é diferente. Respostas parecidas podem, só evite repetir exatamente a mesma. A pergunta muda a cada rodada.",
  DESENHO: "Os inocentes recebem a mesma palavra; o impostor só vê o seu papel. Cada jogador faz um traço contínuo na lousa, com até 1 minuto na sua vez.",
  PERSONALIDADE: "Todos sabem o tema. Os inocentes recebem palavras diferentes de um mesmo subtema; o impostor, de outro subtema, sem saber que é o impostor (com 2 impostores, cada um num subtema). Na sua vez, responda à pergunta da rodada como se você fosse a sua palavra.",
};

const DESCRICAO_MODO = {
  PALAVRA: "Descubra quem improvisa uma dica sem conhecer a palavra secreta",
  PERGUNTA: "Todos respondem perguntas. A do impostor é diferente, e ele nem sabe",
  DESENHO: "Um desenho coletivo: 1 minuto por jogador",
  PERSONALIDADE: "Responda como se fosse a sua palavra. O impostor nem sabe que é",
};

/** As cartas em votação: o nome em destaque e, no jogo, a regra embaixo.
 *  No celular são botões; na mesa, só para todos verem. */
const cartasDaEscolha = (tag, onclick) => el("div", { className: "cartas" },
  E.opcoes.map(o => el(tag, { className: E.fase === "modo" ? `carta cor-modo modo-${o.toLowerCase()}` : "carta",
    onclick: onclick && (() => onclick(o)) },
    el("b", { textContent: E.fase === "modo" ? NOME_MODO[o] : o }),
    E.fase === "modo" ? el("span", { className: "dim", textContent: DESCRICAO_MODO[o] }) : "")));

function telaEscolha() {
  if (eu().votou) {
    esperandoOsOutros();
    return app.append(fecharVotacao());
  }

  app.append(
    el("h2", { textContent: tituloEscolha() }),
    E.fase === "modo" ? quemEscolheModo() : "",
    E.fase === "modo" ? botoesDaCarta() : "",
    textoDim(E.fase === "modo" ? "Ou vote: ganha o mais votado, empate é sorteado" : "Vote: ganha o mais votado, empate é sorteado", "dim txt"),
    cartasDaEscolha("button", o => api("escolher", { opcao: o })),
    fecharVotacao());
}

/** A vez de quem: na minha, o "Pronto" (no desenho, "Passar a vez"); na dos outros, só o nome. */
function vezNoCelular() {
  if (vezDe() !== ME) return el("div", { className: "box" }, textoDim(DESENHO() ? "Desenhando agora" : "Vez de"),
    el("b", { textContent: nomeDe(vezDe()) }));
  return el("div", { className: "box minha-vez" },
    el("b", { textContent: "Sua vez!" }),
    el("button", { textContent: "Pronto", onclick: () => api("pronto", { vez: E.vez }) }));
}

/** Encerrar sem esperar: a rodada (ou o desenho). Sem mesa, qualquer um da sala pode. */
const encerrarRodada = () => el("div", { className: "row controles" },
  el("button", { className: "ghost mini", textContent: "Encerrar a rodada",
    onclick: () => confirm("Encerrar agora, sem esperar os outros?") && api("avancar") }));

function telaPergunta() {
  app.append(
    cabecalhoRound(),
    minhaIdentidade(),
    E.dica ? el("div", { className: "box dica" + (segurando ? " revelado" : "") }, textoDim("Você começa. Uma dica (segure o olho):"),
      el("b", {}, segredo(E.dica))) : "",
    PERSONALIDADE() && E.pergunta ? el("div", { className: "box pergunta" },
      el("div", { className: "rotulo" }, textoDim("Pergunta da rodada"), selo(true, "🔊 Leia em voz alta")),
      el("p", { textContent: E.pergunta })) : "",
    vezNoCelular(),
    cronometro(),
    quemComeca(),
    textoDim(E.impostor ? "Observe os outros e se misture. Na sua vez, siga o tema sem se entregar!" : INSTRUCAO[E.modo], "dim txt"),
    encerrarRodada());
}

/** Tela de quem já votou, enquanto o resto da mesa decide. */
function esperandoOsOutros() {
  const faltam = E.jogadores.filter(j => !j.votou);
  app.append(el("div", { className: "big" },
    el("h2", { textContent: "Voto registrado" }),
    textoDim(`${faltam.length === 1 ? "Falta" : "Faltam"} ${faltam.length}: ${faltam.map(j => j.nome).join(", ")}`),
    cronometro()));
}

/** Debate e votação juntos. Com 1 impostor, um toque já vota; com 2, marca até 2 pessoas e confirma. */
function telaVotacao() {
  if (eu().votou) return esperandoOsOutros();

  const k = E.qtd_impostores;
  const votos = E.jogadores.filter(o => o.id !== ME).map(o => {
    const marcado = suspeitos.includes(o.id);
    const botao = el("button", {
      className: marcado ? "ghost marcado" : "ghost",
      onclick: () => {
        if (k === 1) return api("voto", { em: [o.id] });
        suspeitos = marcado ? suspeitos.filter(i => i !== o.id) : [...suspeitos, o.id].slice(-k);
        render();
      },
    });
    botao.append(el("div", { className: "row" },
      bolinha(o.cor),
      el("span", { className: "cresce", textContent: o.nome }),
      o.votou ? el("span", { className: "dim ok", textContent: "votou" }) : ""));
    return botao;
  });

  app.append(
    minhaIdentidade(true),
    el("h2", { textContent: tituloVotacao() }),
    textoDim(PERSONALIDADE() ? "Debatam e votem. Quem está fora do padrão?" : "Debatam e votem. Quem está fora de contexto?", "dim txt"),
    k === 2 ? textoDim(`Escolha até 2 pessoas (${suspeitos.length} de 2)`, "dim txt") : "",
    cronometro(),
    el("div", { className: "list" }, votos),
    k === 2 ? el("button", { textContent: "Confirmar voto", disabled: !suspeitos.length,
      onclick: () => api("voto", { em: suspeitos }) }) : "");
}

/* Resultado e fim são iguais na mesa e no celular; só o rodapé muda. */

/** Todo mundo revelado: identidade, grupo e os pontos da partida. */
function revelacao() {
  const r = E.resultado;
  return el("div", { className: "list" },
    E.jogadores.map(j => {
      const id = r.identidades[j.id] || {};
      const ehImpostor = r.impostores.includes(j.id);
      return el("div", { className: "box" + (ehImpostor ? " destaque" : "") },
        el("div", { className: "row" },
          bolinha(j.cor),
          el("div", { className: "cresce" },
            el("div", { textContent: j.nome + (j.id === ME ? " (você)" : "") + (ehImpostor ? " · IMPOSTOR" : "") }),
            el("span", { className: "dim", textContent: `${id.item} · ${id.grupo}` })),
          el("b", { textContent: `+${r.ganhos[j.id] || 0}` }),
          el("span", { className: "dim", textContent: ` · ${pts(j.pts)}` })));
    }));
}

/** O nome do impostor, na cor do peão, entra depois de uma pausa: o único momento animado do jogo. */
function revelado(r) {
  const nome = el("div", { className: "word revela", textContent: r.impostor });
  const peao = r.impostores.length === 1 && E.jogadores.find(j => j.id === r.impostores[0]);   // pode já ter saído da sala
  if (peao) nome.style.setProperty("--peao", peao.cor);
  return nome;
}

function telaResultado() {
  const r = E.resultado;
  const dois = r.impostores.length > 1;
  const frase = r.votos_nele === 0 ? `Ninguém votou ${dois ? "nos impostores" : "no impostor"}!`
    : `${r.votos_nele} ${r.votos_nele === 1 ? "voto" : "votos"} ${dois ? "nos impostores" : "no impostor"}`;

  app.append(
    textoDim(`${NOME_MODO[E.modo]} · Tema: ${E.tema}`),
    el("h2", { textContent: dois ? "Os impostores eram..." : "O impostor era..." }),
    revelado(r),
    textoDim(E.modo === "PERGUNTA" ? frase
      : `${frase} · ${PERSONALIDADE() ? (dois ? "eram" : "era") : "a palavra era"} ${r.palavra}`, "dim txt"),
    E.modo === "PERGUNTA" ? el("div", { className: "list" },
      textoDim("A pergunta dos inocentes:"), r.perguntas.map(p => el("div", { className: "box" }, textoDim(p, "txt"))),
      textoDim(dois ? "A pergunta dos impostores:" : "A pergunta do impostor:"),
      r.perguntas_imp.map(p => el("div", { className: "box" }, textoDim(p, "txt")))) : "",
    revelacao(),
    textoDim("Ande as casas no tabuleiro antes de continuar.", "dim txt"),
    el("div", { className: "spacer" }),
    rodape("Próxima partida", "proxima"),
    botoesDoGrupo());
}

function telaFim() {
  const ranking = [...E.jogadores].sort((a, b) => b.pts - a.pts);
  const vencedores = ranking.filter(j => j.pts === ranking[0].pts);

  app.append(
    el("h2", { textContent: `Fim de jogo · ${E.meta} pontos` }),
    el("div", { className: "word", textContent: vencedores.length > 1
      ? `🏆 Empate: ${vencedores.map(j => j.nome).join(" e ")}`
      : `🏆 ${ranking[0].nome}` }),
    E.resultado ? revelacao() : "",
    el("h2", { textContent: "Ranking" }),
    el("div", { className: "list" },
      ranking.map((j, i) => linhaJogador(j, `${i + 1}. ${j.nome}`,
        el("b", { textContent: pts(j.pts) })))),
    el("h2", { textContent: "Histórico" }),
    el("div", { className: "list" },
      (E.historico || []).map(h => el("div", { className: "box" },
        el("div", { textContent: `Partida ${h.partida} · ${h.modo ? NOME_MODO[h.modo] + " · " : ""}${h.tema}` }),
        el("span", { className: "dim",
          textContent: `Impostor: ${h.impostor} (${h.identidade}) · ${h.votos_nele} ${h.votos_nele === 1 ? "voto" : "votos"} nele` })))),
    el("div", { className: "spacer" }),
    rodape("Revanche com os mesmos jogadores", "nova_partida"),
    botoesDoGrupo(),
    linksDoMenu());
}

/** Histórico: cada jogo salvo (placar, vencedor e as partidas), do mais novo para o mais velho. */
function telaHistorico() {
  const filtro = el("select");
  const lista = el("div", { className: "list" }, textoDim("Carregando…", "dim txt"));
  app.append(el("h2", { textContent: "Histórico" }), filtro, lista, voltarDoMenu());
  fetch("/api/arquivo").then(r => r.json()).then(a => {
    const grupos = [...new Set(a.jogos.map(j => j.grupo).filter(Boolean))];
    filtro.append(el("option", { value: "", textContent: "Todos os grupos" }),
      ...grupos.map(g => el("option", { value: g, textContent: g })));
    const mostrar = () => {
      const jogos = a.jogos.filter(j => !filtro.value || j.grupo === filtro.value).reverse();
      lista.replaceChildren(...(jogos.length ? jogos.map(j => el("details", { className: "box" },
        el("summary", { textContent: `${j.data}${j.grupo ? " · " + j.grupo : ""} · `
          + (j.terminado ? `🏆 ${j.vencedor.join(" e ")}` : "interrompido") }),
        el("div", { className: "list" }, j.placar.map(p => linhaJogador(p, p.nome, el("b", { textContent: pts(p.pts) })))),
        j.partidas.map(p => textoDim(`Partida ${p.partida} · ${NOME_MODO[p.modo] || ""} · ${p.tema} · `
          + `impostor: ${p.impostor} · segredo: ${p.identidade} · ${p.votos_nele} ${p.votos_nele === 1 ? "voto" : "votos"} nele`, "dim txt"))))
        : [textoDim("Nenhum jogo salvo ainda. O jogo entra aqui quando alguém chega a 30, ou quando a sala recomeça.", "dim txt")]));
    };
    filtro.onchange = mostrar;
    mostrar();
  }).catch(() => lista.replaceChildren(textoDim("Sem conexão com a sala", "dim txt erro")));
}

/** Modos de jogo: as regras do manual; "Jogar este modo" vale como ler a carta do modo. */
function telaModos() {
  const jogar = modo => () => { MENU = null; usarCarta(modo); };
  app.append(
    el("h2", { textContent: "Modos de jogo" }),
    el("div", { className: "list" }, Object.keys(NOME_MODO).map(m => el("div", { className: `box modo cor-modo modo-${m.toLowerCase()}` },
      el("b", { textContent: NOME_MODO[m] }),
      textoDim(REGRA_MODO[m], "dim txt"),
      el("button", { className: "ghost mini", textContent: "Jogar este modo", onclick: jogar(m) })))),
    el("button", { className: "ghost", textContent: "🎲 Aleatório", onclick: jogar("ALEATORIO") }),
    voltarDoMenu());
}

/* =========================================================
   6. Telas da mesa (notebook)
   Ficam à vista de todos: tema, pergunta e placar sim, as identidades nunca.
   ========================================================= */

function mesaNegada() {
  const senha = el("input", { type: "password", placeholder: "Senha da mesa", autocomplete: "off" });
  const entrar = () => {
    localStorage.setItem("fdc_senha_mesa", senha.value);
    fetch("/api/estado", { headers: quemSou() }).then(r => r.json()).then(e => aplicar(e, true));
  };
  senha.addEventListener("keydown", e => { if (e.key === "Enter") entrar(); });
  app.append(el("div", { className: "big" },
    el("h2", { textContent: "A mesa precisa de senha" }),
    textoDim("Ou abra no notebook que roda o servidor. Para jogar, use o endereço sem o /mesa.", "dim txt"),
    localStorage.getItem("fdc_senha_mesa") ? textoDim("Senha errada. Tente de novo.", "dim txt erro") : "",
    senha,
    el("button", { textContent: "Abrir a mesa", onclick: entrar })));
}

function mesaLobby() {
  const n = E.jogadores.length;
  const lista = n
    ? el("div", { className: "list" }, E.jogadores.map(j => linhaJogador(j, j.nome + (j.reservado ? " · aguardando" : ""),
        el("button", { className: "ghost mini", textContent: "remover", onclick: () => api("remover", { id: j.id }) }))))
    : textoDim("Ninguém entrou ainda", "dim txt");

  app.append(
    el("h1", { innerHTML: 'FORA DE <span>CONTEXTO</span>' }),
    el("div", { className: "colunas" },
      el("div", { className: "list" },
        ...qrDaSala("Aponte a câmera do celular para entrar"),
        textoDim(E.url, "dim endereco")),
      el("div", { className: "list" },
        textoDim(n > E.um_impostor_ate ? "2 impostores · 2 rodadas" : "1 impostor · 3 rodadas", "dim txt"),
        el("h2", { textContent: `${n} ${n === 1 ? "jogador" : "jogadores"} · de ${E.min_jogadores} a ${E.max_jogadores}` }),
        lista,
        botoesDoGrupo(),
        linksDoMenu())),
    el("div", { className: "spacer" }),
    el("button", { textContent: faltaParaComecar(), disabled: !podeComecar(), onclick: () => api("comecar") }),
    textoDim("Ou alguém lê a carta do modo no celular: com todos na sala, a partida já começa.", "dim txt"),
    n ? el("div", { className: "row controles" }, el("button", { className: "ghost mini", textContent: "Esvaziar mesa",
          onclick: () => confirm("Tirar todo mundo da mesa?") && api("esvaziar") })) : "");
}

/** Votação do jogo e do tema: a mesa mostra as opções e quem já votou, sem dizer em quê. */
function mesaEscolha() {
  app.append(
    el("h2", { textContent: tituloEscolha() }),
    textoDim("Cada um vota no celular, ou alguém lê o QR de uma carta", "dim txt"),
    cartasDaEscolha("div"),
    quemJaVotou(),
    el("div", { className: "spacer" }),
    fecharVotacao());
}

/** A roda da rodada: quem já foi, quem está na vez (em destaque) e quem falta. */
function rodaDaVez() {
  return el("div", { className: "list" }, E.ordem.map((id, i) => {
    const j = E.jogadores.find(x => x.id === id);
    const linha = linhaJogador(j, j.nome, el("span", { className: i === E.vez ? "ok" : "dim",
      textContent: i === E.vez ? (DESENHO() ? "desenhando" : "na vez") : i < E.vez ? "foi" : "" }));
    if (i === E.vez) linha.classList.add("destaque");
    return linha;
  }));
}

function mesaPergunta() {
  app.append(
    el("div", { className: "colunas" },
      el("div", { className: "list" },
        cabecalhoRound(),
        PERSONALIDADE() && E.pergunta
          ? el("div", { className: "box pergunta grande" }, el("p", { textContent: E.pergunta }))
          : el("div", { className: "word", textContent: NOME_MODO[E.modo] }),
        el("h2", { textContent: `${DESENHO() ? "Desenhando agora" : "Vez de"}: ${nomeDe(vezDe())}` }),
        cronometro(),
        textoDim(INSTRUCAO[E.modo], "dim txt"),
        rodaDaVez()),
      el("div", { className: "list carta-qr" },
        el("div", { className: `carta cor-modo modo-${E.modo.toLowerCase()}` },
          el("span", { className: "dim", textContent: NOME_MODO[E.modo] }),
          el("b", { textContent: E.tema })),
        ...qrDaSala("Fechou a página? Aponte a câmera para voltar à sua carta"))),
    el("div", { className: "spacer" }),
    el("button", { textContent: `Pronto · ${nomeDe(vezDe())}`,
      onclick: () => api("pronto", { vez: E.vez }) }),
    el("button", { className: "ghost", textContent: "Encerrar a rodada",
      onclick: () => confirm("Encerrar agora, sem esperar os outros?") && api("avancar") }));
}

/** Quem já votou e quem ainda falta, sem dizer em quem. */
function quemJaVotou() {
  return el("div", { className: "list" },
    E.jogadores.map(j => linhaJogador(j, j.nome,
      el("span", { className: j.votou ? "ok" : "dim", textContent: j.votou ? "votou" : "pensando…" }))));
}

/** Para quando um celular some no meio da votação: fecha com os votos que já vieram. */
function fecharVotacao() {
  const faltam = E.jogadores.filter(j => !j.votou).length;
  return el("button", {
    className: "ghost",
    textContent: "Fechar votação agora",
    onclick: () => confirm(`Ainda faltam ${faltam}. Fechar com os votos que já vieram?`) && api("fechar"),
  });
}

function mesaVotacao() {
  app.append(
    textoDim(`Partida ${E.partida} · ${NOME_MODO[E.modo]} · Tema: ${E.tema}`),
    el("div", { className: "word", textContent: "Debate" }),
    el("h2", { textContent: tituloVotacao() }),
    textoDim(PERSONALIDADE() ? "Encontrem seus aliados e votem no celular. Quem está fora do padrão?"
      : "Debatam e votem no celular. Quem está fora de contexto?", "dim txt"),
    avisoDoisImpostores(),
    cronometro(),
    quemJaVotou(),
    el("div", { className: "spacer" }),
    fecharVotacao());
}

/* =========================================================
   7. Início
   ========================================================= */

render();
poll();
