def test_pagina_inicial_carrega(client):
    """A página inicial deve carregar e devolver HTML (não JSON)."""
    resposta = client.get("/")
    assert resposta.status_code == 200
    assert "Encurtador" in resposta.text


def test_encurtar_url_valida(client):
    """Encurtar uma URL válida deve funcionar e devolver um código de 6 caracteres."""
    resposta = client.post("/encurtar", json={"link_longo": "https://www.google.com"})

    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["Status"] == "Sucesso"
    assert len(dados["codigo"]) == 6
    assert dados["url_curta"].endswith(dados["codigo"])


def test_encurtar_url_invalida_retorna_erro(client):
    """Uma string que não é URL deve ser rejeitada pelo Pydantic (422)."""
    resposta = client.post("/encurtar", json={"link_longo": "isso-nao-e-uma-url"})
    assert resposta.status_code == 422


def test_encurtar_dominio_bloqueado_retorna_erro(client):
    """Domínios da lista de bloqueio (localhost, etc.) devem ser rejeitados."""
    resposta = client.post("/encurtar", json={"link_longo": "http://localhost/algo"})
    assert resposta.status_code == 400


def test_redirecionamento_funciona(client):
    """Depois de encurtar, acessar o código deve redirecionar pra URL original."""
    criacao = client.post("/encurtar", json={"link_longo": "https://www.python.org"})
    codigo = criacao.json()["codigo"]

    resposta = client.get(f"/{codigo}", follow_redirects=False)

    assert resposta.status_code == 307
    assert resposta.headers["location"] == "https://www.python.org/"


def test_codigo_inexistente_retorna_404(client):
    """Acessar um código que nunca foi criado deve devolver 404."""
    resposta = client.get("/codigoquenaoexiste")
    assert resposta.status_code == 404


def test_cliques_sao_contabilizados(client):
    """Cada acesso ao link curto deve somar 1 no contador de cliques."""
    criacao = client.post("/encurtar", json={"link_longo": "https://www.wikipedia.org"})
    codigo = criacao.json()["codigo"]

    client.get(f"/{codigo}", follow_redirects=False)
    client.get(f"/{codigo}", follow_redirects=False)

    stats = client.get(f"/stats/{codigo}")

    assert stats.status_code == 200
    assert stats.json()["cliques"] == 2


def test_stats_codigo_inexistente_retorna_404(client):
    """Consultar estatísticas de um código inexistente deve devolver 404."""
    resposta = client.get("/stats/naoexiste")
    assert resposta.status_code == 404