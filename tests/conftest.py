import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Adiciona a pasta raiz do projeto (onde está o main.py) ao caminho de busca
# do Python, já que o arquivo de teste está uma pasta abaixo (tests/).
sys.path.insert(0, str(Path(__file__).parent.parent))
import main  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Cria um cliente de teste com um banco de dados temporário e isolado.

    Por quê isso é importante:
    - Sem isso, os testes escreveriam no SEU links.db de verdade, misturando
      dados de teste com dados reais.
    - "tmp_path" é uma pasta temporária que o próprio pytest cria e apaga
      sozinho depois do teste - cada teste ganha a sua, limpa.
    - "monkeypatch" troca temporariamente o valor de CAMINHO_BANCO só durante
      esse teste, e desfaz a troca automaticamente no final.
    """
    banco_teste = tmp_path / "test_links.db"
    monkeypatch.setattr(main, "CAMINHO_BANCO", banco_teste)
    main.iniciar_banco()

    # Zera o histórico de rate limit entre testes, senão um teste "gasta"
    # o limite de requisições do próximo teste (já que os dois usam o
    # mesmo IP de teste internamente).
    main.HISTORICO_REQUISICOES.clear()

    return TestClient(main.app)