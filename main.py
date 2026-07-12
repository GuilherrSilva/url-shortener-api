import random
import sqlite3
import string
import time
from collections import defaultdict
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse, HTMLResponse
from pydantic import BaseModel, HttpUrl

app = FastAPI()

CAMINHO_BANCO = Path(__file__).parent / "links.db"


def iniciar_banco():
    with sqlite3.connect(CAMINHO_BANCO) as conexao:
        cursor = conexao.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS encurtador (
                codigo TEXT PRIMARY KEY,
                url_original TEXT NOT NULL,
                cliques INTEGER NOT NULL DEFAULT 0,
                criado_em TEXT NOT NULL
            )
        """)
        conexao.commit()


iniciar_banco()


class LinkRequest(BaseModel):
    link_longo: HttpUrl


def gerar_codigo_unico(cursor, tamanho: int = 6) -> str:
    caracteres = string.ascii_letters + string.digits
    while True:
        codigo = "".join(random.choices(caracteres, k=tamanho))
        cursor.execute("SELECT 1 FROM encurtador WHERE codigo = ?", (codigo,))
        if cursor.fetchone() is None:
            return codigo


# ---------------------------------------------------------------------------
# SEGURANÇA: rate limiting simples baseado em memória.
# Guarda, pra cada IP, os horários das últimas requisições. Se o IP passar de
# um limite dentro de uma janela de tempo, é bloqueado temporariamente.
#
# Limitação importante: isso é um limitador "in-memory" — funciona bem pra
# projeto de portfólio/estudo rodando em um único processo, mas não é o
# ideal pra produção com múltiplos servidores (nesse caso o certo seria usar
# Redis). Vale mencionar essa limitação no seu README, mostra que você
# entende o trade-off.
# ---------------------------------------------------------------------------
HISTORICO_REQUISICOES = defaultdict(list)
LIMITE_REQUISICOES = 10       # máximo de requisições
JANELA_SEGUNDOS = 60          # por minuto


def verificar_rate_limit(ip: str):
    agora = time.time()
    historico = HISTORICO_REQUISICOES[ip]

    # Remove requisições antigas (fora da janela de tempo)
    historico[:] = [t for t in historico if agora - t < JANELA_SEGUNDOS]

    if len(historico) >= LIMITE_REQUISICOES:
        raise HTTPException(
            status_code=429,
            detail=f"Muitas requisições. Tente novamente em até {JANELA_SEGUNDOS} segundos.",
        )

    historico.append(agora)


# ---------------------------------------------------------------------------
# SEGURANÇA: bloqueio de domínios óbvios de risco (localhost, IPs privados).
# Isso evita que alguém use seu encurtador pra mascarar links que apontam
# pra dentro da sua própria rede/servidor (ataque conhecido como SSRF-ish
# quando o link é usado por um sistema automatizado, ou phishing quando é
# usado por humanos). Não é uma lista exaustiva, mas é uma primeira camada.
# ---------------------------------------------------------------------------
DOMINIOS_BLOQUEADOS = ["localhost", "127.0.0.1", "0.0.0.0", "169.254.169.254"]


def validar_url_segura(url: str):
    url_lower = url.lower()
    for dominio in DOMINIOS_BLOQUEADOS:
        if dominio in url_lower:
            raise HTTPException(
                status_code=400,
                detail="Este domínio não é permitido por motivos de segurança.",
            )


# ---------------------------------------------------------------------------
# INTERFACE WEB: página HTML simples com um formulário.
# Em vez de exigir que o usuário use o /docs ou curl, ele só abre o site,
# cola o link, e vê o resultado na tela. O JavaScript dentro do HTML faz uma
# chamada "fetch" pro endpoint POST /encurtar (o mesmo que já existia) e
# escreve a resposta na página, sem precisar recarregar.
# ---------------------------------------------------------------------------
PAGINA_HTML = """
<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <title>Encurtador de URLs</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 500px; margin: 60px auto; padding: 0 20px; }
        input[type=text] { width: 100%; padding: 10px; font-size: 16px; box-sizing: border-box; }
        button { padding: 10px 20px; font-size: 16px; margin-top: 10px; cursor: pointer; }
        #resultado { margin-top: 20px; padding: 15px; background: #f0f0f0; border-radius: 6px; display: none; }
        #erro { color: red; margin-top: 10px; display: none; }
        a { word-break: break-all; }
    </style>
</head>
<body>
    <h1>Encurtador de URLs</h1>
    <input type="text" id="link" placeholder="Cole seu link aqui (https://...)">
    <button onclick="encurtar()">Encurtar</button>

    <div id="erro"></div>
    <div id="resultado">
        <p>Link curto: <a id="linkCurto" href="#" target="_blank"></a></p>
    </div>

    <script>
        async function encurtar() {
            const link = document.getElementById('link').value;
            const divErro = document.getElementById('erro');
            const divResultado = document.getElementById('resultado');
            divErro.style.display = 'none';
            divResultado.style.display = 'none';

            try {
                const resposta = await fetch('/encurtar', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ link_longo: link })
                });

                const dados = await resposta.json();

                if (!resposta.ok) {
                    divErro.textContent = dados.detail || 'Erro ao encurtar o link.';
                    divErro.style.display = 'block';
                    return;
                }

                const elemento = document.getElementById('linkCurto');
                elemento.href = dados.url_curta;
                elemento.textContent = dados.url_curta;
                divResultado.style.display = 'block';
            } catch (e) {
                divErro.textContent = 'Não foi possível conectar ao servidor.';
                divErro.style.display = 'block';
            }
        }
    </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def pagina_inicial():
    return PAGINA_HTML


@app.post("/encurtar")
def encurtar_url(dados: LinkRequest, request: Request):
    verificar_rate_limit(request.client.host)
    validar_url_segura(str(dados.link_longo))

    with sqlite3.connect(CAMINHO_BANCO) as conexao:
        cursor = conexao.cursor()
        codigo = gerar_codigo_unico(cursor)
        cursor.execute(
            "INSERT INTO encurtador (codigo, url_original, cliques, criado_em) "
            "VALUES (?, ?, 0, datetime('now'))",
            (codigo, str(dados.link_longo)),
        )
        conexao.commit()

    link_curto = f"{request.base_url}{codigo}"
    return {
        "Status": "Sucesso",
        "url_original": str(dados.link_longo),
        "url_curta": link_curto,
        "codigo": codigo,
    }


@app.get("/{codigo}")
def redirecionar(codigo: str):
    with sqlite3.connect(CAMINHO_BANCO) as conexao:
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT url_original FROM encurtador WHERE codigo = ?", (codigo,)
        )
        resultado = cursor.fetchone()

        if resultado is None:
            raise HTTPException(status_code=404, detail="Link encurtador não encontrado")

        # Soma 1 clique cada vez que o link é acessado.
        cursor.execute(
            "UPDATE encurtador SET cliques = cliques + 1 WHERE codigo = ?", (codigo,)
        )
        conexao.commit()

    # CORREÇÃO: Usar resultado[0] para pegar a string da URL, não a tupla inteira
    return RedirectResponse(url=resultado[0])


@app.get("/stats/{codigo}")
def estatisticas(codigo: str):
    with sqlite3.connect(CAMINHO_BANCO) as conexao:
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT url_original, cliques, criado_em FROM encurtador WHERE codigo = ?",
            (codigo,),
        )
        resultado = cursor.fetchone()

    if resultado is None:
        raise HTTPException(status_code=404, detail="Link encurtador não encontrado")

    # FINALIZAÇÃO: Fechamento correto do dicionário de retorno
    return {
        "codigo": codigo,
        "url_original": resultado[0],
        "cliques": resultado[1],
        "criado_em": resultado[2]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

