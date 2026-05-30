# 🏦 API RESTful Bancária com FastAPI

API assíncrona profissional para gerenciar operações bancárias (depósitos, saques) vinculadas a contas correntes.

## ✨ Características

- ✅ **Totalmente Assíncrona** - FastAPI + SQLAlchemy async
- ✅ **Banco de Dados Flexível** - SQLite (dev) e PostgreSQL (prod)
- ✅ **Operações Bancárias Seguras** - Validações e transações ACID
- ✅ **Documentação Automática** - Swagger/OpenAPI integrado
- ✅ **Validação de Dados** - Pydantic com validações customizadas
- ✅ **CORS Habilitado** - Chamadas cross-origin
- ✅ **Logging Completo** - Rastreamento de operações
- ✅ **Tratamento de Erros** - Exceções HTTP padronizadas
- ✅ **Escalável** - Pool de conexões e otimizações

---

## 🚀 Instalação Rápida

### 1. Clonar/Preparar Projeto
```bash
# Criar pasta do projeto
mkdir api-bancaria
cd api-bancaria

# Copiar arquivos: main.py, models.py, schemas.py, crud.py, database.py
```

### 2. Instalar Dependências
```bash
# Criar ambiente virtual
python -m venv venv

# Ativar ambiente
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Instalar dependências
pip install -r requirements.txt
```

### 3. Rodar a API
```bash
# Desenvolvimento (com reload automático)
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Produção
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 4. Acessar a API
- 🌐 **API**: http://localhost:8000
- 📚 **Swagger Docs**: http://localhost:8000/api/docs
- 📖 **ReDoc**: http://localhost:8000/api/redoc

---

## 📋 Estrutura do Projeto

```
api-bancaria/
├── main.py              # Aplicação principal FastAPI
├── models.py            # Modelos SQLAlchemy
├── schemas.py           # Schemas Pydantic (validação)
├── crud.py              # Operações de banco de dados
├── database.py          # Configuração do banco
├── requirements.txt     # Dependências
└── banco_dados.db       # Banco de dados SQLite (criado automaticamente)
```

---

## 🔌 Endpoints da API

### Health Check
```http
GET /
GET /health
```

### 💰 Contas Correntes

#### Criar Conta
```http
POST /api/v1/contas
Content-Type: application/json

{
  "nome": "João Silva Santos",
  "cpf": "12345678900",
  "email": "joao@example.com",
  "saldo_inicial": 1000.00,
  "limite_credito": 5000.00
}
```

**Resposta (201):**
```json
{
  "numero_conta": "ACC-a1b2c3d4",
  "nome": "João Silva Santos",
  "cpf": "12345678900",
  "email": "joao@example.com",
  "saldo": 1000.00,
  "limite_credito": 5000.00,
  "ativa": 1,
  "data_criacao": "2024-01-15T10:30:00",
  "data_atualizacao": "2024-01-15T10:30:00",
  "saldo_disponivel": 6000.00,
  "total_operacoes": 0
}
```

#### Obter Conta
```http
GET /api/v1/contas/ACC-a1b2c3d4
```

#### Listar Contas
```http
GET /api/v1/contas?skip=0&limit=10
```

---

### 💵 Operações Bancárias

#### Realizar Depósito
```http
POST /api/v1/operacoes/deposito
Content-Type: application/json

{
  "numero_conta": "ACC-a1b2c3d4",
  "valor": 500.00,
  "descricao": "Depósito de salário"
}
```

**Resposta (201):**
```json
{
  "id_operacao": "op-12345678",
  "numero_conta": "ACC-a1b2c3d4",
  "tipo": "DEPOSITO",
  "valor": 500.00,
  "descricao": "Depósito de salário",
  "status": "CONCLUIDA",
  "saldo_apos": 1500.00,
  "data_operacao": "2024-01-15T10:35:00",
  "numero_conta_destino": null,
  "tempo_desde_operacao": "Agora"
}
```

#### Realizar Saque
```http
POST /api/v1/operacoes/saque
Content-Type: application/json

{
  "numero_conta": "ACC-a1b2c3d4",
  "valor": 200.00,
  "descricao": "Saque para compras"
}
```

---

### 📊 Histórico de Operações

#### Obter Histórico
```http
GET /api/v1/contas/ACC-a1b2c3d4/historico?skip=0&limit=20&tipo=DEPOSITO
```

**Parâmetros:**
- `skip`: Número de registros a pular (padrão: 0)
- `limit`: Número máximo de registros (padrão: 50)
- `tipo`: Filtrar por tipo (DEPOSITO, SAQUE) - opcional

---

## 📚 Exemplos com cURL

### Criar Conta
```bash
curl -X POST "http://localhost:8000/api/v1/contas" \
  -H "Content-Type: application/json" \
  -d '{
    "nome": "Maria Silva",
    "cpf": "98765432100",
    "email": "maria@example.com",
    "saldo_inicial": 2000.00,
    "limite_credito": 10000.00
  }'
```

### Depositar
```bash
curl -X POST "http://localhost:8000/api/v1/operacoes/deposito" \
  -H "Content-Type: application/json" \
  -d '{
    "numero_conta": "ACC-a1b2c3d4",
    "valor": 500.00,
    "descricao": "Depósito"
  }'
```

### Sacar
```bash
curl -X POST "http://localhost:8000/api/v1/operacoes/saque" \
  -H "Content-Type: application/json" \
  -d '{
    "numero_conta": "ACC-a1b2c3d4",
    "valor": 100.00,
    "descricao": "Saque"
  }'
```

### Listar Histórico
```bash
curl "http://localhost:8000/api/v1/contas/ACC-a1b2c3d4/historico"
```

---

## 🔐 Validações

### Conta Corrente
- ✅ **Nome**: Mínimo 3, máximo 150 caracteres, apenas letras
- ✅ **CPF**: 11 dígitos, único e válido
- ✅ **Email**: Formato válido e único
- ✅ **Saldo Inicial**: 0 a 1.000.000
- ✅ **Limite Crédito**: 0 a 100.000

### Depósito
- ✅ **Valor**: Maior que 0, máximo 1.000.000
- ✅ **Conta**: Deve existir e estar ativa

### Saque
- ✅ **Valor**: Maior que 0, máximo 10.000
- ✅ **Saldo**: Deve ter saldo suficiente (saldo + limite)
- ✅ **Conta**: Deve existir e estar ativa

---

## 📊 Modelos de Dados

### ContaCorrentes
```python
{
    "id": str,                    # UUID
    "numero_conta": str,          # Único, formato ACC-XXXXX
    "nome": str,                  # Nome do titular
    "cpf": str,                   # CPF único
    "email": str,                 # Email único
    "saldo": float,               # Saldo atual
    "limite_credito": float,      # Limite disponível
    "ativa": int,                 # 1=ativa, 0=inativa
    "data_criacao": datetime,
    "data_atualizacao": datetime,
    "operacoes": [Operacoes]      # Relacionamento
}
```

### Operacoes
```python
{
    "id_operacao": str,           # UUID
    "numero_conta": str,          # FK para ContaCorrentes
    "tipo": enum,                 # DEPOSITO, SAQUE, TRANSFERENCIA
    "valor": float,               # Valor da operação
    "descricao": str,             # Descrição opcional
    "status": enum,               # PENDENTE, CONCLUIDA, FALHA
    "saldo_apos": float,          # Saldo após operação
    "data_operacao": datetime,
    "numero_conta_destino": str   # Para transferências
}
```

---

## 🗄️ Banco de Dados

### SQLite (Desenvolvimento)
```python
# Automático - usa banco local
DATABASE_URL = "sqlite+aiosqlite:///./banco_dados.db"
```

### PostgreSQL (Produção)
```bash
# Instalar driver
pip install asyncpg

# Configure a variável de ambiente
export DATABASE_URL="postgresql+asyncpg://user:password@localhost/banco_api"
```

---

## 🔄 Fluxo de Uma Operação

```
1. Cliente envia requisição
   ↓
2. FastAPI valida dados (Pydantic)
   ↓
3. CRUD busca conta no banco
   ↓
4. Valida regras de negócio
   ↓
5. Executa operação (depósito/saque)
   ↓
6. Registra operação em banco
   ↓
7. Faz commit da transação
   ↓
8. Retorna resposta JSON
   ↓
9. Logs registram tudo
```

---

## 🧪 Testes

### Criar arquivo test_api.py
```python
import pytest
from httpx import AsyncClient
from main import app

@pytest.mark.asyncio
async def test_criar_conta():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post("/api/v1/contas", json={
            "nome": "Test User",
            "cpf": "12345678900",
            "email": "test@example.com",
            "saldo_inicial": 1000
        })
        assert response.status_code == 201
        assert response.json()["numero_conta"]

@pytest.mark.asyncio
async def test_depositar():
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Criar conta primeiro
        conta = await client.post("/api/v1/contas", json={...})
        numero_conta = conta.json()["numero_conta"]
        
        # Depositar
        response = await client.post("/api/v1/operacoes/deposito", json={
            "numero_conta": numero_conta,
            "valor": 500
        })
        assert response.status_code == 201
```

### Rodar testes
```bash
pytest test_api.py -v
pytest test_api.py --asyncio-mode=auto
```

---

## 📈 Performance

### Otimizações Implementadas
- ✅ Queries assíncronas
- ✅ Connection pooling (20 conexões padrão)
- ✅ Indexes em campos frequentemente consultados
- ✅ Selectinload para evitar N+1 queries
- ✅ Lazy loading de relacionamentos
- ✅ Pool pre-ping para validar conexões

### Aumentar Performance
```python
# No database.py, ajuste:
pool_size=50        # Aumentar de 20
max_overflow=100    # Aumentar de 40
```

---

## 🔍 Logging

Todos os eventos são registrados:

```
✅ Conta criada com sucesso: ACC-a1b2c3d4
✅ Depósito realizado: op-12345 - R$ 500.00
✅ Saque realizado: op-12346 - R$ 100.00
⚠️ Conta não encontrada: ACC-invalid
❌ Saldo insuficiente. Disponível: R$ 500.00
```

### Nível de Log
```python
# No main.py
logging.basicConfig(level=logging.INFO)  # INFO, DEBUG, WARNING, ERROR
```

---

## 📝 Variáveis de Ambiente

Crie arquivo `.env`:
```bash
# Banco de Dados
DATABASE_URL=sqlite+aiosqlite:///./banco_dados.db
ECHO_SQL=False

# API
API_PORT=8000
API_HOST=0.0.0.0
DEBUG=False

# Segurança
SECRET_KEY=sua-chave-secreta-aqui
ALGORITHM=HS256
```

---

## 🚀 Deploy em Produção

### Com Gunicorn + Uvicorn
```bash
pip install gunicorn

gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Com Docker
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Com Docker Compose
```yaml
version: '3.8'
services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql+asyncpg://user:password@db/banco_api
    depends_on:
      - db
  
  db:
    image: postgres:15
    environment:
      POSTGRES_USER: user
      POSTGRES_PASSWORD: password
      POSTGRES_DB: banco_api
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

---

## 🆘 Troubleshooting

### "Conta não encontrada"
- Verifique se o número da conta está correto
- Use listagem para obter números válidos

### "Saldo insuficiente"
- Saldo deve ser >= valor do saque
- Considere limite de crédito disponível

### "Email/CPF já registrado"
- Use email ou CPF diferentes
- Ou recupare a conta existente

### Erro de conexão com banco
```python
# Verifique DATABASE_URL em database.py
# Teste com:
python -c "from database import engine; print(DATABASE_URL)"
```

---

## 📞 Suporte

Para dúvidas ou sugestões:
1. Consulte a documentação Swagger: `/api/docs`
2. Verifique logs da aplicação
3. Teste com cURL ou Postman

---

## 📄 Licença

Projeto de código aberto para fins educacionais.

---

**API Bancária RESTful** - Desenvolvida com ❤️ usando FastAPI

Versão: 1.0.0 | Status: Pronto para Produção ✅
