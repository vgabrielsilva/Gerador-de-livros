"""
Gerador de Livro com IA — Interface Gráfica
============================================
Dependências:
  pip install customtkinter pypdf reportlab requests pillow

Uso:
  python interface.py
"""

import os, re, glob, json, threading, queue, io, tempfile, urllib.parse
from tkinter import filedialog
import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak,
    HRFlowable, Image as RLImage
)
import requests

# ─────────────────────────────────────────────────────────────
# TEMA
# ─────────────────────────────────────────────────────────────

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

C = {
    "bg":       "#0d0d0d",
    "painel":   "#141414",
    "card":     "#1c1c1c",
    "borda":    "#272727",
    "ouro":     "#c9a96e",
    "ouro_esc": "#9e7840",
    "texto":    "#ede9e1",
    "texto2":   "#7a7a7a",
    "sucesso":  "#78b876",
    "erro":     "#cc5f57",
    "aviso":    "#c9a040",
    "entrada":  "#111111",
    "hover":    "#222222",
}

F_MARCA   = ("Georgia",      13)
F_TITULO  = ("Georgia",      27, "bold")
F_SUB     = ("Georgia",      12)
F_LABEL   = ("Courier New",  10, "bold")
F_BTN     = ("Georgia",      14, "bold")
F_BTN_SM  = ("Georgia",      12)
F_LOG     = ("Courier New",  12)
F_ENTRY   = ("Georgia",      13)
F_COMBO   = ("Georgia",      13)
F_STATUS  = ("Courier New",  11)

# ─────────────────────────────────────────────────────────────
# MODELOS OLLAMA
# ─────────────────────────────────────────────────────────────

MODELOS_CONHECIDOS = [
    ("llama3:latest",  "Recomendado · Llama 3 8B"),
    ("llama3",         "Llama 3 8B"),
    ("llama3.1",       "Llama 3.1 8B"),
    ("llama3.2",       "Llama 3.2 3B · Leve"),
    ("llama3.3",       "Llama 3.3 70B"),
    ("mistral",        "Mistral 7B"),
    ("mistral-nemo",   "Mistral Nemo 12B"),
    ("phi3",           "Phi-3 Mini · Muito leve"),
    ("phi4",           "Phi-4 14B"),
    ("gemma2",         "Gemma 2 9B · Google"),
    ("gemma2:27b",     "Gemma 2 27B · Google"),
    ("qwen2.5",        "Qwen 2.5 7B · Alibaba"),
    ("qwen2.5:14b",    "Qwen 2.5 14B · Alibaba"),
    ("deepseek-r1",    "DeepSeek-R1 7B"),
    ("deepseek-r1:14b","DeepSeek-R1 14B"),
    ("command-r",      "Command-R · Cohere"),
    ("codellama",      "Code Llama 7B"),
]

# ─────────────────────────────────────────────────────────────
# LÓGICA CENTRAL
# ─────────────────────────────────────────────────────────────

OLLAMA_URL = "http://localhost:11434/api/generate"

def chave_natural(caminho):
    partes = re.split(r'(\d+)', os.path.basename(caminho))
    return [int(p) if p.isdigit() else p.lower() for p in partes]

def limpar_markdown(texto):
    if not texto:
        return ""
    texto = re.sub(r'\*{1,3}(.*?)\*{1,3}', r'\1', texto, flags=re.DOTALL)
    texto = re.sub(r'_{1,2}(.*?)_{1,2}',   r'\1', texto, flags=re.DOTALL)
    texto = re.sub(r'^#{1,6}\s+', '',       texto, flags=re.MULTILINE)
    texto = re.sub(r'^\s*[-•]\s+', '',      texto, flags=re.MULTILINE)
    texto = re.sub(r'`{1,3}.*?`{1,3}',     '',    texto, flags=re.DOTALL)
    texto = re.sub(r'[ \t]{2,}', ' ', texto)
    return texto.strip()

def ex(t):
    return t.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

def extrair_texto_pdf(caminho):
    reader = PdfReader(caminho)
    return "\n".join(p.extract_text() or "" for p in reader.pages).strip()

def ollama_online():
    try:
        return requests.get("http://localhost:11434", timeout=3).status_code == 200
    except:
        return False

def listar_modelos_instalados():
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=3)
        return [m["name"] for m in r.json().get("models", [])]
    except:
        return []

# ── Geração de capa ──────────────────────────────────────────

def gerar_capa_local(titulo, descricao=""):
    """
    Gera uma capa elegante LOCALMENTE usando apenas Pillow.
    Não depende de nenhuma API — funciona sempre.
    Retorna o caminho de um arquivo PNG temporário.
    """
    W, H = 832, 1216
    img = Image.new("RGB", (W, H), color=(10, 9, 8))
    draw = ImageDraw.Draw(img)

    # Gradiente vertical escuro
    for y in range(H):
        factor = y / H
        r = int(10 + 20 * factor)
        g = int(9  + 15 * factor)
        b = int(8  + 10 * factor)
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    # Linhas decorativas douradas
    ouro = (180, 140, 80)
    ouro_escuro = (100, 75, 35)
    draw.rectangle([60, 60, W-60, H-60], outline=ouro_escuro, width=1)
    draw.rectangle([72, 72, W-72, H-72], outline=ouro, width=2)

    # Ornamento central superior
    cy = 200
    for i in range(5):
        x = W//2 - 80 + i*40
        draw.ellipse([x-3, cy-3, x+3, cy+3], fill=ouro if i == 2 else ouro_escuro)
    draw.line([(W//2 - 90, cy), (W//2 + 90, cy)], fill=ouro_escuro, width=1)

    # Linha dourada central
    draw.rectangle([W//2 - 120, H//2 - 1, W//2 + 120, H//2 + 1], fill=ouro)

    # Ornamento inferior espelhado
    cy2 = H - 200
    for i in range(5):
        x = W//2 - 80 + i*40
        draw.ellipse([x-3, cy2-3, x+3, cy2+3], fill=ouro if i == 2 else ouro_escuro)
    draw.line([(W//2 - 90, cy2), (W//2 + 90, cy2)], fill=ouro_escuro, width=1)

    # Fonte do título — tenta usar fontes do sistema, fallback para padrão
    def carregar_fonte(tamanho):
        candidatas = [
            "georgiai.ttf", "Georgia.ttf", "georgia.ttf",
            "Times New Roman Bold.ttf", "timesbd.ttf", "timesbi.ttf",
            "DejaVuSerif-Bold.ttf", "DejaVuSerif.ttf",
        ]
        for nome in candidatas:
            caminhos = [
                os.path.join(os.environ.get("WINDIR",""), "Fonts", nome),
                f"/usr/share/fonts/truetype/dejavu/{nome}",
                f"/System/Library/Fonts/{nome}",
            ]
            for cp in caminhos:
                if os.path.isfile(cp):
                    try:
                        return ImageFont.truetype(cp, tamanho)
                    except:
                        pass
        return ImageFont.load_default()

    fonte_titulo = carregar_fonte(72)
    fonte_sub    = carregar_fonte(28)
    fonte_deco   = carregar_fonte(18)

    # Quebrar título em linhas
    palavras = titulo.split()
    linhas = []
    linha_atual = ""
    for p in palavras:
        teste = (linha_atual + " " + p).strip()
        bbox = draw.textbbox((0,0), teste, font=fonte_titulo)
        if bbox[2] - bbox[0] > W - 180:
            if linha_atual:
                linhas.append(linha_atual)
            linha_atual = p
        else:
            linha_atual = teste
    if linha_atual:
        linhas.append(linha_atual)

    # Calcular altura total do bloco de título
    altura_linha = 90
    total_altura = len(linhas) * altura_linha
    y_inicio = H // 2 - total_altura // 2 - 20

    # Sombra + texto do título
    for i, linha in enumerate(linhas):
        y = y_inicio + i * altura_linha
        bbox = draw.textbbox((0,0), linha, font=fonte_titulo)
        larg = bbox[2] - bbox[0]
        x = (W - larg) // 2
        # Sombra
        draw.text((x+2, y+2), linha, font=fonte_titulo, fill=(0, 0, 0))
        # Texto dourado
        draw.text((x, y), linha, font=fonte_titulo, fill=(210, 170, 100))

    # Subtítulo (descrição resumida)
    if descricao:
        desc_curta = descricao[:60] + ("..." if len(descricao) > 60 else "")
        bbox = draw.textbbox((0,0), desc_curta, font=fonte_sub)
        larg = bbox[2] - bbox[0]
        x = (W - larg) // 2
        y = y_inicio + total_altura + 40
        draw.text((x, y), desc_curta, font=fonte_sub, fill=(140, 120, 90))

    # Rodapé decorativo
    rodape = "— Gerado com IA Local —"
    bbox = draw.textbbox((0,0), rodape, font=fonte_deco)
    larg = bbox[2] - bbox[0]
    draw.text(((W - larg)//2, H - 130), rodape, font=fonte_deco, fill=(80, 65, 40))

    # Salvar
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    img.save(tmp.name, "PNG")
    tmp.close()
    return tmp.name


def tentar_capa_online(titulo, descricao, log_fn=None):
    """
    Tenta gerar capa online via Pollinations.ai (gratuito, sem chave).
    Retorna caminho do arquivo ou None se falhar.
    """
    try:
        prompt = (
            f"professional book cover art, {descricao}, "
            f"for a book titled {titulo}, "
            "elegant dark background, gold ornaments, cinematic lighting, "
            "ultra detailed, no text, no letters, no watermark"
        )
        encoded = urllib.parse.quote(prompt)
        url = (f"https://image.pollinations.ai/prompt/{encoded}"
               f"?width=832&height=1216&nologo=true&model=flux")
        r = requests.get(url, timeout=90)
        if r.status_code == 200 and r.headers.get("content-type","").startswith("image"):
            tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
            img = Image.open(io.BytesIO(r.content))
            img.save(tmp.name, "PNG")
            tmp.close()
            return tmp.name
    except Exception as e:
        if log_fn:
            log_fn(f"  [aviso] Pollinations indisponivel: {str(e)[:50]}", "aviso")
    return None

# ── Ollama ───────────────────────────────────────────────────

BLOCO_ESQ_TMPL = "\nESQUELETO ESTRUTURAL — seguir rigorosamente:\n{esqueleto}\n\n"

PROMPT_CAP = """\
IDIOMA OBRIGATORIO: todo o texto gerado deve estar em PORTUGUES DO BRASIL. \
Nenhuma palavra, frase ou expressao em outro idioma. Portugues do Brasil em tudo.

Voce e um autor e pesquisador brasileiro de alto nivel. Com base no material \
fonte abaixo, produza um CAPITULO DE LIVRO original, denso e sofisticado.

PROIBICAO ABSOLUTA:
- JAMAIS copie ou parafraseie frases do material fonte. Use-o apenas como fonte \
  de dados, fatos e ideias.
- JAMAIS escreva qualquer "nota", "note", "observacao", "obs", "aviso" ou texto \
  entre colchetes dentro do capitulo. O livro nao tem notas de rodape nem anotacoes.
- JAMAIS escreva em ingles ou qualquer outro idioma. SOMENTE portugues do Brasil.

O QUE FAZER:
- Expanda cada ideia com contextualizacao teorica e argumentacao propria.
- Conecte os conceitos formando raciocinio progressivo e denso.
- Escreva como autor brasileiro que domina o tema.
- Se houver ESQUELETO, siga sua estrutura com rigor absoluto.

REGRAS DE ESCRITA:
1. Zero markdown: nenhum asterisco, hash, hifen como marcador, backtick.
2. Zero linguagem oral ou coloquial. Livro academico publicado, nao aula.
3. Sem conclusao neste capitulo. A conclusao sera escrita separadamente ao final.
4. Todos os paragrafos com prosa corrida homogenea, sem diferenciacoes visuais.
5. Subtitulos internos sao texto puro, sem numeracao.
6. As REFERENCIAS ficam EXCLUSIVAMENTE no bloco REFERENCIAS — nunca dentro do TEXTO.
{bloco_esqueleto}
FORMATO DE SAIDA (siga exatamente, inclusive os marcadores em maiusculo):

TITULO_CAPITULO: [titulo em portugues, sem aspas]

TEXTO:
[Primeiro paragrafo do capitulo.]

[Segundo paragrafo.]

SUBTITULO: [Titulo da secao interna, se necessario]

[Paragrafo da secao.]

REFERENCIAS:
[Cada referencia em formato ABNT em uma linha separada]
[Se nao houver nenhuma referencia genuina, escreva apenas: NENHUMA]

===FIM===

---
MATERIAL FONTE — CAPITULO {numero}:
{transcricao}
"""

PROMPT_CO = """\
IDIOMA OBRIGATORIO: todo o texto deve estar em PORTUGUES DO BRASIL. Nenhuma \
palavra em outro idioma.

Voce e um autor e pesquisador brasileiro de alto nivel.

Escreva a CONCLUSAO GERAL do livro em portugues do Brasil, com base nos temas \
desenvolvidos nos capitulos resumidos abaixo.

PROIBICOES:
- Nao copie frases dos resumos.
- Nao escreva "nota", "note", "observacao" ou qualquer anotacao.
- Nao use markdown.
- Nao escreva em ingles.

OBRIGATORIO:
- Sintetize as teses centrais com suas proprias palavras em portugues.
- Amarre os fios tematicos, aponte implicacoes mais amplas.
- Tom academico elevado, vocabulario culto.
- 4 a 6 paragrafos densos.
- Nao cite os titulos dos capitulos — trabalhe as ideias.
{bloco_esqueleto}
RESUMOS DOS CAPITULOS:
{resumos}

Escreva apenas o texto da conclusao em portugues. Sem titulo, sem prefixo, sem nota.
"""


SYSTEM_PT = (
    "Voce e um escritor e pesquisador brasileiro. "
    "TODAS as suas respostas devem estar EXCLUSIVAMENTE em portugues do Brasil. "
    "E absolutamente proibido escrever qualquer palavra em ingles ou outro idioma. "
    "Nunca inclua notas, observacoes, disclaimers ou comentarios entre colchetes. "
    "Responda apenas com o conteudo solicitado, sem prefacios nem explicacoes adicionais."
)


def chamar_ollama(modelo, prompt, max_tok, log_fn, cancelar):
    payload = {
        "model":  modelo,
        "system": SYSTEM_PT,          # instrucao de idioma com maior peso
        "prompt": prompt,
        "stream": True,
        "options": {"temperature": 0.5, "num_predict": max_tok}
    }
    resp = ""
    try:
        with requests.post(OLLAMA_URL, json=payload, stream=True, timeout=480) as r:
            r.raise_for_status()
            ct = 0
            for linha in r.iter_lines():
                if cancelar():
                    return resp
                if linha:
                    d = json.loads(linha)
                    resp += d.get("response", "")
                    ct += 1
                    if ct % 120 == 0:
                        log_fn(".", prefixo=False)
                    if d.get("done"):
                        break
        log_fn("")
    except Exception as e:
        log_fn(f"\n  [erro] {e}", tipo="erro")
    return resp


def _normalizar_marcador(texto):
    """Normaliza marcadores que o modelo pode escrever em inglês ou com variações."""
    mapa = {
        "CHAPTER_TITLE:": "TITULO_CAPITULO:",
        "CHAPTER TITLE:": "TITULO_CAPITULO:",
        "TITLE:":         "TITULO_CAPITULO:",
        "TEXT:":          "TEXTO:",
        "SUBTITLE:":      "SUBTITULO:",
        "REFERENCES:":    "REFERENCIAS:",
        "REFERENCE:":     "REFERENCIAS:",
        "BIBLIOGRAPHY:":  "REFERENCIAS:",
        "NOTE:":          "___NOTA___",
        "NOTES:":         "___NOTA___",
        "NOTA:":          "___NOTA___",
        "NOTAS:":         "___NOTA___",
        "OBS:":           "___NOTA___",
        "OBSERVACAO:":    "___NOTA___",
        "END":            "===FIM===",
        "===END===":      "===FIM===",
    }
    for eng, pt in mapa.items():
        if texto.upper().startswith(eng):
            return pt + texto[len(eng):]
    return texto


def _e_nota(linha):
    """Retorna True se a linha for uma nota/aviso/disclaimer que deve ser ignorado."""
    padroes = [
        r"^(note|notes|nota|notas|obs|observa|aviso|nb|disclaimer|please note)[:\s.]",
        r"^\[.+\]$",                          # qualquer coisa entre colchetes
        r"^\(.*(note|nota|obs|aviso).*\)$",   # entre parênteses
        r"^[*_]{1,3}(note|nota)[*_]{1,3}",    # negrito/itálico de nota
    ]
    ls = linha.strip().lower()
    for p in padroes:
        if re.match(p, ls, re.I):
            return True
    return False


def parsear_cap(resp, num):
    """
    Parseia a resposta do modelo com resiliência total a:
    - Marcadores em inglês (REFERENCES:, TEXT:, etc.)
    - Notas e disclaimers inseridos pelo modelo
    - Ausência de marcadores (fallback)
    """
    resultado = {"titulo": f"Capitulo {num}", "blocos": [], "referencias": []}

    # 1. Normaliza marcadores ingleses para português linha a linha
    linhas_norm = []
    for l in resp.splitlines():
        linhas_norm.append(_normalizar_marcador(l))
    resp = "\n".join(linhas_norm)

    # 2. Corta no marcador de fim
    for fim in ("===FIM===", "---", "===END==="):
        if fim in resp:
            resp = resp.split(fim)[0]
            break

    # 3. Título
    m = re.search(r"TITULO_CAPITULO:\s*(.+)", resp)
    if m:
        resultado["titulo"] = limpar_markdown(m.group(1).strip())

    # 4. Referências — extrai do ÚLTIMO bloco REFERENCIAS: até o fim
    idx_refs = resp.rfind("REFERENCIAS:")
    bloco_refs_raw = ""
    corpo = resp

    if idx_refs != -1:
        bloco_refs_raw = resp[idx_refs + len("REFERENCIAS:"):].strip()
        corpo = resp[:idx_refs]

    for linha in bloco_refs_raw.splitlines():
        ref = limpar_markdown(linha.strip())
        ignorar = (
            not ref
            or ref.upper() in ("NENHUMA", "NENHUMA.", "===FIM===", "NONE", "NONE.")
            or ref.startswith("TITULO_CAPITULO:")
            or ref.startswith("TEXTO:")
            or ref.startswith("SUBTITULO:")
            or ref.startswith("___NOTA___")
            or len(ref) < 10
        )
        if not ignorar:
            resultado["referencias"].append(ref)

    # 5. Corpo do texto — entre TEXTO: e REFERENCIAS:
    m_texto = re.search(r"TEXTO:\s*(.*)", corpo, re.DOTALL)
    if m_texto:
        bloco_raw = m_texto.group(1).strip()
    else:
        # Fallback: tudo após o título
        m_tit = re.search(r"TITULO_CAPITULO:.+\n", corpo)
        bloco_raw = corpo[m_tit.end():].strip() if m_tit else corpo.strip()

    # 6. Parse linha a linha — filtra notas e marcadores
    paragrafo = []

    def flush():
        if paragrafo:
            texto = limpar_markdown(" ".join(paragrafo).strip())
            if texto and len(texto) > 15:
                resultado["blocos"].append({"tipo": "texto", "conteudo": texto})
            paragrafo.clear()

    for linha in bloco_raw.splitlines():
        ls = linha.strip()

        # Descarta notas e marcadores residuais
        if not ls:
            flush()
            continue
        if _e_nota(ls):
            flush()
            continue
        if re.match(r"^(REFERENCIAS|TITULO_CAPITULO|===FIM===|TEXTO:|___NOTA___)", ls):
            flush()
            continue

        m_sub = re.match(r"^SUBTITULO:\s*(.+)", ls)
        if m_sub:
            flush()
            sub = limpar_markdown(m_sub.group(1).strip())
            if sub:
                resultado["blocos"].append({"tipo": "subtitulo", "conteudo": sub})
        else:
            paragrafo.append(ls)

    flush()

    # 7. Fallback absoluto
    if not resultado["blocos"] and bloco_raw:
        resultado["blocos"].append({"tipo": "texto", "conteudo": limpar_markdown(bloco_raw)})

    return resultado


def _gerar_pagina_capa(canvas_obj, titulo, usou_esq, capa_path):
    """
    Desenha a capa na primeira página com canvas direto — full-bleed, sem margens.
    Chamada como onFirstPage do BaseDocTemplate.
    """
    from reportlab.lib.colors import Color
    from reportlab.pdfgen import canvas as rl_canvas_mod
    c = canvas_obj
    W, H = A4

    if capa_path and os.path.isfile(capa_path):
        # Apenas a imagem — full-bleed, sem texto, sem faixa, sem nada mais
        c.drawImage(capa_path, 0, 0, width=W, height=H, preserveAspectRatio=True,
                    anchor="c", mask="auto")
    else:
        # Capa tipográfica full-bleed — gradiente escuro + ornamentos + título
        # Fundo
        c.setFillColor(Color(0.04, 0.035, 0.03))
        c.rect(0, 0, W, H, fill=1, stroke=0)
        # Bordas douradas
        c.setStrokeColor(Color(0.55, 0.40, 0.18))
        c.setLineWidth(1.2)
        c.rect(22, 22, W - 44, H - 44, fill=0, stroke=1)
        c.setStrokeColor(Color(0.75, 0.58, 0.28))
        c.setLineWidth(0.6)
        c.rect(30, 30, W - 60, H - 60, fill=0, stroke=1)
        # Linha ornamental horizontal central
        c.setStrokeColor(Color(0.75, 0.58, 0.28))
        c.setLineWidth(0.8)
        c.line(W*0.2, H*0.42, W*0.8, H*0.42)
        c.line(W*0.2, H*0.58, W*0.8, H*0.58)
        # Losango central
        cx, cy = W/2, H/2
        r = 6
        c.setFillColor(Color(0.75, 0.58, 0.28))
        path = c.beginPath()
        path.moveTo(cx, cy + r)
        path.lineTo(cx + r, cy)
        path.lineTo(cx, cy - r)
        path.lineTo(cx - r, cy)
        path.close()
        c.drawPath(path, fill=1, stroke=0)
        # Ornamentos cantos
        for ox, oy in [(50, 50), (W-50, 50), (50, H-50), (W-50, H-50)]:
            c.setStrokeColor(Color(0.55, 0.40, 0.18))
            c.setLineWidth(0.5)
            c.line(ox-10, oy, ox+10, oy)
            c.line(ox, oy-10, ox, oy+10)


def _draw_centered_text(c, texto, page_w, y_base, max_w, font_name="Helvetica-Bold", font_size=36):
    """Quebra o texto em linhas e centraliza na página."""
    palavras = texto.split()
    linhas = []
    linha = ""
    for p in palavras:
        teste = (linha + " " + p).strip()
        if c.stringWidth(teste, font_name, font_size) > max_w and linha:
            linhas.append(linha)
            linha = p
        else:
            linha = teste
    if linha:
        linhas.append(linha)
    line_h = font_size * 1.25
    total = len(linhas) * line_h
    y = y_base + total / 2
    for l in linhas:
        c.drawCentredString(page_w / 2, y, l)
        y -= line_h


def gerar_pdf(capitulos, conclusao, titulo, arquivo, usou_esq, capa_path=None):
    from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame

    PW, PH = A4
    ML, MR, MT, MB = 3.2*cm, 2.8*cm, 3.2*cm, 2.8*cm

    base = getSampleStyleSheet()
    S = lambda name, **kw: ParagraphStyle(name, parent=base["Normal"], **kw)

    s_tl   = S("TL",   fontSize=26, leading=34, spaceAfter=14, alignment=TA_CENTER)
    s_rod  = S("ROD",  fontSize=11, leading=16, spaceAfter=0,  alignment=TA_CENTER, textColor="grey")
    s_smtl = S("SMTL", fontSize=17, leading=24, spaceAfter=16, spaceBefore=0)
    s_smc  = S("SMC",  fontSize=11, leading=18, spaceAfter=4)
    s_smss = S("SMSS", fontSize=10, leading=16, spaceAfter=2, leftIndent=22, textColor="dimgrey")
    s_nc   = S("NC",   fontSize=10, spaceAfter=6, alignment=TA_CENTER, textColor="grey")
    s_tc   = ParagraphStyle("TCap", parent=base["Heading1"],
                             fontSize=19, leading=26, spaceAfter=30, alignment=TA_CENTER)
    s_ts   = ParagraphStyle("TSub", parent=base["Heading2"],
                             fontSize=13, leading=20, spaceAfter=10, spaceBefore=28, alignment=TA_LEFT)
    s_cb   = S("CB",   fontSize=11, leading=19.5, spaceAfter=10,
                firstLineIndent=20, alignment=TA_JUSTIFY)
    s_tco  = ParagraphStyle("TCO", parent=base["Heading1"],
                             fontSize=19, leading=26, spaceAfter=30, alignment=TA_CENTER)
    s_tr   = ParagraphStyle("TR",  parent=base["Heading1"],
                             fontSize=17, leading=24, spaceAfter=20)
    s_ri   = S("RI",   fontSize=10, leading=16, spaceAfter=5,
                leftIndent=22, firstLineIndent=-22)   # hanging indent estilo ABNT

    def div():
        return HRFlowable(width="35%", thickness=0.6, color="lightgrey",
                          spaceAfter=28, spaceBefore=8, hAlign="CENTER")

    # ── Capa (primeira página — full-bleed via onFirstPage) ──
    # Usamos BaseDocTemplate com duas PageTemplates:
    # "capa"  → primeira página sem frame (desenhada pelo onFirstPage)
    # "corpo" → demais páginas com frame normal
    frame_normal = Frame(ML, MB, PW - ML - MR, PH - MT - MB, id="normal")

    def _on_capa(canvas_obj, doc_obj):
        _gerar_pagina_capa(canvas_obj, titulo, usou_esq, capa_path)

    def _on_corpo(canvas_obj, doc_obj):
        pass  # sem cabeçalho/rodapé extra

    pt_capa  = PageTemplate(id="capa",  frames=[frame_normal], onPage=_on_capa)
    pt_corpo = PageTemplate(id="corpo", frames=[frame_normal], onPage=_on_corpo)

    doc = BaseDocTemplate(
        arquivo, pagesize=A4,
        leftMargin=ML, rightMargin=MR,
        topMargin=MT,  bottomMargin=MB,
        title=titulo,
        pageTemplates=[pt_capa, pt_corpo]
    )

    from reportlab.platypus import NextPageTemplate

    h = []

    # Primeira página: apenas um PageBreak para acionar o onFirstPage (capa)
    # e mudar para o template de corpo a seguir
    h.append(NextPageTemplate("corpo"))
    h.append(PageBreak())

    # ── Sumário ──
    h += [
        Spacer(1, 1*cm),
        Paragraph("Sumario", s_smtl),
        HRFlowable(width="100%", thickness=0.7, color="lightgrey", spaceAfter=14, spaceBefore=4)
    ]
    for i, cap in enumerate(capitulos, 1):
        h.append(Paragraph(f"Capitulo {i} — {ex(cap['titulo'])}", s_smc))
        for b in cap.get("blocos", []):
            if b["tipo"] == "subtitulo":
                h.append(Paragraph(ex(b["conteudo"]), s_smss))
    for entrada in ["Conclusao", "Referencias Bibliograficas"]:
        h.append(Paragraph(entrada, s_smc))
    h.append(PageBreak())

    # ── Capítulos ──
    for i, cap in enumerate(capitulos, 1):
        h += [Spacer(1, 1*cm), Paragraph(f"Capitulo {i}", s_nc),
              Paragraph(ex(cap["titulo"]), s_tc), div()]
        for bloco in cap.get("blocos", []):
            c = limpar_markdown(bloco["conteudo"])
            if not c:
                continue
            if bloco["tipo"] == "subtitulo":
                h.append(Paragraph(ex(c), s_ts))
            else:
                h.append(Paragraph(ex(c), s_cb))
        h.append(PageBreak())

    # ── Conclusão — ÚNICA ──
    if conclusao:
        h += [Spacer(1, 1*cm), Paragraph("Conclusao", s_tco), div()]
        for par in conclusao.split("\n"):
            par = limpar_markdown(par.strip())
            # Filtra notas/disclaimers que o modelo possa ter inserido
            if par and not _e_nota(par) and not re.match(r"^\[.+\]$", par):
                h.append(Paragraph(ex(par), s_cb))
        h.append(PageBreak())

    # ── Referências Bibliográficas — lista unificada e deduplicada ──
    # Coleta TODAS as referências de todos os capítulos, deduplica
    vistas = set()
    refs_unicas = []
    for cap in capitulos:
        for ref in cap.get("referencias", []):
            ref_limpa = limpar_markdown(ref).strip()
            chave = re.sub(r'\s+', ' ', ref_limpa).lower()
            if ref_limpa and chave not in vistas:
                vistas.add(chave)
                refs_unicas.append(ref_limpa)
    refs_unicas.sort(key=lambda r: r.upper())

    h += [
        Spacer(1, 1*cm),
        Paragraph("Referencias Bibliograficas", s_tr),
        HRFlowable(width="100%", thickness=0.7, color="lightgrey", spaceAfter=20, spaceBefore=4)
    ]
    if refs_unicas:
        for ref in refs_unicas:
            h.append(Paragraph(ex(ref), s_ri))
    else:
        s_vazio = S("SV", fontSize=10, leading=15, textColor="grey",
                    leftIndent=16, fontName="Helvetica-Oblique")
        h.append(Paragraph(
            "Nenhuma referencia bibliografica foi identificada nos capitulos desta obra.",
            s_vazio
        ))

    doc.build(h)


# ─────────────────────────────────────────────────────────────
# INTERFACE GRÁFICA
# ─────────────────────────────────────────────────────────────

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Gerador de Livro — IA Local")
        self.geometry("1240x800")
        self.minsize(1040, 660)
        self.configure(fg_color=C["bg"])

        self._cancelar   = False
        self._gerando    = False
        self._log_q      = queue.Queue()
        self._capa_path  = None
        self._instalados = []

        self._construir_ui()
        self._verificar_ollama()
        self.after(100, self._flush_log)

    # ── Layout ───────────────────────────────────────────────

    def _construir_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.esq = ctk.CTkFrame(self, fg_color=C["painel"], corner_radius=0, width=370)
        self.esq.grid(row=0, column=0, sticky="nsew")
        self.esq.grid_propagate(False)

        self.dir = ctk.CTkFrame(self, fg_color=C["bg"], corner_radius=0)
        self.dir.grid(row=0, column=1, sticky="nsew")
        self.dir.grid_rowconfigure(1, weight=1)
        self.dir.grid_columnconfigure(0, weight=1)

        self._build_esq()
        self._build_dir()

    def _build_esq(self):
        p = self.esq
        p.grid_rowconfigure(0, weight=1)
        p.grid_rowconfigure(1, weight=0)
        p.grid_columnconfigure(0, weight=1)

        # Área scrollável
        scroll = ctk.CTkScrollableFrame(
            p, fg_color=C["painel"],
            scrollbar_button_color=C["borda"],
            scrollbar_button_hover_color=C["hover"],
            corner_radius=0
        )
        scroll.grid(row=0, column=0, sticky="nsew")

        # Marca
        ctk.CTkLabel(scroll, text="✦  ATELIER", font=F_MARCA,
                     text_color=C["ouro"]).pack(anchor="w", padx=30, pady=(34,2))
        ctk.CTkLabel(scroll, text="Gerador\nde Livros", font=F_TITULO,
                     text_color=C["texto"], justify="left").pack(anchor="w", padx=30, pady=(0,4))
        ctk.CTkLabel(scroll, text="Transcrições  →  Obra Literária com IA",
                     font=F_SUB, text_color=C["texto2"]).pack(anchor="w", padx=30, pady=(0,24))

        ctk.CTkFrame(scroll, fg_color=C["borda"], height=1).pack(fill="x")

        # Status Ollama
        self.frame_status = ctk.CTkFrame(scroll, fg_color=C["card"], corner_radius=8)
        self.frame_status.pack(fill="x", padx=22, pady=(22,4))
        self.lbl_status = ctk.CTkLabel(
            self.frame_status, text="Verificando Ollama...",
            font=F_STATUS, text_color=C["texto2"]
        )
        self.lbl_status.pack(padx=16, pady=12)

        # Modelo
        self._lbl(scroll, "MODELO DE IA", top=18)
        nomes = [f"{mid}  ·  {desc}" for mid, desc in MODELOS_CONHECIDOS]
        self.combo_modelo = ctk.CTkComboBox(
            scroll, values=nomes,
            fg_color=C["entrada"], border_color=C["borda"],
            button_color=C["ouro"], button_hover_color=C["ouro_esc"],
            dropdown_fg_color=C["card"], text_color=C["texto"],
            font=F_COMBO, height=40, corner_radius=6,
            command=self._on_modelo_change
        )
        self.combo_modelo.pack(fill="x", padx=22, pady=(6,0))
        self.combo_modelo.set(nomes[0])

        self.lbl_modelo_info = ctk.CTkLabel(
            scroll, text="", font=("Courier New",10),
            text_color=C["texto2"], anchor="w"
        )
        self.lbl_modelo_info.pack(fill="x", padx=22, pady=(2,0))

        # Título
        self._lbl(scroll, "TÍTULO DO LIVRO", top=16)
        self.entry_titulo = ctk.CTkEntry(
            scroll, placeholder_text="Ex.: O Futuro das Cidades",
            fg_color=C["entrada"], border_color=C["borda"],
            text_color=C["texto"], placeholder_text_color=C["texto2"],
            font=F_ENTRY, height=40, corner_radius=6
        )
        self.entry_titulo.pack(fill="x", padx=22, pady=(6,0))

        # Pasta
        self._lbl(scroll, "PASTA DOS CAPÍTULOS", top=16)
        self.lbl_pasta = self._campo_browse(scroll, "Selecionar pasta...", self._browse_pasta)

        # Esqueleto
        self._lbl(scroll, "ESQUELETO  (opcional)", top=16)
        self.lbl_esq = self._campo_browse(scroll, "Selecionar PDF de esqueleto...", self._browse_esq)

        # Capa
        self._lbl(scroll, "CAPA DO LIVRO", top=16)
        self._build_capa(scroll)

        ctk.CTkLabel(scroll, text="", height=20, fg_color="transparent").pack()

        # Zona de botões — fixa no fundo
        zona = ctk.CTkFrame(p, fg_color=C["painel"], corner_radius=0)
        zona.grid(row=1, column=0, sticky="ew")

        ctk.CTkFrame(zona, fg_color=C["borda"], height=1).pack(fill="x")

        self.btn_gerar = ctk.CTkButton(
            zona, text="Gerar Livro",
            fg_color=C["ouro"], hover_color=C["ouro_esc"],
            text_color="#0d0d0d", font=F_BTN,
            height=52, corner_radius=8, command=self._iniciar
        )
        self.btn_gerar.pack(fill="x", padx=22, pady=(18,8))

        self.btn_cancelar = ctk.CTkButton(
            zona, text="Cancelar",
            fg_color="transparent", hover_color=C["hover"],
            border_width=1, border_color=C["borda"],
            text_color=C["texto2"], font=F_BTN_SM,
            height=38, corner_radius=8, command=self._cancelar_op,
            state="disabled"
        )
        self.btn_cancelar.pack(fill="x", padx=22, pady=(0,18))

        self.prog = ctk.CTkProgressBar(
            zona, fg_color=C["card"], progress_color=C["ouro"],
            height=3, corner_radius=0
        )
        self.prog.pack(fill="x")
        self.prog.set(0)

    def _build_capa(self, p):
        frame = ctk.CTkFrame(p, fg_color=C["card"], corner_radius=8)
        frame.pack(fill="x", padx=22, pady=(6,0))

        row1 = ctk.CTkFrame(frame, fg_color="transparent")
        row1.pack(fill="x", padx=10, pady=(10,4))
        row1.grid_columnconfigure((0,1), weight=1)

        ctk.CTkButton(
            row1, text="Fazer Upload",
            fg_color=C["entrada"], hover_color=C["hover"],
            border_width=1, border_color=C["borda"],
            text_color=C["texto"], font=F_BTN_SM,
            height=34, corner_radius=6, command=self._upload_capa
        ).grid(row=0, column=0, sticky="ew", padx=(0,4))

        ctk.CTkButton(
            row1, text="Gerar com IA",
            fg_color=C["ouro_esc"], hover_color=C["ouro"],
            text_color="#0d0d0d", font=F_BTN_SM,
            height=34, corner_radius=6, command=self._abrir_dialogo_capa
        ).grid(row=0, column=1, sticky="ew", padx=(4,0))

        self.lbl_capa_status = ctk.CTkLabel(
            frame, text="Nenhuma capa selecionada",
            font=("Courier New",10), text_color=C["texto2"]
        )
        self.lbl_capa_status.pack(padx=10, pady=(0,8))

        self.lbl_capa_preview = ctk.CTkLabel(frame, text="")
        self.lbl_capa_preview.pack(pady=(0,4))

        self.btn_remover_capa = ctk.CTkButton(
            frame, text="Remover capa",
            fg_color="transparent", hover_color=C["hover"],
            border_width=1, border_color=C["borda"],
            text_color=C["texto2"], font=("Courier New",10),
            height=26, corner_radius=4, command=self._remover_capa
        )
        self.btn_remover_capa.pack_forget()

    def _build_dir(self):
        p = self.dir

        header = ctk.CTkFrame(p, fg_color=C["painel"], corner_radius=0, height=60)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)

        ctk.CTkLabel(header, text="Console de Execução",
                     font=("Georgia",15,"bold"), text_color=C["texto"]
                     ).pack(side="left", padx=26, pady=18)

        self.lbl_fase = ctk.CTkLabel(header, text="Em espera",
                                      font=F_STATUS, text_color=C["texto2"])
        self.lbl_fase.pack(side="right", padx=26)

        ctk.CTkButton(
            header, text="Limpar",
            fg_color="transparent", hover_color=C["hover"],
            border_width=1, border_color=C["borda"],
            text_color=C["texto2"], font=("Courier New",11),
            height=30, width=76, corner_radius=6, command=self._limpar_log
        ).pack(side="right", padx=(0,10), pady=15)

        self.log = ctk.CTkTextbox(
            p, fg_color=C["bg"], text_color=C["texto"],
            font=F_LOG, corner_radius=0,
            scrollbar_button_color=C["borda"],
            scrollbar_button_hover_color=C["hover"],
            wrap="word", state="disabled"
        )
        self.log.grid(row=1, column=0, sticky="nsew")

        for tag, cor in [("ouro",C["ouro"]),("sucesso",C["sucesso"]),
                         ("erro",C["erro"]),("aviso",C["aviso"]),("dim",C["texto2"])]:
            self.log._textbox.tag_configure(tag, foreground=cor)

        self._log("  " + "─"*52, "dim")
        self._log("  ATELIER — Gerador de Livro com IA Local", "ouro")
        self._log("  " + "─"*52, "dim")
        self._log("")
        self._log("  Configure os campos à esquerda e clique em  Gerar Livro.")
        self._log("")

    # ── Helpers UI ───────────────────────────────────────────

    def _lbl(self, p, txt, top=12):
        ctk.CTkLabel(p, text=txt, font=F_LABEL,
                     text_color=C["ouro"], anchor="w"
                     ).pack(fill="x", padx=22, pady=(top,0))

    def _campo_browse(self, p, placeholder, cmd):
        frame = ctk.CTkFrame(p, fg_color=C["entrada"], corner_radius=6,
                              border_width=1, border_color=C["borda"])
        frame.pack(fill="x", padx=22, pady=(6,0))
        frame.grid_columnconfigure(0, weight=1)
        lbl = ctk.CTkLabel(frame, text=placeholder, anchor="w",
                            font=("Courier New",11), text_color=C["texto2"])
        lbl.grid(row=0, column=0, padx=12, pady=10, sticky="ew")
        ctk.CTkButton(
            frame, text="…", width=34, height=30,
            fg_color=C["card"], hover_color=C["hover"],
            text_color=C["ouro"], font=("Georgia",15),
            corner_radius=4, command=lambda: cmd(lbl)
        ).grid(row=0, column=1, padx=(0,6), pady=5)
        return lbl

    # ── Capa ─────────────────────────────────────────────────

    def _upload_capa(self):
        path = filedialog.askopenfilename(
            title="Selecionar imagem de capa",
            filetypes=[("Imagens","*.png *.jpg *.jpeg *.webp")]
        )
        if path:
            self._definir_capa(path)

    def _remover_capa(self):
        self._capa_path = None
        self.lbl_capa_status.configure(text="Nenhuma capa selecionada", text_color=C["texto2"])
        self.lbl_capa_preview.configure(image=None, text="")
        self.btn_remover_capa.pack_forget()

    def _definir_capa(self, path):
        self._capa_path = path
        nome = os.path.basename(path)
        self.lbl_capa_status.configure(
            text=f"{nome[:40]}{'...' if len(nome)>40 else ''}",
            text_color=C["sucesso"]
        )
        try:
            img = Image.open(path)
            img.thumbnail((110, 155))
            ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
            self.lbl_capa_preview.configure(image=ctk_img, text="")
            self.lbl_capa_preview._image = ctk_img
        except:
            pass
        self.btn_remover_capa.pack(pady=(0,8))

    def _abrir_dialogo_capa(self):
        d = ctk.CTkToplevel(self)
        d.title("Gerar Capa com IA")
        d.geometry("520x380")
        d.configure(fg_color=C["painel"])
        d.grab_set()

        ctk.CTkLabel(d, text="Gerar Capa com Inteligência Artificial",
                     font=("Georgia",15,"bold"), text_color=C["texto"]
                     ).pack(padx=30, pady=(28,6))
        ctk.CTkLabel(d,
            text="Descreva o visual ou tema da capa.\n"
                 "Gera localmente (instantâneo) ou tenta online (Pollinations.ai).",
            font=("Georgia",12), text_color=C["texto2"], justify="center"
        ).pack(padx=30, pady=(0,16))

        entry = ctk.CTkEntry(d,
            placeholder_text="Ex.: floresta sombria, cidade futurista, montanhas ao amanhecer...",
            fg_color=C["entrada"], border_color=C["borda"],
            text_color=C["texto"], placeholder_text_color=C["texto2"],
            font=F_ENTRY, height=44, corner_radius=6
        )
        entry.pack(fill="x", padx=30, pady=(0,10))

        # Opção online/local
        var_modo = tk.StringVar(value="local")
        frame_modo = ctk.CTkFrame(d, fg_color="transparent")
        frame_modo.pack(fill="x", padx=30, pady=(0,10))
        ctk.CTkRadioButton(frame_modo, text="Local (sempre funciona, instantâneo)",
            variable=var_modo, value="local",
            text_color=C["texto"], font=("Georgia",12),
            fg_color=C["ouro"], hover_color=C["ouro_esc"]
        ).pack(side="left", padx=(0,20))
        ctk.CTkRadioButton(frame_modo, text="Online via Pollinations.ai",
            variable=var_modo, value="online",
            text_color=C["texto"], font=("Georgia",12),
            fg_color=C["ouro"], hover_color=C["ouro_esc"]
        ).pack(side="left")

        lbl_info = ctk.CTkLabel(d, text="", font=F_STATUS, text_color=C["texto2"])
        lbl_info.pack()

        def gerar():
            descricao = entry.get().strip()
            titulo    = self.entry_titulo.get().strip() or "Meu Livro"
            modo      = var_modo.get()
            if not descricao:
                lbl_info.configure(text="Descreva o tema da capa.", text_color=C["aviso"])
                return
            btn.configure(state="disabled", text="Gerando...")
            msg = "Gerando capa localmente..." if modo == "local" else "Conectando a Pollinations.ai..."
            lbl_info.configure(text=msg, text_color=C["texto2"])

            def tarefa():
                try:
                    if modo == "online":
                        path = tentar_capa_online(titulo, descricao, self._log)
                        if path is None:
                            # fallback automático para local
                            self.after(0, lambda: lbl_info.configure(
                                text="Online falhou — gerando localmente...", text_color=C["aviso"]))
                            path = gerar_capa_local(titulo, descricao)
                            metodo = "local (fallback)"
                        else:
                            metodo = "Pollinations.ai"
                    else:
                        path = gerar_capa_local(titulo, descricao)
                        metodo = "local"

                    self.after(0, lambda p=path, m=metodo: [
                        self._definir_capa(p),
                        lbl_info.configure(text=f"Capa gerada ({m})!", text_color=C["sucesso"]),
                        btn.configure(state="normal", text="Gerar novamente"),
                        self._log(f"  [ok] Capa gerada via {m}: {p}", "sucesso")
                    ])
                except Exception as e:
                    msg_e = str(e)[:70]
                    self.after(0, lambda m=msg_e: [
                        lbl_info.configure(text=f"Erro: {m}", text_color=C["erro"]),
                        btn.configure(state="normal", text="Tentar novamente"),
                        self._log(f"  [erro] Capa: {m}", "erro")
                    ])

            threading.Thread(target=tarefa, daemon=True).start()

        btn = ctk.CTkButton(d, text="Gerar Capa",
            fg_color=C["ouro"], hover_color=C["ouro_esc"],
            text_color="#0d0d0d", font=F_BTN,
            height=46, corner_radius=8, command=gerar
        )
        btn.pack(fill="x", padx=30, pady=(10,0))

    # ── Browse ────────────────────────────────────────────────

    def _browse_pasta(self, lbl):
        pasta = filedialog.askdirectory(title="Pasta com os capítulos em PDF")
        if pasta:
            lbl.configure(text=pasta, text_color=C["texto"])

    def _browse_esq(self, lbl):
        f = filedialog.askopenfilename(title="PDF de Esqueleto",
                                       filetypes=[("PDF","*.pdf")])
        if f:
            lbl.configure(text=f, text_color=C["texto"])

    # ── Ollama ────────────────────────────────────────────────

    def _verificar_ollama(self):
        def t():
            online     = ollama_online()
            instalados = listar_modelos_instalados() if online else []
            self.after(0, lambda: self._update_status(online, instalados))
        threading.Thread(target=t, daemon=True).start()

    def _update_status(self, online, instalados):
        self._instalados = instalados
        if online and instalados:
            self.lbl_status.configure(
                text=f"Ollama online  ·  {len(instalados)} modelo(s)",
                text_color=C["sucesso"])
            ids_conhecidos = {mid for mid, _ in MODELOS_CONHECIDOS}
            extras = [m for m in instalados if m not in ids_conhecidos]
            nomes = [f"{mid}  ·  {desc}" for mid, desc in MODELOS_CONHECIDOS]
            nomes += [f"{m}  ·  Instalado" for m in extras]
            self.combo_modelo.configure(values=nomes)
            self._on_modelo_change(self.combo_modelo.get())
        elif online:
            self.lbl_status.configure(
                text="Ollama online, sem modelos\nExecute: ollama pull llama3",
                text_color=C["aviso"])
        else:
            self.lbl_status.configure(
                text="Ollama offline — inicie com: ollama serve",
                text_color=C["erro"])

    def _on_modelo_change(self, valor):
        mid = valor.split("  ·  ")[0].strip()
        if mid in self._instalados:
            self.lbl_modelo_info.configure(
                text="  Instalado e pronto para uso.", text_color=C["sucesso"])
        else:
            self.lbl_modelo_info.configure(
                text=f"  Nao instalado. Execute: ollama pull {mid}",
                text_color=C["aviso"])

    def _modelo_selecionado(self):
        return self.combo_modelo.get().split("  ·  ")[0].strip()

    # ── Log ───────────────────────────────────────────────────

    def _log(self, texto, tipo="normal", prefixo=True):
        self._log_q.put((texto, tipo, prefixo))

    def _flush_log(self):
        try:
            while True:
                texto, tipo, prefixo = self._log_q.get_nowait()
                self.log.configure(state="normal")
                linha = (texto + "\n") if prefixo else texto
                tag = tipo if tipo in ("ouro","sucesso","erro","aviso","dim") else None
                if tag:
                    self.log._textbox.insert("end", linha, tag)
                else:
                    self.log._textbox.insert("end", linha)
                self.log._textbox.see("end")
                self.log.configure(state="disabled")
        except queue.Empty:
            pass
        self.after(60, self._flush_log)

    def _limpar_log(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

    # ── Pipeline ──────────────────────────────────────────────

    def _iniciar(self):
        if self._gerando:
            return
        pasta  = self.lbl_pasta.cget("text")
        titulo = self.entry_titulo.get().strip() or "Meu Livro"
        modelo = self._modelo_selecionado()
        esq_p  = self.lbl_esq.cget("text")

        if pasta in ("Selecionar pasta...", ""):
            self._log("  [erro] Selecione a pasta com os capítulos.", "erro")
            return
        if not os.path.isdir(pasta):
            self._log(f"  [erro] Pasta não encontrada: {pasta}", "erro")
            return

        self._cancelar = False
        self._gerando  = True
        self.btn_gerar.configure(state="disabled", text="Gerando...")
        self.btn_cancelar.configure(state="normal")
        self.prog.set(0)

        threading.Thread(
            target=self._pipeline,
            args=(pasta, titulo, modelo, esq_p),
            daemon=True
        ).start()

    def _cancelar_op(self):
        self._cancelar = True
        self._log("\n  [aviso] Cancelamento solicitado...", "aviso")

    def _pipeline(self, pasta, titulo, modelo, esq_path):
        log    = self._log
        cancel = lambda: self._cancelar

        def sep(): log("  " + "─"*52, "dim")

        sep()
        log(f"  Iniciando:  {titulo}", "ouro")
        sep()
        log("")

        # Esqueleto
        esqueleto = ""
        esq_valido = esq_path and os.path.isfile(esq_path)
        if esq_valido:
            log(f"  Carregando esqueleto: {os.path.basename(esq_path)}")
            esqueleto = extrair_texto_pdf(esq_path)
            log(f"  [ok] {len(esqueleto)} caracteres.", "sucesso")
        log("")

        bloco_esq = ""
        if esqueleto:
            esq_r = esqueleto[:2500] + "\n[...]" if len(esqueleto) > 2500 else esqueleto
            bloco_esq = BLOCO_ESQ_TMPL.format(esqueleto=esq_r)

        # PDFs
        pdfs = sorted(glob.glob(os.path.join(pasta, "*.pdf")), key=chave_natural)
        if not pdfs:
            log("  [erro] Nenhum PDF encontrado na pasta.", "erro")
            self.after(0, self._fin)
            return

        log(f"  {len(pdfs)} capítulo(s) encontrado(s):", "dim")
        for i, p in enumerate(pdfs, 1):
            log(f"    {i:>2}. {os.path.basename(p)}", "dim")
        log("")

        capitulos = []
        total = len(pdfs) + 1  # +1 para conclusão

        for i, caminho in enumerate(pdfs, 1):
            if cancel():
                log("\n  [aviso] Cancelado.", "aviso")
                self.after(0, self._fin)
                return

            self.after(0, lambda v=(i-1)/total: self.prog.set(v))
            self.after(0, lambda i=i, n=len(pdfs):
                self.lbl_fase.configure(text=f"Capítulo {i}/{n}"))

            log(f"  [{i}/{len(pdfs)}]  {os.path.basename(caminho)}")
            trans = extrair_texto_pdf(caminho)
            if not trans:
                log("  [aviso] Sem texto — ignorado.", "aviso")
                log("")
                continue

            log(f"  {len(trans)} chars extraídos.", "dim")
            if len(trans) > 6000:
                trans = trans[:6000]

            prompt = PROMPT_CAP.format(
                numero=i, transcricao=trans, bloco_esqueleto=bloco_esq)

            log(f"  Enviando ao Ollama ({modelo})...", "dim")
            resp = chamar_ollama(modelo, prompt, 4000, log, cancel)
            cap  = parsear_cap(resp, i)
            capitulos.append(cap)

            nr = len(cap.get("referencias", []))
            nb = sum(1 for b in cap.get("blocos",[]) if b["tipo"] == "subtitulo")
            log(f"  [ok]  '{cap['titulo']}'  —  {nb} seção(ões), {nr} ref.", "sucesso")
            log("")

        if not capitulos:
            log("  [erro] Nenhum capítulo gerado.", "erro")
            self.after(0, self._fin)
            return

        # Conclusão geral
        if not cancel():
            self.after(0, lambda: self.lbl_fase.configure(text="Conclusão"))
            self.after(0, lambda: self.prog.set(len(pdfs)/total))
            log("  Gerando conclusão geral do livro...")
            resumos = "".join(
                f"Capitulo {i} — {c['titulo']}:\n"
                + " ".join(b["conteudo"] for b in c.get("blocos",[])
                           if b["tipo"]=="texto")[:300]
                + "\n\n"
                for i, c in enumerate(capitulos, 1)
            )
            resp_co = chamar_ollama(
                modelo,
                PROMPT_CO.format(resumos=resumos, bloco_esqueleto=bloco_esq),
                1800, log, cancel
            )
            conclusao = limpar_markdown(resp_co)
            log("  [ok] Conclusão gerada.", "sucesso")
            log("")
        else:
            conclusao = ""

        # Referências no console
        sep()
        log("  Referências coletadas:", "ouro")
        total_refs = 0
        for i, c in enumerate(capitulos, 1):
            refs = c.get("referencias", [])
            total_refs += len(refs)
            if refs:
                log(f"  Cap. {i} — {c['titulo']}", "dim")
                for ref in refs:
                    log(f"    {ref}", "dim")
        log(f"\n  Total: {total_refs} referência(s).", "dim")
        sep()
        log("")

        # PDF
        self.after(0, lambda: self.lbl_fase.configure(text="Gerando PDF"))
        self.after(0, lambda: self.prog.set(0.95))
        arquivo = os.path.join(pasta, f"{titulo}.pdf")
        log(f"  Gerando PDF → {arquivo}")
        try:
            gerar_pdf(capitulos, conclusao, titulo, arquivo,
                      bool(esqueleto), self._capa_path)
            self.after(0, lambda: self.prog.set(1.0))
            log("")
            sep()
            log("  Livro gerado com sucesso!", "sucesso")
            log(f"  {arquivo}", "ouro")
            sep()
        except Exception as e:
            log(f"  [erro] Falha ao gerar PDF: {e}", "erro")

        self.after(0, self._fin)

    def _fin(self):
        self._gerando  = False
        self._cancelar = False
        self.btn_gerar.configure(state="normal", text="Gerar Livro")
        self.btn_cancelar.configure(state="disabled")
        self.lbl_fase.configure(text="Concluído")


if __name__ == "__main__":
    app = App()
    app.mainloop()