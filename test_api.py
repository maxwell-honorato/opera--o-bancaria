"""
Testes para API RESTful Bancária
Execute com: pytest test_api.py -v --asyncio-mode=auto
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmanager
from sqlalchemy.orm import sessionmaker

from main import app, get_db
from database import Base
from models import ContaCorrentes, Operacoes

# ==================== FIXTURES ====================

@pytest.fixture
async def db_session():
    """Criar sessão de teste do banco de dados"""
    # Usar banco em memória para testes
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
        future=True
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async_session = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False
    )
    
    async with async_session() as session:
        yield session
    
    await engine.dispose()

@pytest.fixture
async def client(db_session):
    """Cliente HTTP para testes"""
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client
    
    app.dependency_overrides.clear()

# ==================== TESTES HEALTH CHECK ====================

@pytest.mark.asyncio
async def test_health_check(client):
    """Testa se a API está respondendo"""
    response = await client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"

@pytest.mark.asyncio
async def test_health_endpoint(client):
    """Testa endpoint de saúde"""
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

# ==================== TESTES CONTAS CORRENTES ====================

@pytest.mark.asyncio
async def test_criar_conta_sucesso(client):
    """Testa criação de conta com sucesso"""
    dados = {
        "nome": "João Silva",
        "cpf": "12345678900",
        "email": "joao@example.com",
        "saldo_inicial": 1000.00,
        "limite_credito": 5000.00
    }
    
    response = await client.post("/api/v1/contas", json=dados)
    
    assert response.status_code == 201
    data = response.json()
    assert data["nome"] == "João Silva"
    assert data["saldo"] == 1000.00
    assert data["limite_credito"] == 5000.00
    assert "numero_conta" in data

@pytest.mark.asyncio
async def test_criar_conta_email_duplicado(client):
    """Testa criação de conta com email duplicado"""
    dados = {
        "nome": "João Silva",
        "cpf": "12345678900",
        "email": "joao@example.com",
        "saldo_inicial": 1000.00
    }
    
    # Primeira conta - deve suceder
    response1 = await client.post("/api/v1/contas", json=dados)
    assert response1.status_code == 201
    
    # Segunda conta com mesmo email - deve falhar
    dados2 = {
        "nome": "Maria Silva",
        "cpf": "98765432100",
        "email": "joao@example.com",  # Email duplicado
        "saldo_inicial": 2000.00
    }
    response2 = await client.post("/api/v1/contas", json=dados2)
    assert response2.status_code == 400

@pytest.mark.asyncio
async def test_criar_conta_cpf_duplicado(client):
    """Testa criação de conta com CPF duplicado"""
    dados = {
        "nome": "João Silva",
        "cpf": "12345678900",
        "email": "joao@example.com",
        "saldo_inicial": 1000.00
    }
    
    # Primeira conta
    response1 = await client.post("/api/v1/contas", json=dados)
    assert response1.status_code == 201
    
    # Segunda conta com mesmo CPF
    dados2 = {
        "nome": "João Silva 2",
        "cpf": "12345678900",  # CPF duplicado
        "email": "joao2@example.com",
        "saldo_inicial": 2000.00
    }
    response2 = await client.post("/api/v1/contas", json=dados2)
    assert response2.status_code == 400

@pytest.mark.asyncio
async def test_criar_conta_nome_invalido(client):
    """Testa criação de conta com nome inválido"""
    dados = {
        "nome": "JJ",  # Muito curto
        "cpf": "12345678900",
        "email": "joao@example.com",
        "saldo_inicial": 1000.00
    }
    
    response = await client.post("/api/v1/contas", json=dados)
    assert response.status_code == 422  # Validation error

@pytest.mark.asyncio
async def test_obter_conta_sucesso(client):
    """Testa obtenção de conta existente"""
    # Criar conta
    dados = {
        "nome": "João Silva",
        "cpf": "12345678900",
        "email": "joao@example.com",
        "saldo_inicial": 1000.00
    }
    create_response = await client.post("/api/v1/contas", json=dados)
    numero_conta = create_response.json()["numero_conta"]
    
    # Obter conta
    response = await client.get(f"/api/v1/contas/{numero_conta}")
    
    assert response.status_code == 200
    assert response.json()["numero_conta"] == numero_conta

@pytest.mark.asyncio
async def test_obter_conta_nao_existe(client):
    """Testa obtenção de conta inexistente"""
    response = await client.get("/api/v1/contas/ACC-invalid")
    assert response.status_code == 404

@pytest.mark.asyncio
async def test_listar_contas(client):
    """Testa listagem de contas"""
    # Criar duas contas
    for i in range(2):
        dados = {
            "nome": f"Pessoa {i}",
            "cpf": f"1234567890{i}",
            "email": f"pessoa{i}@example.com",
            "saldo_inicial": 1000.00
        }
        await client.post("/api/v1/contas", json=dados)
    
    # Listar
    response = await client.get("/api/v1/contas")
    
    assert response.status_code == 200
    assert len(response.json()) == 2

# ==================== TESTES DEPÓSITO ====================

@pytest.mark.asyncio
async def test_deposito_sucesso(client):
    """Testa depósito com sucesso"""
    # Criar conta
    dados_conta = {
        "nome": "João Silva",
        "cpf": "12345678900",
        "email": "joao@example.com",
        "saldo_inicial": 1000.00
    }
    conta_response = await client.post("/api/v1/contas", json=dados_conta)
    numero_conta = conta_response.json()["numero_conta"]
    
    # Fazer depósito
    dados_deposito = {
        "numero_conta": numero_conta,
        "valor": 500.00,
        "descricao": "Depósito de teste"
    }
    response = await client.post("/api/v1/operacoes/deposito", json=dados_deposito)
    
    assert response.status_code == 201
    assert response.json()["tipo"] == "DEPOSITO"
    assert response.json()["valor"] == 500.00
    assert response.json()["saldo_apos"] == 1500.00

@pytest.mark.asyncio
async def test_deposito_conta_inexistente(client):
    """Testa depósito em conta inexistente"""
    dados = {
        "numero_conta": "ACC-invalid",
        "valor": 500.00
    }
    response = await client.post("/api/v1/operacoes/deposito", json=dados)
    assert response.status_code == 400

@pytest.mark.asyncio
async def test_deposito_valor_invalido(client):
    """Testa depósito com valor inválido"""
    # Criar conta
    dados_conta = {
        "nome": "João Silva",
        "cpf": "12345678900",
        "email": "joao@example.com",
        "saldo_inicial": 1000.00
    }
    conta_response = await client.post("/api/v1/contas", json=dados_conta)
    numero_conta = conta_response.json()["numero_conta"]
    
    # Tentar depositar valor negativo
    dados_deposito = {
        "numero_conta": numero_conta,
        "valor": -100.00
    }
    response = await client.post("/api/v1/operacoes/deposito", json=dados_deposito)
    assert response.status_code == 422

# ==================== TESTES SAQUE ====================

@pytest.mark.asyncio
async def test_saque_sucesso(client):
    """Testa saque com sucesso"""
    # Criar conta
    dados_conta = {
        "nome": "João Silva",
        "cpf": "12345678900",
        "email": "joao@example.com",
        "saldo_inicial": 1000.00
    }
    conta_response = await client.post("/api/v1/contas", json=dados_conta)
    numero_conta = conta_response.json()["numero_conta"]
    
    # Fazer saque
    dados_saque = {
        "numero_conta": numero_conta,
        "valor": 300.00
    }
    response = await client.post("/api/v1/operacoes/saque", json=dados_saque)
    
    assert response.status_code == 201
    assert response.json()["tipo"] == "SAQUE"
    assert response.json()["valor"] == 300.00
    assert response.json()["saldo_apos"] == 700.00

@pytest.mark.asyncio
async def test_saque_saldo_insuficiente(client):
    """Testa saque com saldo insuficiente"""
    # Criar conta com saldo baixo
    dados_conta = {
        "nome": "João Silva",
        "cpf": "12345678900",
        "email": "joao@example.com",
        "saldo_inicial": 100.00
    }
    conta_response = await client.post("/api/v1/contas", json=dados_conta)
    numero_conta = conta_response.json()["numero_conta"]
    
    # Tentar sacar mais do que tem
    dados_saque = {
        "numero_conta": numero_conta,
        "valor": 500.00
    }
    response = await client.post("/api/v1/operacoes/saque", json=dados_saque)
    
    assert response.status_code == 400
    assert "insuficiente" in response.json()["detail"].lower()

@pytest.mark.asyncio
async def test_saque_maximo(client):
    """Testa saque acima do limite máximo"""
    # Criar conta
    dados_conta = {
        "nome": "João Silva",
        "cpf": "12345678900",
        "email": "joao@example.com",
        "saldo_inicial": 100000.00
    }
    conta_response = await client.post("/api/v1/contas", json=dados_conta)
    numero_conta = conta_response.json()["numero_conta"]
    
    # Tentar sacar acima do máximo (10.000)
    dados_saque = {
        "numero_conta": numero_conta,
        "valor": 15000.00
    }
    response = await client.post("/api/v1/operacoes/saque", json=dados_saque)
    
    assert response.status_code == 422

# ==================== TESTES HISTÓRICO ====================

@pytest.mark.asyncio
async def test_historico_operacoes(client):
    """Testa obtenção do histórico de operações"""
    # Criar conta
    dados_conta = {
        "nome": "João Silva",
        "cpf": "12345678900",
        "email": "joao@example.com",
        "saldo_inicial": 1000.00
    }
    conta_response = await client.post("/api/v1/contas", json=dados_conta)
    numero_conta = conta_response.json()["numero_conta"]
    
    # Fazer algumas operações
    await client.post("/api/v1/operacoes/deposito", json={
        "numero_conta": numero_conta,
        "valor": 500.00
    })
    await client.post("/api/v1/operacoes/saque", json={
        "numero_conta": numero_conta,
        "valor": 200.00
    })
    
    # Obter histórico
    response = await client.get(f"/api/v1/contas/{numero_conta}/historico")
    
    assert response.status_code == 200
    assert len(response.json()) == 2

@pytest.mark.asyncio
async def test_historico_filtro_tipo(client):
    """Testa histórico com filtro por tipo"""
    # Criar conta
    dados_conta = {
        "nome": "João Silva",
        "cpf": "12345678900",
        "email": "joao@example.com",
        "saldo_inicial": 1000.00
    }
    conta_response = await client.post("/api/v1/contas", json=dados_conta)
    numero_conta = conta_response.json()["numero_conta"]
    
    # Fazer operações
    await client.post("/api/v1/operacoes/deposito", json={
        "numero_conta": numero_conta,
        "valor": 500.00
    })
    await client.post("/api/v1/operacoes/deposito", json={
        "numero_conta": numero_conta,
        "valor": 300.00
    })
    await client.post("/api/v1/operacoes/saque", json={
        "numero_conta": numero_conta,
        "valor": 200.00
    })
    
    # Filtrar apenas depósitos
    response = await client.get(
        f"/api/v1/contas/{numero_conta}/historico?tipo=DEPOSITO"
    )
    
    assert response.status_code == 200
    assert len(response.json()) == 2
    assert all(op["tipo"] == "DEPOSITO" for op in response.json())

# ==================== RUNNER ====================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--asyncio-mode=auto"])
