"""Fora de Contexto - servidor da sala (regras do manual v5).

Os jogadores entram pelo celular (o QR do tabuleiro abre este site) e conduzem o jogo; a mesa
(/mesa) é uma tela opcional para projetar. Uma partida: modo (carta, Aleatório ou votação), tema,
rodadas com a vez de cada um, debate e votação, pontos. Repete até alguém chegar à casa 15.

Rode: python3 server.py  (testes: python3 server.py --test)"""
import json, os, random, secrets, socket, sys, tempfile, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

try:
    import segno                    # só desenha o QR da sala; sem ele o jogo roda igual
except ImportError:
    segno = None

PORTA = int(os.environ.get("PORT", 8765))   # na nuvem (Square Cloud), a hospedagem escolhe a porta
SENHA_MESA = os.environ.get("SENHA_MESA")     # na nuvem não há "localhost": a mesa entra com senha
META = 15                            # manual novo: tabuleiro de 15 casas, cada ponto avança uma
MODOS = ("PALAVRA", "PERGUNTA", "DESENHO", "PERSONALIDADE")      # as chaves vão nos QRs impressos: não mudar
NOME_MODO = {"PALAVRA": "Mal Dito", "PERGUNTA": "Sem Pé nem Cabeça", "DESENHO": "Fora do Esboço",
             "PERSONALIDADE": "Evento Caótico"}                   # os nomes do manual
MIN_JOGADORES, MAX_JOGADORES = 4, 10  # manual: 4 a 10 jogadores
UM_IMPOSTOR_ATE = 6                  # 4 a 6 jogadores: 1 impostor, menos rodadas e tempo; 7 a 10: 2 impostores
TEMPO_VEZ = 60                       # segundos de cada jogador; acabou, passa sozinho para o próximo
TEMPO_VOTACAO = 120                  # manual v5: debate e votação juntos em 2 min; fecha quando todos votarem ou o tempo acabar
SALA_PARADA = 120                    # sem contato de nenhum jogador: quem chega pode recomeçar a sala
SALA_ABANDONADA = 30 * 60            # sem contato: a sala volta sozinha ao lobby vazio (não há mesa para esvaziar)
AQUI = Path(__file__).parent
SALVO = AQUI / "sala.json"                          # a partida sobrevive a reiniciar o servidor
ARQUIVO = AQUI / "arquivo.json"                     # grupos salvos e histórico de jogos: não some com "Esvaziar"
PUBLICOS = {"index.html", "app.js", "style.css",    # o resto da pasta (server.py, .git, sala.json) não sai daqui
            "fonts/anton.woff2", "fonts/plex-sans.woff2",   # fontes locais: o jogo roda sem internet
            "jsQR.js"}                                      # leitor de QR da câmera (iPhone não tem um no navegador)
LOCAIS = ("127.0.0.1", "::1")                       # só o próprio notebook pode ser a mesa
FASES = ("lobby", "modo", "tema", "pergunta", "votacao", "resultado", "fim")
# os 16 pinos do manual v5 (pág. 2), na ordem da foto: cor medida no corpo de cada pino
CORES = {"#d34448": "Vermelho", "#ff872b": "Laranja", "#fffc5c": "Amarelo", "#7eea45": "Verde-claro",
         "#006b35": "Verde-escuro", "#00aefe": "Azul-claro", "#0068de": "Azul", "#9e85d1": "Lilás",
         "#6a49a9": "Roxo", "#ffb0b0": "Rosa", "#fbf2f6": "Rosa-claro", "#663424": "Marrom",
         "#c4b498": "Bege", "#fefefe": "Branco", "#a2a9b3": "Cinza", "#0b1727": "Preto"}

# PALAVRA e DESENHO: tema -> palavras-chave. PERGUNTA: tema -> perguntas (uma por round).
CARTAS = {
    "PALAVRA": {
        "Animais": ["Elefante", "Pinguim", "Girafa", "Tubarão", "Canguru", "Coruja", "Polvo", "Camaleão"],
        "Comidas": ["Pizza", "Sushi", "Feijoada", "Brigadeiro", "Pipoca", "Lasanha", "Açaí", "Coxinha"],
        "Lugares": ["Praia", "Hospital", "Escola", "Cinema", "Aeroporto", "Academia", "Shopping", "Cemitério"],
        "Profissões": ["Dentista", "Bombeiro", "Palhaço", "Astronauta", "Juiz", "Garçom", "Detetive", "Cozinheiro"],
        "Esportes": ["Futebol", "Surfe", "Boxe", "Xadrez", "Golfe", "Natação", "Skate", "Vôlei"],
    },
    "DESENHO": {
        "Transportes": ["Carro", "Helicóptero", "Bicicleta", "Navio", "Trem", "Balão", "Foguete", "Submarino"],
        "Casa": ["Geladeira", "Sofá", "Abajur", "Escada", "Chuveiro", "Relógio", "Janela", "Vaso de planta"],
        "Natureza": ["Vulcão", "Cachoeira", "Arco-íris", "Cacto", "Montanha", "Ilha", "Tornado", "Lua"],
        "Comidas": ["Melancia", "Cachorro-quente", "Bolo", "Sorvete", "Hambúrguer", "Banana", "Ovo frito", "Abacaxi"],
        "Fantasia": ["Dragão", "Sereia", "Fantasma", "Castelo", "Robô", "Alienígena", "Bruxa", "Unicórnio"],
    },
    "PERGUNTA": {
        "Idade": ["Com que idade você aprendeu a andar de bicicleta?",
                  "Qual a idade da pessoa mais velha que você conhece?",
                  "Que idade você tinha no seu melhor aniversário?",
                  "Com que idade você acha que vai se aposentar?",
                  "Qual idade você gostaria de ter para sempre?",
                  "Com que idade você teve o seu primeiro celular?",
                  "Qual idade você acha a melhor para casar?",
                  "Com que idade você tirou, ou quer tirar, a carteira de motorista?"],
        "Pessoas": ["Quem da mesa chegaria atrasado no próprio casamento?",
                    "Quem da mesa sobreviveria mais tempo numa ilha?",
                    "Quem da mesa fala mais alto?",
                    "Quem da mesa seria o pior colega de quarto?",
                    "Quem da mesa ganharia um reality show?",
                    "Quem da mesa seria o primeiro a morrer num filme de terror?",
                    "Quem da mesa gastaria o salário inteiro no primeiro dia?",
                    "Quem da mesa seria o melhor professor?"],
        "Corpo": ["Qual parte do corpo você mais machucou?",
                  "Qual parte do corpo você protegeria numa queda?",
                  "Onde dói quando você dorme errado?",
                  "Qual parte do corpo você mais gosta em você?",
                  "Qual parte do corpo você trocaria se pudesse?",
                  "Qual parte do corpo você mais usa no dia a dia?",
                  "Qual parte do corpo sente mais frio?",
                  "Em que parte do corpo você faria uma tatuagem?"],
        "Números": ["Quantas horas você dorme por noite?",
                    "Quantos países você já visitou?",
                    "Quantos contatos tem no seu celular, mais ou menos?",
                    "Quanto você pagaria no ingresso de um show?",
                    "Quantos copos de água você bebe por dia?",
                    "Quantas vezes por dia você olha o celular?",
                    "Quantos amigos próximos você tem?",
                    "Quantas horas por semana você passa nas redes sociais?"],
        "Lugares": ["Para onde você viajaria amanhã se pudesse?",
                    "Qual o lugar mais estranho onde você já dormiu?",
                    "Onde você estaria se não estivesse aqui agora?",
                    "Qual lugar da sua casa é o seu preferido?",
                    "Em que lugar você nunca moraria?",
                    "Que lugar você visitaria se ganhasse na loteria?",
                    "Onde foi, ou onde você gostaria que fosse, o seu primeiro emprego?",
                    "Que lugar da cidade você evita?"],
    },
}

# Dica do impostor que começa a rodada (Mal Dito e Fora do Esboço): uma palavra relacionada à palavra-chave.
# Ajuda a disfarçar sem entregar o segredo. No Sem Pé e no Caótico o impostor nem sabe que é: sem dica.
DICAS = {
    # Mal Dito
    "Elefante": "memória", "Pinguim": "gelo", "Girafa": "pescoço", "Tubarão": "barbatana", "Canguru": "bolsa",
    "Coruja": "noite", "Polvo": "tentáculos", "Camaleão": "disfarce",
    "Pizza": "forno", "Sushi": "arroz", "Feijoada": "sábado", "Brigadeiro": "festa", "Pipoca": "cinema",
    "Lasanha": "camadas", "Açaí": "tigela", "Coxinha": "salgado",
    "Praia": "areia", "Hospital": "plantão", "Escola": "recreio", "Cinema": "tela", "Aeroporto": "embarque",
    "Academia": "suor", "Shopping": "vitrine", "Cemitério": "silêncio",
    "Dentista": "sorriso", "Bombeiro": "sirene", "Palhaço": "nariz", "Astronauta": "gravidade", "Juiz": "martelo",
    "Garçom": "bandeja", "Detetive": "pista", "Cozinheiro": "panela",
    "Futebol": "gol", "Surfe": "onda", "Boxe": "luva", "Xadrez": "tabuleiro", "Golfe": "buraco",
    "Natação": "piscina", "Skate": "rodinhas", "Vôlei": "rede",
    # Fora do Esboço
    "Carro": "volante", "Helicóptero": "hélice", "Bicicleta": "pedal", "Navio": "âncora", "Trem": "trilho",
    "Balão": "fogo", "Foguete": "lançamento", "Submarino": "fundo do mar",
    "Geladeira": "gelado", "Sofá": "almofada", "Abajur": "luz", "Escada": "degrau", "Chuveiro": "banho",
    "Relógio": "ponteiro", "Janela": "vidro", "Vaso de planta": "terra",
    "Vulcão": "lava", "Cachoeira": "queda", "Arco-íris": "cores", "Cacto": "espinho", "Montanha": "pico",
    "Ilha": "mar", "Tornado": "vento", "Lua": "noite",
    "Melancia": "semente", "Cachorro-quente": "pão", "Bolo": "vela", "Sorvete": "casquinha",
    "Hambúrguer": "lanche", "Banana": "casca", "Ovo frito": "gema", "Abacaxi": "coroa",
    "Dragão": "fogo", "Sereia": "cauda", "Fantasma": "lençol", "Castelo": "torre", "Robô": "metal",
    "Alienígena": "disco voador", "Bruxa": "vassoura", "Unicórnio": "chifre",
}

# PERSONALIDADE: Tema Geral -> subgrupos -> identidades (lista do grupo).
TEMAS = {
    "Animais": {
        "Animais de estimação": ["Cachorro", "Gato", "Calopsita", "Peixe", "Hamster", "Coelho", "Tartaruga",
                                 "Papagaio"],
        "Animais selvagens": ["Leão", "Tubarão", "Urso", "Jacaré", "Lobo", "Tigre", "Gorila", "Águia"],
        "Animais fictícios": ["Dragão", "Unicórnio", "Fênix", "Pégaso", "Minotauro", "Grifo", "Kraken", "Hidra"],
    },
    "Cinema e TV": {
        "Heróis": ["Super-Homem", "Homem-Aranha", "Flash", "Mulher-Maravilha", "Homem de Ferro",
                   "Capitão América", "Thor", "Aquaman"],
        "Anti-heróis": ["Batman", "Wolverine", "Deadpool", "Venom", "Arlequina", "Jack Sparrow", "Mulher-Gato",
                        "John Wick"],
        "Vilões": ["Coringa", "Darth Vader", "Voldemort", "Thanos", "Loki", "Malévola", "Scar", "Bowser"],
        "Terror": ["Drácula", "Lobisomem", "Frankenstein", "Jason", "Chucky", "Pennywise", "Freddy Krueger",
                   "Samara"],
        "Infantil": ["Bob Esponja", "Mickey Mouse", "Shrek", "Buzz Lightyear", "Pikachu", "Peppa Pig",
                     "Scooby-Doo", "Patrick Estrela"],
    },
    "Comidas e bebidas": {
        "Fast food": ["Pizza", "Hambúrguer", "Batata frita", "Hot dog", "Nugget", "Pastel", "Coxinha", "Taco"],
        "Saudáveis": ["Brócolis", "Alface", "Suco verde", "Cenoura", "Maçã", "Castanha", "Salada", "Banana"],
        "Sobremesas": ["Brigadeiro", "Sorvete", "Pudim", "Milkshake", "Gelatina", "Torta de limão", "Brownie",
                       "Cocada"],
        "Bebidas alcoólicas": ["Cerveja", "Gin tônica", "Caipirinha", "Vinho", "Tequila", "Whisky", "Vodka", "Rum"],
    },
    "Objetos": {
        "Eletrônicos": ["Celular", "Televisão", "Computador", "Roteador", "Videogame", "Carregador",
                        "Fone de ouvido", "Tablet"],
        "Móveis": ["Cama", "Sofá", "Guarda-roupa", "Mesa", "Cadeira", "Escrivaninha", "Estante", "Poltrona"],
        "Ferramentas": ["Martelo", "Faca", "Tesoura", "Chave de fenda", "Alicate", "Furadeira", "Serrote",
                        "Trena"],
        "Banheiro": ["Espelho", "Escova de dente", "Sabonete", "Toalha", "Papel higiênico", "Pasta de dente",
                     "Xampu", "Pente"],
    },
    "Profissões": {
        "Humanas": ["Filósofo", "Psicólogo", "Advogado", "Historiador", "Sociólogo", "Professor", "Jornalista",
                    "Antropólogo"],
        "Exatas": ["Engenheiro", "Programador", "Contador", "Arquiteto", "Estatístico", "Físico", "Cientista",
                   "Matemático"],
        "Arte": ["Ator", "Músico", "Comediante", "Pintor", "Dançarino", "Escultor", "Fotógrafo", "Cantor"],
        "Saúde": ["Dentista", "Médico", "Veterinário", "Enfermeiro", "Fisioterapeuta", "Nutricionista",
                  "Farmacêutico", "Psiquiatra"],
    },
    "Diversos": {
        "Meios de transporte": ["Carro", "Bicicleta", "Avião", "Ônibus", "Trem", "Navio", "Motocicleta",
                                "Helicóptero"],
        "Esportes": ["Futebol", "Basquete", "Vôlei", "Tênis", "Natação", "Skate", "Surfe", "Corrida"],
        "Tecnologia": ["Computador", "Celular", "Robô", "Videogame", "Tablet", "Drone", "Smartwatch",
                       "Impressora 3D"],
        "Natureza e paisagens": ["Praia", "Montanha", "Floresta", "Cachoeira", "Deserto", "Vulcão", "Rio", "Ilha"],
        "Instrumentos musicais": ["Violão", "Guitarra", "Bateria", "Piano", "Flauta", "Violino", "Teclado",
                                  "Saxofone"],
    },
}

# Uma sala só: o notebook que roda o servidor é a mesa de um grupo.
LOCK = threading.Lock()
G = {}
A = {"grupos": {}, "jogos": []}     # o arquivo: {"grupos": {nome: [{nome, cor}]}, "jogos": [resumo de cada jogo]}


def zerar():
    """Mesa vazia. A versão `v` nunca volta atrás, senão um celular pode achar que já viu o estado novo."""
    v = G.get("v", 0)
    G.clear()
    G.update(v=v, fase="lobby", jogadores=[], prox_id=0, partida=0, historico=[],
             ultimos_impostores=[], prazo=None, grupo=None, arquivado=False, contato=time.time())
    limpar_partida()


def limpar_partida():
    G.update(modo=None, tema=None, rodada=0, pergunta=None, perguntas=[], perguntas_imp=[], pergunta_imp=None,
             identidades={}, impostores=[], votos={}, votos_escolha={}, ganhos=None, ordem=[], vez=0,
             nome_impostores="")


def nova_partida():
    """Revanche: mesma mesa, placar zerado, de volta ao lobby (dá para entrar ou remover gente)."""
    arquivar_jogo()
    jogadores, prox_id, grupo = G["jogadores"], G["prox_id"], G["grupo"]
    zerar()
    G.update(jogadores=[dict(j, pts=0) for j in jogadores], prox_id=prox_id, grupo=grupo)


def carregar_arquivo():
    try:
        A.update(json.loads(ARQUIVO.read_text(encoding="utf-8")))
    except (FileNotFoundError, ValueError):
        pass


def salvar_arquivo():
    tmp = ARQUIVO.with_suffix(".tmp")
    tmp.write_text(json.dumps(A, ensure_ascii=False), encoding="utf-8")
    tmp.replace(ARQUIVO)


def arquivar_jogo():
    """Guarda o jogo no histórico: placar, vencedor e cada partida. Vale para o jogo que chegou ao fim e
    para o que a mesa recomeçou ou esvaziou no meio (marcado como interrompido). Uma vez só por jogo."""
    if G["arquivado"] or not G["historico"]:
        return
    ranking = sorted(G["jogadores"], key=lambda j: -j["pts"])
    A["jogos"].append({
        "data": time.strftime("%d/%m/%Y %H:%M"), "grupo": G["grupo"], "terminado": G["fase"] == "fim",
        "vencedor": [j["nome"] for j in ranking if j["pts"] == ranking[0]["pts"]] if ranking else [],
        "placar": [{"nome": j["nome"], "cor": j["cor"], "pts": j["pts"]} for j in ranking],
        "partidas": G["historico"]})
    G["arquivado"] = True
    salvar_arquivo()


def carregar_grupo(nome):
    """Lobby: os nomes do grupo salvo viram vagas reservadas; cada celular toca no seu nome para entrar.
    Quem já entrou fica; nomes repetidos não duplicam."""
    ja = {j["nome"] for j in G["jogadores"]}
    for p in A["grupos"][nome]:
        if p["nome"] not in ja:
            G["jogadores"].append({"id": G["prox_id"], "nome": p["nome"], "cor": p["cor"], "pts": 0, "token": None})
            G["prox_id"] += 1
    G["jogadores"] = G["jogadores"][:MAX_JOGADORES]
    G["grupo"] = nome


def salvar():
    tmp = SALVO.with_suffix(".tmp")
    tmp.write_text(json.dumps(G, ensure_ascii=False), encoding="utf-8")
    tmp.replace(SALVO)                  # troca de uma vez: um desligamento no meio não corrompe o arquivo


def carregar():
    zerar()
    try:
        salvo = json.loads(SALVO.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return
    except ValueError:
        print(f"{SALVO.name} ilegível; começando com a mesa vazia")
        return
    if salvo.get("fase") not in FASES:                 # partida de uma versão antiga do jogo
        print(f"{SALVO.name} é de uma versão antiga; começando com a mesa vazia")
        return
    G.update(salvo)


def quem(token):
    """O id do dono deste token. O token é secreto: só o celular de cada jogador o conhece."""
    return next((j["id"] for j in G["jogadores"] if token and j["token"] == token), None)


def mesa_grande():
    """7 a 10 jogadores: 2 impostores e menos rodadas."""
    return len(G["jogadores"]) > UM_IMPOSTOR_ATE


def alvos(voto):
    """Em quem alguém votou, sempre como lista: 1 nome com 1 impostor, 2 com 2."""
    return [] if voto is None else voto if isinstance(voto, list) else [voto]


def pontos_pdf(comuns, votos, impostores):
    """A pontuação, igual em todos os modos: quem não é impostor ganha +1 por impostor acertado. Cada impostor:
    se a maioria votou nele, fica com 0; se enganou a maioria, ganha 2. Quem não votou conta como erro.
    (Com 2 impostores, o +1 de quem acerta o outro impostor entra em encerrar_votacao: até 3.)"""
    voto = lambda i: alvos(votos.get(str(i)))
    p = {i: len(set(voto(i)) & set(impostores)) for i in comuns}
    for imp in impostores:
        p[imp] = 0 if sum(1 for i in comuns if imp in voto(i)) * 2 > len(comuns) else 2
    return p


# Evento Caótico (manual v5): a pergunta da rodada, igual para todos e lida em voz alta; cada um responde
# como se fosse a sua palavra. Uma lista por rodada (até 3).
PERGUNTAS = [
    [   # Round 1: vibe e energia
        "Qual é a primeira coisa que passa pela sua cabeça assim que o seu dia começa?",
        "Como você descreveria o seu temperamento quando as coisas saem totalmente do seu controle?",
        "O que você costuma fazer para chamar a atenção de todo mundo quando sente que está sendo ignorado?",
        "Se você entrasse em uma briga de bar ou de trânsito, qual seria o seu papel nessa confusão?",
        "Qual é o seu maior truque ou habilidade secreta que quase ninguém imagina que você tem?",
        "Como você se comporta quando te colocam em um ambiente chique e cheio de frescura?",
        "Se você fosse transformado em um ritmo musical, que tipo de som você seria e por quê?",
        "O que você faz para recuperar as suas energias quando sente que está operando no limite?",
        "Como você reage quando alguém que você não gosta tenta se aproximar de você?",
        "Se você pudesse escolher qualquer cor para representar o seu humor atual, qual seria e por que ela combina com você?",
    ],
    [   # Round 2: rotina e espaço
        "Quem é a pessoa ou criatura mais insuportável com quem você é obrigado a lidar na sua rotina?",
        "Como é a descrição do ambiente perfeito onde você se sente mais confortável e útil?",
        "Qual é o maior orgulho, benefício ou utilidade que você traz para a vida das pessoas ao seu redor?",
        "Qual é o seu maior motivo para reclamar ou ficar emburrado em uma segunda-feira de manhã?",
        "Se você sumisse misteriosamente por 24 horas, quem seria a primeira pessoa ou coisa a notar a sua falta?",
        "O que você costuma fazer para passar o tempo quando não tem absolutamente nada para fazer?",
        "As pessoas costumam te procurar mais quando estão com um problema sério ou quando querem apenas se divertir?",
        "Como é a sua relação com a sujeira, a bagunça ou o caos ao seu redor?",
        "Qual é a pior parte do lugar ou do espaço geográfico onde você é obrigado a passar a maior parte do tempo?",
        "Se o seu dia a dia virasse um filme de cinema, qual seria o gênero desse filme (terror, comédia, drama, ação)?",
    ],
    [   # Round 3: crise ou absurdas
        "Se alguém tentar te agredir, te quebrar ou te machucar, o que acontece com você e com o agressor?",
        "O que você gostaria que estivesse escrito no seu texto de despedida ou monumento final para o mundo?",
        "Um desastre terrível aconteceu no seu local atual agora. Qual é o seu plano de fuga para sobreviver?",
        "Se você fosse preso por cometer um crime hoje, qual seria o motivo provável da sua prisão?",
        "Se você pudesse banir uma única coisa, objeto ou comportamento do planeta Terra para sempre, o que seria?",
        "Se você fosse enviado para o espaço sideral e ficasse preso lá, qual seria a sua maior saudade da Terra?",
        "Um cientista maluco quer te clonar ou fazer cópias de você. O mundo seria um lugar melhor ou pior com vários de você por aí?",
        "Se você pudesse lançar uma maldição eterna em quem te trata mal, o que essa maldição faria com a pessoa?",
        "Se você fosse esquecido ou abandonado em uma ilha deserta, qual objeto ou ferramenta você gostaria de ter com você?",
        "Qual segredo terrível sobre você ou sobre o seu passado faria as pessoas se afastarem se descobrissem?",
    ],
]


def sortear_impostores():
    """1 impostor de 4 a 6 jogadores, 2 de 7 a 10. Evita repetir quem foi impostor na partida anterior."""
    ids = [j["id"] for j in G["jogadores"]]
    k = 1 if len(ids) <= UM_IMPOSTOR_ATE else 2
    candidatos = [i for i in ids if i not in G["ultimos_impostores"]]
    impostores = random.sample(candidatos if len(candidatos) >= k else ids, k)
    G.update(impostores=impostores, ultimos_impostores=impostores)
    return impostores, [i for i in ids if i not in impostores]


def distribuir_carta(modo, tema):
    """PALAVRA, PERGUNTA, DESENHO: todos com a mesma palavra-chave (ou as mesmas perguntas); os impostores
    ficam só com o tema. O `item` das identidades é o que aparece na revelação do resultado."""
    impostores, comuns = sortear_impostores()
    if modo == "PERGUNTA":
        G["perguntas"], item = random.sample(CARTAS[modo][tema], rounds()), "sabia as perguntas"
    else:
        item = random.choice(CARTAS[modo][tema])
    if modo == "PERGUNTA":      # os impostores recebem OUTRA pergunta do tema, a mesma para os dois, a cada rodada
        G["perguntas_imp"] = random.sample([q for q in CARTAS[modo][tema] if q not in G["perguntas"]], rounds())
    G["identidades"] = {str(i): {"item": item, "grupo": tema} for i in comuns}
    G["identidades"].update({str(i): {"item": "outra pergunta" if modo == "PERGUNTA" else "só sabia o tema",
                                      "grupo": tema} for i in impostores})
    G["tema"] = tema


def sortear_itens(itens, quantos):
    """Itens diferentes enquanto der; se o grupo for maior que a lista, repete."""
    return random.sample(itens, quantos) if quantos <= len(itens) else [random.choice(itens) for _ in range(quantos)]


def distribuir_identidades(tema_nome):
    """PERSONALIDADE (Evento Caótico, manual v5): os inocentes recebem palavras diferentes de um subgrupo;
    cada impostor, uma palavra de outro subgrupo (com 2 impostores, um subgrupo diferente para cada)."""
    subgrupos = TEMAS[tema_nome]
    impostores, comuns = sortear_impostores()
    nomes = random.sample(list(subgrupos), 1 + len(impostores))    # o primeiro é o dos inocentes
    identidades = {str(i): {"item": item, "grupo": nomes[0]}
                   for i, item in zip(comuns, sortear_itens(subgrupos[nomes[0]], len(comuns)))}
    for i, grupo in zip(impostores, nomes[1:]):
        identidades[str(i)] = {"item": random.choice(subgrupos[grupo]), "grupo": grupo}
    G.update(tema=tema_nome, identidades=identidades)


def nomes_dos_impostores():
    return " e ".join(j["nome"] for j in G["jogadores"] if j["id"] in G["impostores"])


def palavra_chave():
    """O que os impostores não sabiam: a palavra (PALAVRA/DESENHO) ou as identidades deles (PERSONALIDADE)."""
    if G["modo"] in ("PALAVRA", "DESENHO"):
        return next(v["item"] for k, v in G["identidades"].items() if int(k) not in G["impostores"])
    if G["modo"] == "PERGUNTA":
        return G["tema"]
    return " e ".join(G["identidades"][str(i)]["item"] for i in G["impostores"])


def votos_nos_impostores():
    return sum(1 for v in G["votos"].values() for a in alvos(v) if a in G["impostores"])


def rounds():
    """Manual novo, os 4 modos: 3 rodadas com 4 a 6 jogadores, 2 com 7 a 10."""
    return 2 if mesa_grande() else 3


def dica():
    """A palavra relacionada à palavra-chave (Mal Dito e Fora do Esboço)."""
    return DICAS.get(palavra_chave())


def iniciar_partida(modo, tema):
    G["partida"] += 1
    G["modo"] = modo
    if modo == "PERSONALIDADE":
        distribuir_identidades(tema)
    else:
        distribuir_carta(modo, tema)
    G["votos"], G["ganhos"] = {}, None
    G["rodada"] = 0
    proximo_round()


def sortear_ordem():
    """O app sorteia quem começa; depois segue a ordem de entrada na mesa, em roda."""
    ids = [j["id"] for j in G["jogadores"]]
    k = random.randrange(len(ids))
    G["ordem"], G["vez"] = ids[k:] + ids[:k], 0


def proximo_round():
    G["rodada"] += 1
    G["pergunta"] = (random.choice(PERGUNTAS[G["rodada"] - 1]) if G["modo"] == "PERSONALIDADE"
                     else G["perguntas"][G["rodada"] - 1] if G["modo"] == "PERGUNTA" else None)
    G["pergunta_imp"] = G["perguntas_imp"][G["rodada"] - 1] if G["modo"] == "PERGUNTA" else None
    G["fase"] = "pergunta"
    sortear_ordem()
    G["prazo"] = time.time() + TEMPO_VEZ


def passar_vez():
    """Pronto (ou acabou o minuto): a vez passa para o próximo; depois do último jogador, a rodada termina.
    Vale para os 4 modos (no Fora do Esboço, cada um faz um traço contínuo, com até 1 minuto)."""
    if G["vez"] + 1 < len(G["ordem"]):
        G["vez"] += 1
        G["prazo"] = time.time() + TEMPO_VEZ
    else:
        fim_do_round()


def fim_do_round():
    if G["rodada"] < rounds():
        proximo_round()
    else:
        G["fase"], G["prazo"] = "votacao", time.time() + TEMPO_VOTACAO     # debate e votação juntos


def esvaziar_sala():
    arquivar_jogo()
    zerar()


def sala_parada():
    """Ninguém da sala dá sinal de vida: o jogo ficou para trás (todos fecharam a página, ou trocaram de grupo)."""
    return bool(G["jogadores"]) and time.time() - G["contato"] > SALA_PARADA


def tick():
    """Os tempos que andam sozinhos: a vez de cada um, o cronômetro da rodada (desenho, Evento Caótico) e o
    debate com votação, que fecha com os votos que vieram. Roda a cada pedido (os celulares perguntam o
    estado a cada ~1 s), então o jogo anda mesmo sem a mesa. Devolve se mudou algo."""
    if not G["jogadores"]:              # sala vazia não está abandonada: o relógio só corre com gente dentro
        G["contato"] = time.time()      # (senão o 1º a entrar, dias depois, seria tirado pelo 2º pedido)
    if G["jogadores"] and time.time() - G["contato"] > SALA_ABANDONADA:     # senão, ninguém mais entraria
        esvaziar_sala()
        G["v"] += 1
        return True
    if G["fase"] not in ("pergunta", "votacao") or not G["prazo"] or time.time() < G["prazo"]:
        return False
    if G["fase"] == "votacao":
        encerrar_votacao()
    else:
        passar_vez()
    G["v"] += 1
    return True


def encerrar_votacao():
    grupo_de = {int(k): v["grupo"] for k, v in G["identidades"].items() if int(k) not in G["impostores"]}
    ganhos = pontos_pdf(grupo_de, G["votos"], G["impostores"])
    for imp in G["impostores"]:                 # com 2 impostores: +1 para o impostor que acertou o outro
        ganhos[imp] += sum(1 for o in G["impostores"] if o != imp and o in alvos(G["votos"].get(str(imp))))
    for j in G["jogadores"]:
        j["pts"] += ganhos.get(j["id"], 0)
    G["ganhos"] = {str(k): n for k, n in ganhos.items()}       # chaves em texto, como ficam no sala.json
    G["nome_impostores"] = nomes_dos_impostores()              # o nome fica, mesmo que o impostor saia da sala
    G["historico"].append({"partida": G["partida"], "modo": G["modo"], "tema": G["tema"],
                           "impostor": nomes_dos_impostores(), "identidade": palavra_chave(),
                           "votos_nele": votos_nos_impostores()})
    G["fase"] = "fim" if any(j["pts"] >= META for j in G["jogadores"]) else "resultado"
    G["prazo"] = None
    if G["fase"] == "fim":
        arquivar_jogo()


def temas_de(modo):
    return list(TEMAS if modo == "PERSONALIDADE" else CARTAS[modo])


def modo_anterior():
    """O modo da última partida deste jogo: não pode repetir em seguida."""
    return G["historico"][-1]["modo"] if G["historico"] else None


def opcoes():
    """O que está em votação agora: os modos (menos o da partida anterior), ou os temas do modo que ganhou."""
    if G["fase"] == "modo":
        return [m for m in MODOS if m != modo_anterior()]
    return temas_de(G["modo"]) if G["fase"] == "tema" else []


def abrir_escolha():
    limpar_partida()
    G["fase"], G["prazo"] = "modo", None


def voltar_ao_lobby():
    """Faltou gente: os jogadores e o placar ficam, e quem chegar entra na sala para o jogo continuar."""
    limpar_partida()
    G["fase"], G["prazo"] = "lobby", None


def encerrar_escolha():
    """Fecha a votação de modo ou de tema: ganha o mais votado; empate (ou ninguém votou) é sorteado."""
    contagem = {o: 0 for o in opcoes()}
    for o in G["votos_escolha"].values():
        contagem[o] += 1
    maior = max(contagem.values())
    vencedor = random.choice([o for o, n in contagem.items() if n == maior])
    G["votos_escolha"] = {}
    if G["fase"] == "modo":
        G["modo"], G["fase"] = vencedor, "tema"
    else:
        iniciar_partida(G["modo"], vencedor)


def cores_livres():
    usadas = {j["cor"] for j in G["jogadores"]}
    return [[c, n] for c, n in CORES.items() if c not in usadas]


def visao(eu_id, mesa=False):
    """O estado como ESTE jogador (ou a mesa) pode ver. Cada celular só recebe a própria identidade,
    e nunca a informação de quem é o impostor — nem o impostor sabe. A mesa fica à vista de todos:
    mostra o tema e a pergunta, nunca as identidades."""
    fase = G["fase"]
    d = {"v": G["v"], "fase": fase, "partida": G["partida"], "rodada": G["rodada"], "rounds": rounds(),
         "meta": META, "mesa": mesa, "modo": G["modo"], "tema": G["tema"],
         "jogadores": [{"id": j["id"], "nome": j["nome"], "cor": j["cor"], "pts": j["pts"],
                        "votou": str(j["id"]) in (G["votos"] if fase == "votacao" else G["votos_escolha"])}
                        | ({"reservado": True} if j["token"] is None else {})
                       for j in G["jogadores"]],
         "eu": eu_id, "cores_livres": cores_livres(), "opcoes": opcoes(), "min_jogadores": MIN_JOGADORES,
         "max_jogadores": MAX_JOGADORES, "um_impostor_ate": UM_IMPOSTOR_ATE,
         "qtd_impostores": 1 if len(G["jogadores"]) <= UM_IMPOSTOR_ATE else 2}
    d["grupo"] = G["grupo"]
    if sala_parada():
        d["parada"] = True
    if fase == "lobby":
        d["grupos"] = sorted(A["grupos"])
    if fase == "pergunta":
        d["ordem"], d["vez"] = G["ordem"], G["vez"]
        if eu_id == G["ordem"][0] and eu_id in G["impostores"] and G["modo"] in ("PALAVRA", "DESENHO"):
            d["dica"] = dica()      # o impostor que começa; no Caótico e no Sem Pé ele nem sabe que é impostor
    if mesa:
        d["url"] = url_da_sala()
    if G["prazo"]:
        d["restam"] = max(0, round(G["prazo"] - time.time()))
    if fase in ("pergunta", "votacao") and G["modo"] == "PERSONALIDADE":
        d["pergunta"] = G["pergunta"] if fase == "pergunta" else None      # pergunta aberta: todos veem e leem
        minha = G["identidades"].get(str(eu_id)) if eu_id is not None else None
        if minha:
            d["identidade"], d["subtema"] = minha["item"], minha["grupo"]
    elif fase in ("pergunta", "votacao") and str(eu_id) in G["identidades"]:
        if G["modo"] == "PERGUNTA":    # Sem Pé nem Cabeça (manual v5): o impostor recebe outra pergunta, a mesma
            d["identidade"] = G["pergunta_imp"] if eu_id in G["impostores"] else G["pergunta"]   # dos 2, sem saber
        elif eu_id in G["impostores"]:
            d["impostor"] = True                       # só o tema; a mesa e quem está de fora não chegam aqui
        else:
            d["identidade"] = G["identidades"][str(eu_id)]["item"]
    if fase in ("resultado", "fim") and G["ganhos"]:
        d["resultado"] = {
            "impostor": G["nome_impostores"], "impostores": G["impostores"], "ganhos": G["ganhos"],
            "identidades": {k: v for k, v in G["identidades"].items()},
            "votos_nele": votos_nos_impostores(),
            "palavra": palavra_chave(), "perguntas": G["perguntas"], "perguntas_imp": G["perguntas_imp"],
        }
    if fase == "fim":
        d["historico"] = G["historico"]
    return d


def acao(nome, dados, eu, mesa=False):
    """Muta o jogo. `eu` é o jogador que pediu, já identificado pelo token — nunca um id vindo do corpo.
    O jogo roda só com os celulares: qualquer jogador da sala conduz (começar, fechar votação, próxima...).
    A mesa (`mesa`) é opcional: uma tela para projetar, com os mesmos controles.
    Ação fora de hora (toque duplo, tela atrasada) é ignorada.
    Devolve o que o cliente precisa saber agora (ex.: o token de quem entrou)."""
    fase = G["fase"]
    reservadas = [j for j in G["jogadores"] if j["token"] is None]
    if nome == "entrar":                # o cadastro: nome e cor, ou tocar no seu nome de um grupo salvo
        if fase != "lobby":
            return {"erro": "partida em andamento"}
        if "vaga" in dados:             # dois celulares tocam no mesmo nome: só o primeiro fica com a vaga
            vaga = next((j for j in reservadas if j["id"] == dados["vaga"]), None)
            if vaga is None:
                return {"erro": "esse nome já foi escolhido"}
            vaga["token"] = secrets.token_urlsafe(16)
            G["v"] += 1
            return {"token": vaga["token"]}
        if len(G["jogadores"]) >= MAX_JOGADORES:
            return {"erro": f"a sala já está completa ({MAX_JOGADORES} jogadores)"}
        livres = [c for c, _ in cores_livres()]
        cor = dados.get("cor") if dados.get("cor") in livres \
            else random.choice(livres or list(CORES))      # sem escolha: sorteia entre as livres (16 pinos, máximo 10)
        jid, token = G["prox_id"], secrets.token_urlsafe(16)
        nome_j = str(dados.get("nome") or "").strip()[:16] or CORES[cor]
        if nome_j in [j["nome"] for j in G["jogadores"]]:       # mais de 8: "Vermelho 9"
            nome_j = f"{nome_j[:13]} {jid + 1}"
        G["jogadores"].append({"id": jid, "nome": nome_j, "cor": cor, "pts": 0, "token": token})
        G["prox_id"] += 1
        G["v"] += 1
        return {"token": token}
    if nome == "carregar_grupo" and fase == "lobby" and dados.get("nome") in A["grupos"]:
        carregar_grupo(dados["nome"])   # vale também no cadastro, antes de ter token ("ou carregue um grupo salvo")
        G["v"] += 1
        return {}
    if nome == "esvaziar" and eu is None and not mesa and sala_parada():
        esvaziar_sala()                 # a sala ficou para trás: quem chega recomeça, sem precisar da mesa
        G["v"] += 1
        return {}
    if not mesa and eu is None:
        return {"erro": "jogador desconhecido"}
    n = len(G["jogadores"])
    pode_comecar = fase == "lobby" and n >= MIN_JOGADORES and not reservadas
    if nome == "comecar" and pode_comecar:
        abrir_escolha()
    elif nome == "remover" and fase == "lobby" and dados.get("id") != eu:
        G["jogadores"] = [j for j in G["jogadores"] if j["id"] != dados.get("id")]
    elif not mesa and nome == "sair" and fase in ("lobby", "modo", "tema", "resultado", "fim"):
        G["jogadores"] = [j for j in G["jogadores"] if j["id"] != eu]     # fora da partida; no meio, o botão some
        G["votos_escolha"].pop(str(eu), None)
        if not G["jogadores"]:          # o último saiu: a sala volta a ficar livre
            esvaziar_sala()
        elif len(G["jogadores"]) < MIN_JOGADORES and fase in ("modo", "tema"):      # não dá para jogar
            voltar_ao_lobby()
        elif fase in ("modo", "tema") and G["votos_escolha"] and len(G["votos_escolha"]) >= n - 1:
            encerrar_escolha()
    elif mesa and nome == "apagar_grupo" and dados.get("nome") in A["grupos"]:
        del A["grupos"][dados["nome"]]
        salvar_arquivo()
    elif nome == "salvar_grupo" and str(dados.get("nome") or "").strip() \
            and fase in ("lobby", "resultado", "fim") and G["jogadores"]:
        G["grupo"] = str(dados["nome"]).strip()[:24]
        A["grupos"][G["grupo"]] = [{"nome": j["nome"], "cor": j["cor"]} for j in G["jogadores"]]
        salvar_arquivo()
    elif not mesa and nome == "escolher" and fase in ("modo", "tema") and dados.get("opcao") in opcoes():
        G["votos_escolha"][str(eu)] = dados["opcao"]
        if len(G["votos_escolha"]) >= n:
            encerrar_escolha()
    elif nome == "fechar" and fase in ("modo", "tema"):     # um celular sumiu: decide com o que veio
        encerrar_escolha()
    elif nome == "carta" and (fase == "modo" or pode_comecar) and dados.get("modo") in (*MODOS, "ALEATORIO"):
        # um jogador leu o QR de uma carta física (ou tocou em Aleatório): escolhe o modo e o tema segue votado.
        # No lobby, com todo mundo cadastrado, a carta já começa a partida. O modo da partida anterior não repete.
        if dados["modo"] == modo_anterior():
            return {"erro": f"{NOME_MODO[dados['modo']]} foi o modo da última partida. Escolham outro."}
        if fase == "lobby":
            abrir_escolha()
        G["modo"] = dados["modo"] if dados["modo"] in MODOS else random.choice([m for m in MODOS if m != modo_anterior()])
        G["votos_escolha"], G["fase"] = {}, "tema"
    elif mesa and nome == "tema" and fase in ("modo", "tema"):      # a mesa decide direto (pode até repetir)
        modo = dados.get("modo") if dados.get("modo") in MODOS else random.choice([m for m in MODOS if m != modo_anterior()])
        temas = temas_de(modo)
        iniciar_partida(modo, dados.get("tema") if dados.get("tema") in temas else random.choice(temas))
    elif nome == "pronto" and fase == "pergunta" \
            and dados.get("vez") == G["vez"] and (mesa or eu == G["ordem"][G["vez"]]):
        passar_vez()                    # o jogador da vez (ou a mesa); a vez vem junto, contra toque duplo
    elif nome == "avancar" and fase == "pergunta":       # encerra a rodada (ou o desenho) sem esperar
        fim_do_round()
    elif not mesa and nome == "voto" and fase == "votacao" \
            and 1 <= len(set(alvos(dados.get("em")))) == len(alvos(dados.get("em"))) <= len(G["impostores"]) \
            and all(a in [j["id"] for j in G["jogadores"] if j["id"] != eu] for a in alvos(dados["em"])):
        G["votos"][str(eu)] = alvos(dados["em"])        # até 1 nome por impostor, sem repetir e sem votar em si
        if len(G["votos"]) >= n:
            encerrar_votacao()
    elif nome == "fechar" and fase == "votacao":        # um celular sumiu: decide com os votos que vieram
        encerrar_votacao()
    elif nome == "proxima" and fase == "resultado":
        if n < MIN_JOGADORES:           # saiu gente no resultado: chama mais gente antes de seguir
            voltar_ao_lobby()
        else:
            abrir_escolha()
    elif nome == "nova_partida" and fase != "lobby":     # revanche, ou recomeçar no meio
        nova_partida()
    elif nome == "esvaziar" and mesa:
        esvaziar_sala()
    else:
        return {}
    G["v"] += 1
    return {}


class Sala(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(AQUI), **kw)

    def mesa(self):
        """A tela da mesa pede pelo cabeçalho. Com SENHA_MESA (nuvem), vale quem sabe a senha;
        sem ela, só o próprio notebook. Atrás de um túnel da Cloudflare todo pedido chega de localhost,
        mas com o Cf-Connecting-Ip: isso denuncia que veio de fora."""
        if self.headers.get("X-Mesa") != "1":
            return False
        if SENHA_MESA:
            return secrets.compare_digest(self.headers.get("X-Senha", "").encode(), SENHA_MESA.encode())
        return self.client_address[0] in LOCAIS and "Cf-Connecting-Ip" not in self.headers

    def responder(self, obj, tipo="application/json"):
        corpo = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        caminho = self.path.split("?")[0]
        if caminho == "/api/estado":
            with LOCK:
                if tick():
                    salvar()
                eu = quem(self.headers.get("X-Token"))
                if eu is not None or self.mesa():
                    G["contato"] = time.time()
                return self.responder(visao(eu, self.mesa()))
        if caminho == "/api/arquivo":       # histórico e grupos salvos: só nomes e pontos, nada secreto
            with LOCK:
                return self.responder({"grupos": sorted(A["grupos"]), "jogos": A["jogos"]})
        if caminho == "/qr.svg":
            if segno is None:
                return self.send_error(404)
            return self.responder(segno.make(url_da_sala()).svg_inline(scale=6, dark="#0b0916",
                                  light="#ffffff", border=2, omitsize=True).encode(), "image/svg+xml")
        arquivo = caminho.lstrip("/")
        if arquivo in ("", "mesa") or arquivo.startswith("carta/"):   # carta/MODO/Tema: QR da carta física         # a mesa é a mesma página; o app.js vê o caminho e troca de modo
            arquivo = "index.html"
        if arquivo not in PUBLICOS:
            return self.send_error(404)
        self.path = "/" + arquivo
        return super().do_GET()

    def do_POST(self):
        try:
            dados = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except ValueError:
            dados = None
        if not isinstance(dados, dict):
            return self.send_error(400)
        token, mesa = self.headers.get("X-Token"), self.mesa()
        with LOCK:
            tick()
            if quem(token) is not None or mesa:
                G["contato"] = time.time()
            extra = acao(self.path.rsplit("/", 1)[-1], dados, quem(token), mesa)
            salvar()
            resposta = visao(quem(extra.get("token", token)), mesa)    # removido ou mesa esvaziada: ninguém
            resposta.update(extra)
        self.responder(resposta)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")   # inclusive app.js: depois de atualizar o jogo, ninguém fica com o velho
        super().end_headers()

    def log_message(self, *a):
        pass


def ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))          # não envia nada, só descobre a interface de saída
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


URL_PUBLICA = os.environ.get("URL_PUBLICA")   # na nuvem (ex.: https://x.squareweb.app)


def url_da_sala():
    return URL_PUBLICA.rstrip("/") + "/" if URL_PUBLICA else f"http://{ip_local()}:{PORTA}/"


def _jogar_ate_votacao(tema="Objetos"):
    acao("tema", {"modo": "PERSONALIDADE", "tema": tema}, None, mesa=True)
    while G["fase"] == "pergunta":
        acao("avancar", {}, None, mesa=True)


def _teste():
    global SALVO, ARQUIVO
    SALVO = Path(tempfile.mkdtemp()) / "sala.json"
    ARQUIVO = SALVO.with_name("arquivo.json")
    A.update(grupos={}, jogos=[])
    zerar()

    # --- pontuação: igual em todos os modos ---
    assert pontos_pdf([1, 2, 3], {"1": 0, "2": 0, "3": 1}, [0]) == {1: 1, 2: 1, 3: 0, 0: 0}, "maioria acertou"
    assert pontos_pdf([1, 2, 3], {"1": 0, "2": 3, "3": 1}, [0]) == {1: 1, 2: 0, 3: 0, 0: 2}, "maioria errou"
    assert pontos_pdf([1, 2, 3, 4], {"1": 0, "2": 0}, [0])[0] == 2, "metade não é maioria"

    # --- 2 impostores (0 e 9): cada um vota em 1; cada impostor perde se a maioria votou nele ---
    comuns4 = [1, 2, 3, 4]
    assert pontos_pdf(comuns4, {"1": 0, "2": 0, "3": 0, "4": 9}, [0, 9]) == {1: 1, 2: 1, 3: 1, 4: 1, 0: 0, 9: 2}
    assert pontos_pdf(comuns4, {"1": 0, "2": 0, "3": 9, "4": 9}, [0, 9]) == {1: 1, 2: 1, 3: 1, 4: 1, 0: 2, 9: 2}
    # com 2 votos cada: +1 por impostor acertado
    assert pontos_pdf(comuns4, {"1": [0, 9], "2": [0, 9], "3": [0, 2], "4": [1, 2]}, [0, 9]) \
        == {1: 2, 2: 2, 3: 1, 4: 0, 0: 0, 9: 2}, "acertou os dois: +2"
    assert pontos_pdf([1, 2, 3], {"1": 0, "2": 0, "3": 0}, [0]) == {1: 1, 2: 1, 3: 1, 0: 0}, \
        "todos acertaram: cada um +1 (não +2, como na regra antiga do Evento Caótico)"

    # --- conteúdo: toda palavra tem dica; o Sem Pé nem Cabeça tem perguntas para 3 rodadas ---
    sem_dica = [x for m in ("PALAVRA", "DESENHO") for t in CARTAS[m] for x in CARTAS[m][t] if x not in DICAS]
    assert not sem_dica, f"sem dica: {sem_dica}"
    assert all(len(q) >= 6 for q in CARTAS["PERGUNTA"].values()), "3 para os inocentes + 3 para os impostores"

    # --- entrada: cor, nome, máximo de 10 ---
    tokens = [acao("entrar", {"nome": n, "cor": c}, None)["token"]      # cores fixas: o sorteio não pode pegar o rosa
              for n, c in zip(("Ana", "Bruno", "Caio", "Duda"), ("#d34448", "#0068de", "#fffc5c", "#006b35"))]
    t5 = acao("entrar", {"nome": "", "cor": "#ffb0b0"}, None)["token"]
    assert G["jogadores"][-1]["cor"] == "#ffb0b0" and G["jogadores"][-1]["nome"] == "Rosa", "sem nome vira a cor"
    assert len({j["cor"] for j in G["jogadores"]}) == 5, "cada um com a cor de um peão"
    for k in range(5):
        acao("entrar", {"nome": f"Extra{k}"}, None)
    assert "erro" in acao("entrar", {"nome": "Onze"}, None) and len(G["jogadores"]) == 10, "máximo de 10"
    sorteadas = set()
    for _ in range(30):                            # sem escolher, a cor é sorteada entre as livres
        zerar(); acao("entrar", {"nome": "X"}, None); sorteadas.add(G["jogadores"][0]["cor"])
    assert len(sorteadas) > 1, "cor sorteada, não sempre a primeira"

    # --- sem mesa: qualquer jogador da sala conduz ---
    zerar()
    tokens = [acao("entrar", {"nome": n}, None)["token"] for n in ("Ana", "Bruno", "Caio")]
    acao("comecar", {}, 0)
    assert G["fase"] == "lobby", "só começa com 4 ou mais"
    tokens.append(acao("entrar", {"nome": "Duda"}, None)["token"])
    t5 = acao("entrar", {"nome": "", "cor": "#ffb0b0"}, None)["token"]
    assert acao("comecar", {}, None) == {"erro": "jogador desconhecido"}, "quem não entrou não conduz"
    acao("remover", {"id": 4}, 4)
    assert len(G["jogadores"]) == 5, "ninguém se remove pelo remover (é pelo Sair)"
    acao("remover", {"id": 4}, 0)
    assert quem(t5) is None, "um jogador tira da sala quem sumiu"
    acao("entrar", {"nome": "Eva"}, None)
    acao("sair", {}, 5)
    assert [j["nome"] for j in G["jogadores"]] == ["Ana", "Bruno", "Caio", "Duda"], "Sair, no lobby"
    acao("comecar", {}, 1)
    assert G["fase"] == "modo" and G["votos_escolha"] == {}, "um jogador começa, sem a mesa"

    # --- votação do modo e do tema ---
    acao("escolher", {"opcao": "DESENHO"}, 0)
    acao("escolher", {"opcao": "DESENHO"}, 0)                 # toque duplo: continua um voto só
    acao("escolher", {"opcao": "XADREZ"}, 1)                  # opção que não existe é ignorada
    acao("escolher", {"opcao": "DESENHO"}, None, mesa=True)   # a mesa não vota
    assert G["votos_escolha"] == {"0": "DESENHO"} and G["fase"] == "modo"
    assert [j["votou"] for j in visao(None, mesa=True)["jogadores"]] == [True, False, False, False]
    acao("escolher", {"opcao": "PALAVRA"}, 1)
    acao("escolher", {"opcao": "DESENHO"}, 2)
    acao("escolher", {"opcao": "PERGUNTA"}, 3)                 # todos votaram: DESENHO 2 x 1 x 1
    assert G["fase"] == "tema" and G["modo"] == "DESENHO" and visao(0)["opcoes"] == list(CARTAS["DESENHO"])
    acao("escolher", {"opcao": "Casa"}, 0)
    acao("escolher", {"opcao": "Lua"}, 1)                     # palavra, não tema: ignorado
    acao("fechar", {}, None, mesa=True)                       # um celular sumiu: fecha com o que veio
    assert G["fase"] == "pergunta" and G["modo"] == "DESENHO" and G["tema"] == "Casa"
    limpar_partida()
    G["fase"] = "modo"
    acao("fechar", {}, None, mesa=True)                       # ninguém votou: sorteia
    assert G["fase"] == "tema" and G["modo"] in MODOS
    G["fase"], G["partida"] = "tema", 0           # daqui em diante, como se fosse a primeira partida

    # --- 4 jogadores: 1 grupo + impostor, impostor de outro subgrupo e sem saber ---
    acao("tema", {"modo": "PERSONALIDADE", "tema": "Objetos"}, None, mesa=True)
    assert G["fase"] == "pergunta" and G["rodada"] == 1 and G["pergunta"] in PERGUNTAS[0], "Caótico: pergunta da rodada"
    ids = G["identidades"]
    assert len(G["impostores"]) == 1, "até 5 jogadores, 1 impostor"
    imp = G["impostores"][0]
    grupos_comuns = {v["grupo"] for k, v in ids.items() if int(k) != imp}
    assert len(grupos_comuns) == 1 and ids[str(imp)]["grupo"] not in grupos_comuns
    for j in G["jogadores"]:
        vj = visao(j["id"])
        assert vj["identidade"] == ids[str(j["id"])]["item"] and vj["subtema"] == ids[str(j["id"])]["grupo"]
        assert "impostor" not in vj and "resultado" not in vj, "ninguém recebe quem é o impostor, nem ele"
        assert all("token" not in x for x in vj["jogadores"]), "token de ninguém vaza no estado"
    vm = visao(None, mesa=True)
    assert "identidade" not in vm and vm["pergunta"] == G["pergunta"], "a mesa mostra a pergunta, nunca identidades"
    assert all(visao(j["id"])["pergunta"] == G["pergunta"] for j in G["jogadores"]), "a mesma pergunta para todos"
    assert "identidade" not in visao(None), "quem está de fora não vê nada"

    # --- Evento Caótico: em ordem, como os outros; o app decide quem responde, "Pronto" passa a vez ---
    ordem = G["ordem"]
    assert sorted(ordem) == [0, 1, 2, 3] and G["vez"] == 0 and round(G["prazo"] - time.time()) == TEMPO_VEZ
    assert rounds() == 3, "4 a 6 jogadores: 3 rodadas"
    assert "dica" not in visao(ordem[0]), "no Evento Caótico ninguém recebe dica (nem sabe que é impostor)"
    acao("pronto", {"vez": 0}, ordem[1])
    assert G["vez"] == 0, "só quem está na vez passa a vez"
    for k in range(4):
        acao("pronto", {"vez": k}, ordem[k])
    assert G["rodada"] == 2 and G["vez"] == 0 and G["pergunta"] in PERGUNTAS[1], "depois do último, próxima rodada"
    acao("sair", {}, 2)
    assert len(G["jogadores"]) == 4, "no meio da partida não dá para sair"
    G["prazo"] = time.time() - 1                   # acabou o minuto: passa sozinho
    assert tick() and G["vez"] == 1
    acao("avancar", {}, 0)
    assert G["rodada"] == 3
    acao("voto", {"em": 1}, 0)
    assert G["votos"] == {}, "voto antes da votação é ignorado"
    acao("avancar", {}, 0)                         # qualquer jogador encerra a rodada
    assert G["fase"] == "votacao" and round(G["prazo"] - time.time()) == TEMPO_VOTACAO, "debate e votação, 2 min"
    acao("voto", {"em": 0}, 0)
    assert G["votos"] == {}, "ninguém vota em si mesmo"
    outro = next(j["id"] for j in G["jogadores"] if j["id"] != imp)
    for j in G["jogadores"]:                       # todos votam no impostor; ele, em outro qualquer
        acao("voto", {"em": imp if j["id"] != imp else outro}, j["id"])
    assert G["fase"] == "resultado" and G["ganhos"][str(imp)] == 0
    assert all(G["ganhos"][str(j["id"])] == 1 for j in G["jogadores"] if j["id"] != imp), "acertou: +1"
    assert G["historico"][-1]["votos_nele"] == 3

    # --- o sala.json devolve exatamente o mesmo jogo ---
    salvar()
    antes = json.dumps(G, sort_keys=True)
    zerar()
    carregar()
    assert json.dumps(G, sort_keys=True) == antes and quem(tokens[0]) == 0

    # --- próxima partida: toque duplo não pula; impostor não repete ---
    acao("proxima", {}, None, mesa=True)
    acao("proxima", {}, None, mesa=True)
    assert G["fase"] == "modo" and G["identidades"] == {}
    acao("tema", {}, None, mesa=True)              # a mesa decide direto: modo e tema surpresa
    assert G["modo"] in MODOS and G["tema"] in (TEMAS if G["modo"] == "PERSONALIDADE" else CARTAS[G["modo"]]) and imp not in G["impostores"] and G["partida"] == 2
    assert acao("entrar", {"nome": "Atrasado"}, None)["erro"] == "partida em andamento"
    assert acao("voto", {"em": 1}, None) == {"erro": "jogador desconhecido"}

    # --- PALAVRA, PERGUNTA, DESENHO: palavra-chave para todos, o impostor só o tema ---
    for modo in ("PALAVRA", "PERGUNTA", "DESENHO"):
        limpar_partida()
        G["fase"] = "tema"
        acao("tema", {"modo": modo}, None, mesa=True)              # tema surpresa dentro do modo
        imp = G["impostores"][0]
        assert G["modo"] == modo and G["tema"] in CARTAS[modo] and G["rodada"] == 1
        vi = visao(imp)
        assert vi["tema"] == G["tema"]
        if modo == "PERGUNTA":                     # Sem Pé: outra pergunta, e ele não sabe que é o impostor
            assert "impostor" not in vi and vi["identidade"] == G["pergunta_imp"] != G["pergunta"]
        else:
            assert vi["impostor"] is True and "identidade" not in vi, "impostor não vê o segredo"
        comuns = [j["id"] for j in G["jogadores"] if j["id"] != imp]
        chaves = {visao(i)["identidade"] for i in comuns}
        assert len(chaves) == 1 and "impostor" not in visao(comuns[0]), "todos com a mesma palavra"
        if modo == "PERGUNTA":
            assert chaves == {G["pergunta"]} and G["pergunta"] in CARTAS[modo][G["tema"]]
        vm = visao(None, mesa=True)
        assert "identidade" not in vm and "impostor" not in vm and vm.get("pergunta") is None, "a mesa não vê a carta"
        assert "identidade" not in visao(None) and "impostor" not in visao(None)
        assert rounds() == 3, "4 a 6 jogadores: 3 rodadas, nos 4 modos"
        primeiro = G["ordem"][0]
        com_dica = primeiro == imp and modo != "PERGUNTA"
        assert visao(primeiro).get("dica") == (dica() if com_dica else None), "dica só p/ impostor que começa (e sabe)"
        if modo != "PERGUNTA":
            assert dica(), "toda palavra tem dica"
        # a vez de cada um: 1 min, "Pronto" passa a vez (no Fora do Esboço também)
        ordem = G["ordem"]
        assert G["vez"] == 0 and round(G["prazo"] - time.time()) == TEMPO_VEZ
        acao("pronto", {"vez": 0}, ordem[1])
        assert G["vez"] == 0, "só o jogador da vez (ou a mesa) passa a vez"
        acao("pronto", {"vez": 0}, ordem[0])
        acao("pronto", {"vez": 0}, ordem[0])
        assert G["vez"] == 1, "toque duplo no Pronto não pula o próximo"
        G["prazo"] = time.time() - 1           # acabou o minuto: passa sozinho
        assert tick() and G["vez"] == 2 and round(G["prazo"] - time.time()) == TEMPO_VEZ
        acao("pronto", {"vez": 2}, None, mesa=True)
        acao("pronto", {"vez": 3}, ordem[3])
        assert G["rodada"] == 2 and G["vez"] == 0, "depois do último, a próxima rodada"
        if modo == "PERGUNTA":                 # os impostores: outra pergunta, a mesma para os dois
            assert visao(imp)["identidade"] == G["pergunta_imp"] != G["pergunta"]
            assert G["pergunta_imp"] in CARTAS[modo][G["tema"]] and not set(G["perguntas_imp"]) & set(G["perguntas"])
        while G["fase"] == "pergunta":
            acao("pronto", {"vez": G["vez"]}, G["ordem"][G["vez"]])
        assert G["fase"] == "votacao" and G["rodada"] == 3
        antes = {j["id"]: j["pts"] for j in G["jogadores"]}
        for j in G["jogadores"]:                   # todos acertam: o impostor fica com 0
            acao("voto", {"em": imp if j["id"] != imp else comuns[0]}, j["id"])
        assert G["fase"] == "resultado"
        assert all(j["pts"] - antes[j["id"]] == (0 if j["id"] == imp else 1) for j in G["jogadores"])
        assert visao(imp)["resultado"]["palavra"] == palavra_chave()
        acao("proxima", {}, None, mesa=True)

    # --- 5 a 10 jogadores: 1 subgrupo de inocentes; 7 ou mais, 2 impostores isolados; máximo 10 ---
    for tamanho in range(5, 11):
        zerar()
        acao("quantidade", {"n": tamanho}, None, mesa=True)
        for k in range(tamanho):
            acao("entrar", {"nome": ""}, None)
        nomes = [j["nome"] for j in G["jogadores"]]
        assert len(G["jogadores"]) == tamanho and len(set(nomes)) == tamanho, "sem nome repetido depois de 8"
        acao("comecar", {}, None, mesa=True)
        for tema in TEMAS:
            G["fase"] = "tema"
            acao("tema", {"modo": "PERSONALIDADE", "tema": tema}, None, mesa=True)
            imps = G["impostores"]
            assert len(imps) == (1 if tamanho <= 6 else 2)
            comuns = [v for k, v in G["identidades"].items() if int(k) not in imps]
            grupos_imp = [G["identidades"][str(i)]["grupo"] for i in imps]
            assert len({v["grupo"] for v in comuns}) == 1, "inocentes num subgrupo só"
            assert len(set(grupos_imp)) == len(imps) and comuns[0]["grupo"] not in grupos_imp, \
                "cada impostor num subgrupo diferente, fora o dos inocentes"
            assert len({v["item"] for v in comuns}) == len(comuns), "inocentes com palavras diferentes"
            assert len({G["identidades"][str(i)]["item"] for i in imps}) == len(imps), "impostores: palavras diferentes"
            assert len(G["identidades"]) == tamanho
        G["fase"] = "tema"
        acao("tema", {"modo": "DESENHO"}, None, mesa=True)
        assert round(G["prazo"] - time.time()) == TEMPO_VEZ and rounds() == (3 if tamanho <= 6 else 2), \
            "desenho: 1 min por jogador, 3 ou 2 rodadas"
        G["fase"] = "tema"
        acao("tema", {"modo": "PALAVRA"}, None, mesa=True)
        imps = G["impostores"]
        assert all(visao(i)["impostor"] is True for i in imps)
        assert rounds() == (3 if tamanho <= 6 else 2), "Mal Dito: 3 rodadas até 6 jogadores, 2 com 7 ou mais"
        while G["fase"] == "pergunta":
            acao("avancar", {}, None, mesa=True)
        ids = [j["id"] for j in G["jogadores"]]
        if len(imps) == 2:                         # até 2 votos, em pessoas diferentes, nenhuma delas você
            quem_vota = next(i for i in ids if i not in imps)
            acao("voto", {"em": [imps[0], imps[0]]}, quem_vota)
            acao("voto", {"em": [imps[0], quem_vota]}, quem_vota)
            acao("voto", {"em": [imps[0], imps[1], ids[-1]]}, quem_vota)
            acao("voto", {"em": []}, quem_vota)
            assert G["votos"] == {}
        for j in G["jogadores"]:
            if j["id"] in imps[1:]:                # o 2º impostor vota só no 1º (pode votar em 1 só)
                alvo = [imps[0]]
            else:                                  # todos no 1º impostor e num inocente; o 1º impostor, em inocentes
                livres = [a for a in ids if a != j["id"] and a not in imps]
                alvo = ([imps[0]] if j["id"] != imps[0] else []) + livres
            acao("voto", {"em": alvo[:len(imps)]}, j["id"])
        assert G["fase"] == "resultado" and G["ganhos"][str(imps[0])] == 0
        assert all(G["ganhos"][str(i)] == 1 for i in ids if i not in imps), "acertou 1 impostor: +1"
        if len(imps) == 2:
            assert G["ganhos"][str(imps[1])] == 3, "escapou (+2) e acertou o outro impostor (+1)"
            assert " e " in visao(None, mesa=True)["resultado"]["impostor"]

    # --- fim de jogo e revanche ---
    acao("proxima", {}, None, mesa=True)
    _jogar_ate_votacao()
    G["jogadores"][0]["pts"] = META
    acao("fechar", {}, None, mesa=True)
    assert G["fase"] == "fim" and "historico" in visao(None, mesa=True)
    acao("nova_partida", {}, None, mesa=True)
    assert G["fase"] == "lobby" and G["partida"] == 0 and all(j["pts"] == 0 for j in G["jogadores"])
    v = G["v"]
    acao("esvaziar", {}, None, mesa=True)
    assert G["jogadores"] == [] and G["v"] > v, "a versão nunca volta atrás"

    # --- grupo salvo: salva a turma; depois, carregar vira vagas e cada um toca no seu nome ---
    for k in ("Lia", "Max", "Nina", "Otto"):
        acao("entrar", {"nome": k}, None)
    acao("salvar_grupo", {"nome": "Galera"}, G["jogadores"][0]["id"])
    assert [p["nome"] for p in A["grupos"]["Galera"]] == [j["nome"] for j in G["jogadores"]] and G["grupo"] == "Galera"
    turma = [j["nome"] for j in G["jogadores"]]
    zerar()
    acao("entrar", {"nome": turma[1]}, None)               # um já entrou digitando: não duplica
    acao("carregar_grupo", {"nome": "Galera"}, None)        # no cadastro, antes de ter token
    assert [j["nome"] for j in G["jogadores"]] == [turma[1], turma[0], *turma[2:]]
    vagas = [j for j in visao(None)["jogadores"] if j.get("reservado")]
    assert len(vagas) == len(turma) - 1 and G["grupo"] == "Galera"
    acao("comecar", {}, 0)
    assert G["fase"] == "lobby", "não começa com vaga reservada sem dono"
    for v in vagas:
        assert "token" in acao("entrar", {"vaga": v["id"]}, None)
    assert "erro" in acao("entrar", {"vaga": vagas[0]["id"]}, None) and len(G["jogadores"]) == len(turma), \
        "dois celulares no mesmo nome: o segundo não cria jogador"

    # --- histórico: o jogo que chega a 30 fica no arquivo, com placar e partidas ---
    jogos = len(A["jogos"])
    acao("comecar", {}, 0)
    acao("carta", {"modo": "PALAVRA"}, 0)
    acao("fechar", {}, 0)
    while G["fase"] == "pergunta":
        acao("avancar", {}, 0)
    G["jogadores"][1]["pts"] = META
    G["prazo"] = time.time() - 1                   # acabou o tempo do debate: fecha sozinho
    assert tick() and G["fase"] == "fim"
    j = A["jogos"][-1]
    assert len(A["jogos"]) == jogos + 1 and j["terminado"] and j["grupo"] == "Galera" and j["vencedor"]
    assert j["partidas"][0]["modo"] == "PALAVRA" and json.loads(ARQUIVO.read_text(encoding="utf-8"))["jogos"][-1] == j
    acao("nova_partida", {}, 0)
    assert len(A["jogos"]) == jogos + 1, "o mesmo jogo não entra duas vezes"
    acao("apagar_grupo", {"nome": "Galera"}, 0)
    assert "Galera" in A["grupos"], "só a mesa apaga grupo"
    acao("apagar_grupo", {"nome": "Galera"}, None, mesa=True)
    assert "Galera" not in A["grupos"]
    zerar()
    for k in range(4):
        acao("entrar", {"nome": f"R{k}"}, None)

    # --- a mesa recomeça a qualquer hora, com os mesmos jogadores ---
    acao("comecar", {}, None, mesa=True)
    _jogar_ate_votacao()
    acao("nova_partida", {}, None)
    assert G["fase"] == "votacao", "quem não está na sala não recomeça"
    acao("nova_partida", {}, 2)
    assert G["fase"] == "lobby" and len(G["jogadores"]) == 4 and G["votos"] == {} and G["prazo"] is None

    # --- não repete o modo da partida anterior (votação, carta e Aleatório) ---
    zerar()
    for k in range(4):
        acao("entrar", {"nome": f"M{k}"}, None)
    acao("comecar", {}, 0)
    acao("carta", {"modo": "PALAVRA"}, 0)
    acao("fechar", {}, 0)
    while G["fase"] == "pergunta":
        acao("avancar", {}, 0)
    acao("fechar", {}, 0)
    acao("proxima", {}, 0)
    assert modo_anterior() == "PALAVRA" and visao(0)["opcoes"] == ["PERGUNTA", "DESENHO", "PERSONALIDADE"]
    assert "erro" in acao("carta", {"modo": "PALAVRA"}, 1) and G["fase"] == "modo", "carta repetida recusada"
    for _ in range(20):
        G["fase"], G["modo"] = "modo", None
        acao("carta", {"modo": "ALEATORIO"}, 1)
        assert G["modo"] != "PALAVRA", "Aleatório não repete"
    assert META == 15, "manual novo: tabuleiro de 15 casas"
    zerar()
    for k in range(4):
        acao("entrar", {"nome": f"R{k}"}, None)

    # --- QR da carta física: um jogador lê, a carta escolhe o modo e o tema segue votado ---
    acao("carta", {"modo": "PERGUNTA"}, 0)                  # no lobby, com todos cadastrados: já começa
    assert G["fase"] == "tema" and G["modo"] == "PERGUNTA" and G["partida"] == 0
    acao("nova_partida", {}, 0)
    acao("comecar", {}, None, mesa=True)
    acao("carta", {"modo": "PALAVRA"}, None)
    assert G["fase"] == "modo", "quem não entrou não lê carta"
    acao("escolher", {"opcao": "DESENHO"}, 1)             # um voto já dado não atrapalha
    acao("carta", {"modo": "PALAVRA"}, 0)
    assert G["fase"] == "tema" and G["modo"] == "PALAVRA" and G["votos_escolha"] == {}
    assert visao(0)["opcoes"] == list(CARTAS["PALAVRA"]), "agora vota o tema do modo da carta"
    acao("carta", {"modo": "DESENHO"}, 1)
    assert G["modo"] == "PALAVRA", "na votação do tema, outra carta não troca o modo"
    acao("nova_partida", {}, None, mesa=True); acao("comecar", {}, None, mesa=True)
    acao("carta", {"modo": "SURPRESA"}, 1)
    assert G["fase"] == "modo", "QR de carta inválido é ignorado"
    acao("carta", {"modo": "ALEATORIO"}, 1)                 # botão Aleatório: sorteia o modo
    assert G["fase"] == "tema" and G["modo"] in MODOS
    acao("sair", {}, 3)
    assert len(G["jogadores"]) == 3, "Sair vale na escolha do jogo"
    acao("nova_partida", {}, None, mesa=True)

    # --- sair: o impostor sai no resultado, sobram menos de 4, sai o último ---
    zerar()
    for k in range(5):
        acao("entrar", {"nome": f"S{k}"}, None)
    acao("comecar", {}, 0)
    acao("tema", {"modo": "PALAVRA"}, None, mesa=True)
    while G["fase"] == "pergunta":
        acao("avancar", {}, 0)
    imp = G["impostores"][0]
    nome_imp = next(j["nome"] for j in G["jogadores"] if j["id"] == imp)
    acao("fechar", {}, 0)
    acao("sair", {}, imp)
    assert visao(None)["resultado"]["impostor"] == nome_imp, "o nome do impostor fica no resultado"
    fica = [j["id"] for j in G["jogadores"]]
    acao("sair", {}, fica[0])
    assert G["fase"] == "resultado" and len(G["jogadores"]) == 3, "o resultado continua na tela de quem ficou"
    G["jogadores"][0]["pts"] = 5
    acao("proxima", {}, fica[1])
    assert G["fase"] == "lobby" and G["jogadores"][0]["pts"] == 5, "menos de 4: de volta à sala, com o placar"
    assert acao("entrar", {"nome": "Volta"}, None).get("token"), "e dá para entrar de novo"
    acao("comecar", {}, fica[1])
    acao("sair", {}, G["jogadores"][-1]["id"])
    assert G["fase"] == "lobby", "menos de 4 na escolha do modo: de volta à sala"
    assert acao("entrar", {"nome": "Volta2"}, None).get("token")
    for i in [*fica[1:], G["jogadores"][-1]["id"]]:
        acao("sair", {}, i)
    assert G["jogadores"] == [] and G["fase"] == "lobby", "saiu o último: sala livre"

    # --- sala parada: quem chega não fica preso numa partida velha ---
    for k in range(4):
        acao("entrar", {"nome": f"P{k}"}, None)
    acao("comecar", {}, 0)
    assert acao("esvaziar", {}, None) == {"erro": "jogador desconhecido"} and G["fase"] == "modo", \
        "com gente jogando, quem chega não derruba a sala"
    acao("esvaziar", {}, 0)
    assert G["fase"] == "modo", "no celular, Esvaziar é só pela mesa"
    G["contato"] = time.time() - SALA_PARADA - 1
    assert visao(None)["parada"]
    acao("esvaziar", {}, None)
    assert G["jogadores"] == [] and G["fase"] == "lobby", "parada: quem chega recomeça"
    for k in range(4):
        acao("entrar", {"nome": f"A{k}"}, None)
    acao("comecar", {}, 0)
    G["contato"] = time.time() - SALA_ABANDONADA - 1
    assert tick() and G["jogadores"] == [] and G["fase"] == "lobby", "abandonada: volta sozinha ao lobby vazio"

    # --- sala vazia há dias: quem entra primeiro não é tirado pelo pedido seguinte ---
    zerar()
    G["contato"] = time.time() - 3 * 24 * 3600
    tick()                                         # um celular abre o menu da sala vazia
    t1 = acao("entrar", {"nome": "Primeiro"}, None)["token"]
    assert not tick() and quem(t1) == 0, "o primeiro a entrar continua na sala"
    acao("entrar", {"nome": "Segundo"}, None)
    assert [j["nome"] for j in G["jogadores"]] == ["Primeiro", "Segundo"]
    zerar()
    G["contato"] = time.time() - 3 * 24 * 3600     # sem ninguém ter aberto o menu antes
    acao("carregar_grupo", {"nome": "nenhum"}, None)
    tick()
    t1 = acao("entrar", {"nome": "Primeiro"}, None)["token"]
    assert not tick() and quem(t1) == 0, "nem quando o 1º pedido do dia já é o cadastro"

    # --- sala.json de versão antiga não quebra ---
    SALVO.write_text(json.dumps({"v": 3, "fase": "escolha", "jogadores": []}), encoding="utf-8")
    carregar()
    assert G["fase"] == "lobby"
    print("testes ok")


if __name__ == "__main__":
    if "--test" in sys.argv:
        _teste()
    else:
        carregar()
        carregar_arquivo()
        print(f"Mesa (abra neste notebook):  http://localhost:{PORTA}/mesa")
        print(f"Celulares entram por:        {url_da_sala()}")
        if segno is None:
            print("Sem QR code na tela: instale com  pip install -r requirements.txt")
        print("Ctrl+C para parar — a partida fica salva em sala.json")
        ThreadingHTTPServer(("0.0.0.0", PORTA), Sala).serve_forever()
