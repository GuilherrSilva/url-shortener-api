🔗 Encurtador de URLs

API de encurtamento de links construída com FastAPI e SQLite, com interface web, rastreamento de cliques e proteções básicas de segurança (rate limiting e bloqueio de domínios).


Projeto desenvolvido como parte do meu aprendizado em Python e desenvolvimento de APIs, aplicando boas práticas de validação de dados, testes automatizados e segurança.

https://github.com/user-attachments/assets/35ead1ca-cd98-48bd-8e18-fb23ccc3b344

🚀 Demo ao vivo

Acesse o projeto aqui: https://url-shortener-api-production-1a73.up.railway.app


✨ Funcionalidades


Encurtamento de links via interface web simples (sem precisar saber o que é uma API)
Geração de código curto único, com verificação de colisão
Redirecionamento automático do link curto para a URL original
Rastreamento de cliques por link, com endpoint de estatísticas (/stats/{codigo})
Rate limiting por IP, para evitar abuso da API
Bloqueio de domínios de risco (localhost, IPs privados) na criação de links
Validação de URLs com Pydantic (HttpUrl)
Prevenção de SQL Injection via queries parametrizadas
Testes automatizados cobrindo os principais fluxos e casos de erro



🛠️ Tecnologias


FastAPI — framework web
SQLite — banco de dados
Pydantic — validação de dados
Pytest — testes automatizados
HTML, CSS e JavaScript puro para a interface



🧠 Decisões técnicas

Algumas escolhas de implementação que valem destaque:


Geração de código com verificação de unicidade: em vez de apenas sortear um código aleatório, o sistema verifica no banco se ele já existe antes de aceitá-lo, evitando erros de integridade (PRIMARY KEY duplicada).
Rate limiting em memória: implementado manualmente com uma janela deslizante por IP. É uma solução adequada para uma aplicação de instância única; em um cenário com múltiplos servidores, a evolução natural seria usar um armazenamento compartilhado como Redis.
Isolamento de testes: os testes rodam contra um banco de dados temporário (via fixture do pytest), garantindo que nunca interferem nos dados reais da aplicação.



📦 Como rodar localmente

Pré-requisitos


Python 3.10+


Instalação

bash# Clone o repositório
git clone https://github.com/GuilherrSilva/url-shortener-api
cd url-shortener-api

# Instale as dependências
pip install -r requirements.txt

Executando

bashpython main.py

Acesse http://127.0.0.1:8000 no navegador.

A documentação interativa da API (Swagger) fica disponível em http://127.0.0.1:8000/docs.


✅ Rodando os testes

bashpip install pytest
pytest tests/ -v


📁 Estrutura do projeto

.
├── main.py              # Aplicação FastAPI (rotas, lógica, interface)
├── requirements.txt      # Dependências do projeto
├── tests/
│   ├── conftest.py       # Configuração e fixtures dos testes
│   └── test_main.py      # Testes automatizados
└── README.md


🗺️ Possíveis evoluções futuras


 Autenticação de usuários (cada um gerencia seus próprios links)
 Expiração de links (TTL)
 Migração para PostgreSQL + Docker
 Migrações de banco com Alembic



📄 Licença

Este projeto está sob a licença MIT — veja o arquivo LICENSE para mais detalhes.


👤 Autor

Guilherr Silva


