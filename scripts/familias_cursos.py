"""Famílias de cursos pelo título, para o bloco «Depois deste curso» (25/12/2026). A área do MEC é larga demais
para sugerir o próximo passo (barbeiro e maquiador são da mesma área, mas um não continua o outro); a auditoria do
ChatGPT (estado/depois_curso_chatgpt.json) mostrou isso. Um cartão só entra se o curso sugerido é da mesma família
do curso da página ou, quando um dos dois não tem família, se os títulos têm uma palavra em comum. Na amostra
auditada, o filtro tirou os 14 cartões «não» e manteve 18 dos 19 «sim»."""
import re, unicodedata
def norm(t):
    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
FAMILIAS = {
 "unhas": r"manicure|pedicure|unha|esmalta|podolog|spa dos pes|plastica dos pes",
 "cabelo": r"cabel|capilar|escova|colora|colorimetr|penteado|tranc|alisa|mechas|corte (feminino|e escova)|barb|corte masculino",
 "maquiagem": r"maqui|sobrancel|cilios|henna|micropigment|visagism",
 "estetica corporal": r"estetica|massag|massoter|drenagem|shiatsu|depila|reflexolog|quick massage|spa\b",
 "cosmeticos": r"cosmet|manipulac",
 "mecanica de veiculos": r"veicul|automo|motor|freio|suspens|\bmoto|injecao eletronica|automotiv|mecanico de",
 "usinagem": r"usinag|torno|fresa|cnc|ajustador|ferramentar|caldeir",
 "solda": r"sold",
 "refrigeracao": r"refrigera|climatiza|ar[- ]condicionado",
 "eletrica": r"eletrotecn|fotovolt|eletricista|instalac(ao|oes) eletric|eletrica predial|nr[- ]?10|comandos eletricos|eletricidade",
 "solar": r"fotovolt|solar",
 "obras": r"drywall|gesso|pint(or|ura) (de obra|predial|imobiliaria)|revestiment|azulej|pedreir|alvenari|carpint|marcen|encanad|hidraulica predial|instalador hidraulic|construcao civil|obras|mestre de obras|armador|ceramic",
 "topografia": r"topograf|georref|agrimens",
 "cuidado": r"cuidador|idoso|enfermag|primeiros socorros|acompanhante|saude|hospital|farmac",
 "fotografia": r"fotograf|imagem|imagens|video|audiovis|filmag",
 "comunicacao digital": r"design grafico|marketing|midias? sociais|redes sociais|publicidade|instagram|trafego|social media|conteudo|midias? digitais|propaganda",
 "interiores": r"interiores|decorac|paisagis",
 "programacao": r"program|desenvolv|software|python|java\b|web|dados|sistemas|banco de dados|aplicativ",
 "redes": r"redes de computadores|suporte|manutencao de computadores|hardware|montagem e manutencao|cabeamento|informatica",
 "escritorio": r"administra|escritorio|secretari|recepc|arquivo|rotinas administrativas|auxiliar administrativo|assistente administrativo",
 "vendas": r"vend|comerci|caixa|atendimento|telemarketing|varejo|repositor",
 "logistica": r"logistic|estoque|almoxarif|armazen|empilhad|expedi|importac|exportac|comercio exterior",
 "cozinha": r"cardapi|alimentos|manipulador|cozinh|gastronom|chef|culinari|pizza|salgad|lanche|churrasc|bar\b|barista|bartender|garcom|garcon|drinks",
 "confeitaria": r"confeit|bolo|doce|pao|paes|panific|padeir|chocolat|pascoa|tortas|biscoit",
 "costura": r"costur|modelag|corte e costura|moda|vestuari|bordad|croche|tric|patchwork",
 "eventos": r"evento|cerimonial|show|producao cultural|festa|recreac",
 "turismo": r"turism|hotel|hosped|guia de|camareir",
 "agricultura": r"horta|plant|cultivo|solo|irrigac|agricult|agroeco|pecuar|bovin|leite|aves|suin|apicult|meliponic|fruticult|olericult",
 "pesca": r"pesca|pescad|piscicult|aquicult|peixe",
 "animais": r"animais|pet\b|caes|gatos|banho e tosa|veterinar|adestr|equin|equideo",
 "seguranca": r"seguranca do trabalho|nr[- ]?\d|prevencao|epi\b|brigad|incendio|vigilant",
 "educacao": r"educa|pedagog|ensino|escolar|alfabetiz|libras|instrutor|treinamento",
 "artesanato": r"artesan|bijuter|biscuit|ceramica artistica|reciclad|croche|macrame",
 "musica": r"music|violao|canto|instrument|danc|teatro|arte",
}
FAM = {k: re.compile(v) for k, v in FAMILIAS.items()}
STOP = set("curso cursos tecnico tecnica basico basica profissional qualificacao formacao inicial continuada integrado ensino medio programa introducao aperfeicoamento avancado modulo turma para com sem pelo pela sobre como fundamentos nocoes pratica praticas tecnicas gestao assistente auxiliar operador".split())
def familias(t):
    n = norm(t); return {k for k, r in FAM.items() if r.search(n)}
def radicais(t):
    return {w[:5] for w in re.findall(r"[a-z]{5,}", norm(t)) if w not in STOP}
def mesma_familia(a, b):
    fa, fb = familias(a), familias(b)
    if fa & fb: return True
    if not fa or not fb:
        return bool(radicais(a) & radicais(b))
    return False
