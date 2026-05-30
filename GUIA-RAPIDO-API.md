# 🏦 Guia Rápido - API Bancária

## ⚡ Iniciar em 5 Minutos

### 1. Instalar Python
```bash
# Verificar se tem Python 3.10+
python --version
```

### 2. Instalar Dependências
```bash
# Ativar ambiente virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Instalar dependências
pip install -r requirements.txt
```

### 3. Rodar a API
```bash
python main.py
# Ou: uvicorn main:app --reload
```

### 4. Acessar
- 🌐 **API**: http://localhost:8000
- 📚 **Docs Interativa**: http://localhost:8000/api/docs
- 📖 **Docs Alternativa**: http://localhost:8000/api/redoc

---

## 📱 Usar a API

### Opção 1: Swagger UI (Mais Fácil)
1. Abra http://localhost:8000/api/docs
2. Clique em cada operação
3. Preencha os dados
4. Clique "Try it out"
5. Veja a resposta

### Opção 2: cURL (Terminal)

#### Criar Conta
```bash
curl -X POST "http://localhost:8000/api/v1/contas" \
  -H "Content-Type: application/json" \
  -d '{
    "nome": "João Silva",
    "cpf": "12345678900",
    "email": "joao@example.com",
    "saldo_inicial": 1000.00,
    "limite_credito": 5000.00
  }'
```

#### Obter Conta
```bash
curl "http://localhost:8000/api/v1/contas/ACC-a1b2c3d4"
```

#### Depositar
```bash
curl -X POST "http://localhost:8000/api/v1/operacoes/deposito" \
  -H "Content-Type: application/json" \
  -d '{
    "numero_conta": "ACC-a1b2c3d4",
    "valor": 500.00,
    "descricao": "Depósito de teste"
  }'
```

#### Sacar
```bash
curl -X POST "http://localhost:8000/api/v1/operacoes/saque" \
  -H "Content-Type: application/json" \
  -d '{
    "numero_conta": "ACC-a1b2c3d4",
    "valor": 200.00,
    "descricao": "Saque para compras"
  }'
```

#### Ver Histórico
```bash
curl "http://localhost:8000/api/v1/contas/ACC-a1b2c3d4/historico"
```

### Opção 3: Postman

1. Importe para o Postman:
```
POST /api/v1/contas
POST /api/v1/operacoes/deposito
POST /api/v1/operacoes/saque
GET /api/v1/contas/{numero_conta}
GET /api/v1/contas/{numero_conta}/historico
```

2. Configure variável: `{{base_url}}` = `http://localhost:8000`

---

## 📊 Fluxo Exemplo

```
1. Criar uma nova conta
   └─> Retorna: numero_conta (exemplo: ACC-a1b2c3d4)

2. Depositar dinheiro
   └─> Saldo aumenta

3. Sacar dinheiro
   └─> Saldo diminui (se tiver saldo disponível)

4. Ver histórico
   └─> Lista todas as operações da conta
```

---

## 🔍 Validações Importantes

### Conta Corrente
- ✅ **Nome**: Mínimo 3 caracteres
- ✅ **CPF**: 11 dígitos únicos
- ✅ **Email**: Válido e único
- ✅ **Saldo**: 0 a 1.000.000

### Depósito
- ✅ **Valor**: Até 1.000.000
- ✅ **Conta**: Deve existir

### Saque
- ✅ **Valor**: Máximo 10.000
- ✅ **Saldo**: Deve ter disponível (saldo + limite)

---

## 🛠️ Desenvolvimento

### Rodar Testes
```bash
# Instalar pytest
pip install pytest pytest-asyncio

# Rodar testes
pytest test_api.py -v --asyncio-mode=auto

# Teste específico
pytest test_api.py::test_criar_conta_sucesso -v
```

### Logs em Tempo Real
```bash
# Ativar logs no código
# Abra main.py e mude:
logging.basicConfig(level=logging.DEBUG)  # DEBUG, INFO, WARNING
```

### Database

#### Ver dados do SQLite
```bash
# Instalar sqlite3
pip install sqlite3

# Abrir banco
sqlite3 banco_dados.db

# Ver tabelas
.tables

# Ver contas
SELECT * FROM contas_correntes;

# Ver operações
SELECT * FROM operacoes;
```

#### Resetar Banco (Desenvolvimento)
```python
# Abra Python e execute
from database import drop_db, init_db
import asyncio

asyncio.run(drop_db())  # Remove todas as tabelas
asyncio.run(init_db())  # Cria novamente
```

---

## 📋 Exemplo Prático Completo

```bash
# Terminal 1: Rodar API
python main.py

# Terminal 2: Usar a API

# 1. Criar conta
CONTA=$(curl -s -X POST "http://localhost:8000/api/v1/contas" \
  -H "Content-Type: application/json" \
  -d '{
    "nome": "João Silva",
    "cpf": "12345678900",
    "email": "joao@example.com",
    "saldo_inicial": 1000.00
  }' | grep -o '"numero_conta":"[^"]*' | cut -d'"' -f4)

echo "Conta criada: $CONTA"

# 2. Depositar
curl -X POST "http://localhost:8000/api/v1/operacoes/deposito" \
  -H "Content-Type: application/json" \
  -d "{\"numero_conta\": \"$CONTA\", \"valor\": 500.00}"

# 3. Sacar
curl -X POST "http://localhost:8000/api/v1/operacoes/saque" \
  -H "Content-Type: application/json" \
  -d "{\"numero_conta\": \"$CONTA\", \"valor\": 200.00}"

# 4. Ver histórico
curl "http://localhost:8000/api/v1/contas/$CONTA/historico"

# 5. Ver saldo
curl "http://localhost:8000/api/v1/contas/$CONTA"
```

---

## 🚀 Deploy Simples

### Local (Desenvolvimento)
```bash
uvicorn main:app --reload
```

### Servidor (Produção)
```bash
# Instalar gunicorn
pip install gunicorn

# Rodar
gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker
```

### Docker
```bash
# Criar imagem
docker build -t api-bancaria .

# Rodar container
docker run -p 8000:8000 api-bancaria
```

---

## 📞 Problemas Comuns

### "Porta 8000 já em uso"
```bash
# Usar outra porta
uvicorn main:app --reload --port 8001
```

### "Módulo não encontrado"
```bash
# Instalar dependências novamente
pip install -r requirements.txt
```

### "CPF/Email já registrado"
```bash
# Use dados diferentes ou apague o banco:
rm banco_dados.db
# Ele será recriado automaticamente
```

### "Saldo insuficiente"
```json
// Resposta esperada:
{
  "detail": "Saldo insuficiente. Disponível: R$ 800.00"
}
```

---

## 📚 Estrutura de Resposta

### Sucesso (200, 201)
```json
{
  "numero_conta": "ACC-a1b2c3d4",
  "nome": "João Silva",
  "saldo": 1500.00,
  "data_criacao": "2024-01-15T10:30:00"
}
```

### Erro (400, 404, 500)
```json
{
  "status": "erro",
  "codigo": 400,
  "mensagem": "Email joao@example.com já registrado",
  "timestamp": "2024-01-15T10:30:00"
}
```

---

## 💡 Dicas Úteis

### Gerar CPF para Testes
Qualquer CPF válido com 11 dígitos diferentes funciona:
- ✅ `12345678900`
- ✅ `98765432100`
- ✅ `11122233344`

### Emails para Testes
```
usuario1@example.com
usuario2@example.com
teste@test.com
demo@app.local
```

### Valores para Testes
- Saldo: 0 a 1.000.000
- Depósito: até 1.000.000
- Saque: até 10.000

---

## 📖 Documentação Completa

Para mais detalhes, veja: **README-API.md**

---

**Pronto para usar!** 🎉

Qualquer dúvida, abra http://localhost:8000/api/docs
