"""Gera o bloco de ícones do site/estilo.css (máscaras SVG em data URI, 19/12/2026). Uso: python3 scripts/gerar_icones.py > bloco.css e troque o bloco entre «Ícones» e «fim dos ícones»."""
import urllib.parse
I = {
 "computador": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
 "codigo": '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16"/>',
 "livro": '<path d="M12 6c-2-1.5-5-2-8-2v14c3 0 6 .5 8 2 2-1.5 5-2 8-2V4c-3 0-6 .5-8 2zM12 6v14"/>',
 "globo": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18"/>',
 "ferramenta": '<path d="M14.5 6.5a4 4 0 0 0 5 5L12 19l-3 1 1-3 7.5-7.5zM14.5 6.5L17 4l3 3-2.5 2.5"/><path d="M4 4l6 6"/>',
 "estrela": '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
 "capelo": '<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11v5c3 2 9 2 12 0v-5M22 9v6"/>',
 "lapis": '<path d="M4 20l1-4L16 5l3 3L8 19zM14 7l3 3"/>',
 "maleta": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2M3 13h18"/>',
 "loja": '<path d="M4 10v10h16V10M3 10l2-6h14l2 6zM9 20v-6h6v6"/>',
 "moedas": '<ellipse cx="9" cy="7" rx="6" ry="3"/><path d="M3 7v4c0 1.7 2.7 3 6 3s6-1.3 6-3V7"/><path d="M9 14v3c0 1.7 2.7 3 6 3s6-1.3 6-3v-4c0-1.6-2.4-2.9-5.5-3"/>',
 "balanca": '<path d="M12 4v16M8 20h8M5 7h14M5 7l-3 6c0 2 6 2 6 0zM19 7l-3 6c0 2 6 2 6 0z"/>',
 "pino": '<path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
 "notebook": '<rect x="5" y="5" width="14" height="10" rx="1.5"/><path d="M2 19h20l-2-4H4z"/>',
 "calendario": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
 "relogio": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 "medalha": '<circle cx="12" cy="9" r="6"/><path d="M8.5 14L7 21l5-2.5 5 2.5-1.5-7"/>',
 "lua": '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
 "som": '<path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/>',
 "marcador": '<path d="M6 3h12v18l-6-4-6 4z"/>',
 "mais": '<circle cx="12" cy="12" r="10"/><path d="M12 7.5v9M7.5 12h9"/>',
 "menos": '<circle cx="12" cy="12" r="10"/><path d="M7.5 12h9"/>',
}
def uri(d):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#000" stroke-width="2" '
           'stroke-linecap="round" stroke-linejoin="round">' + d + "</svg>")
    return 'url("data:image/svg+xml,' + urllib.parse.quote(svg, safe=" /=:,.-") + '")'
TEMA = {"digital": "computador", "tecnologia": "codigo", "portugues": "livro", "linguas": "globo", "profissao": "ferramenta",
        "mudar": "estrela", "escola": "capelo", "materias": "lapis", "emprego": "maleta", "negocio": "loja",
        "dinheiro": "moedas", "direitos": "balanca"}
out = ["/* ===== Ícones (19/12/2026; gerado por gerar.py). Desenhos próprios, como máscara: herdam a cor do texto,",
       "   não são lidos pelos leitores de tela e somem sem estragar nada onde a máscara não funciona. ===== */",
       ":root {"]
out += [f"  --i-{n}: {uri(d)};" for n, d in I.items()]
out.append("}")
base = ("display: inline-block; width: 1.15em; height: 1.15em; margin-right: .4em; vertical-align: -.2em; flex: none; "
        "background-color: currentColor; -webkit-mask: var(--ic) center / contain no-repeat; mask: var(--ic) center / contain no-repeat;")
sel = [".ic", '[data-filtro="onde:online"]::before', '[data-filtro^="onde:BR-"]::before', ".online-uf::before",
       '[data-filtro="marca:cert-gratuito"]::before', '[data-filtro="facilita:ajuda"]::before',
       '[data-filtro="facilita:noite"]::before', '[data-filtro="facilita:fecha_breve"]::before', ".urgente::before",
       "li.publico:not(.filtravel)::before", "span.prazo::before", "a.lembrar::before", "button.ouvir::before",
       "#cursos-salvar-busca::before"]
out.append(",\n".join(sel[1:]) + ' { content: ""; ' + base + " }")
out.append(".ic { " + base + " }")
out += [f".ic-{t} {{ --ic: var(--i-{i}); }}" for t, i in TEMA.items()]
regras = [('[data-filtro="onde:online"]::before', "notebook"), ('[data-filtro^="onde:BR-"]::before', "pino"),
          (".filtro.online-uf::before", "notebook"), ('[data-filtro="marca:cert-gratuito"]::before', "medalha"),
          ('[data-filtro="facilita:ajuda"]::before', "moedas"), ('[data-filtro="facilita:noite"]::before', "lua"),
          ('[data-filtro="facilita:fecha_breve"]::before, .urgente::before', "relogio"),
          ("li.publico:not(.filtravel)::before", "relogio"), ("span.prazo::before", "calendario"),
          ("a.lembrar::before", "calendario"), ("button.ouvir::before", "som"), ("#cursos-salvar-busca::before", "marcador")]
out += [f"{s} {{ --ic: var(--i-{i}); }}" for s, i in regras]
out.append(".opcao[aria-pressed=\"true\"] .ic { display: none; }")
# «+» e «−» para abrir e fechar detalhes (20/12/2026, pedido do responsável: no lugar do triângulo do navegador)
out.append("main details > summary { list-style: none; cursor: pointer; }")
out.append("main details > summary::-webkit-details-marker { display: none; }")
out.append('main details > summary::before { content: ""; --ic: var(--i-mais); ' + base.replace("width: 1.15em; height: 1.15em; margin-right: .4em", "width: 1.1em; height: 1.1em; margin-right: .45em") + " }")
out.append("main details[open] > summary::before { --ic: var(--i-menos); }")
out.append("@media (forced-colors: active) { .ic, main details > summary::before, [data-filtro]::before, span.prazo::before, a.lembrar::before, button.ouvir::before, #cursos-salvar-busca::before { forced-color-adjust: none; background-color: CanvasText; } }")
out.append("@media print { .ic, [data-filtro]::before, span.prazo::before, a.lembrar::before, button.ouvir::before { display: none !important; } }")
out.append("/* ===== fim dos ícones ===== */")
print("\n".join(out))
