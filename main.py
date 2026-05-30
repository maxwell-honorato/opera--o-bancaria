"""
API RESTful Assíncrona para Operações Bancárias
Desenvolvida com FastAPI
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager
import logging
from datetime import datetime

# Imports locais
from database import engine, SessionLocal, Base, async_session
from schemas import (
    ContaCorrente, ContaCorrentistaCreate, ContaCorrentistaResponse,
    Operacao, DepositoRequest, SaqueRequest, OperacaoResponse
)
from crud import (
    criar_conta_corrente, obter_conta_corrente, obter_todas_contas,
    realizar_deposito, realizar_saque, obter_historico_operacoes
)

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Evento de inicialização
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("🚀 Iniciando API Bancária...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ Banco de dados pronto!")
    yield
    # Shutdown
    logger.info("🛑 Encerrando API Bancária...")
    await engine.dispose()

# Criação da aplicação FastAPI
app = FastAPI(
    title="API Bancária RESTful",
    description="API assíncrona para gerenciar contas correntes e operações bancárias",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan
)

# Configuração de CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependência para obter sessão assíncrona
async def get_db() -> AsyncSession:
    async with async_session() as session:
        try:
            yield session
        except Exception as e:
            logger.error(f"Erro na sessão do banco de dados: {str(e)}")
            await session.rollback()
            raise
        finally:
            await session.close()

# ==================== HEALTH CHECK ====================
@app.get("/", tags=["Health"])
async def root():
    """Health check da API"""
    return {
        "status": "online",
        "mensagem": "API Bancária RESTful",
        "versao": "1.0.0",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health", tags=["Health"])
async def health_check():
    """Verificar saúde da API"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }

# ==================== CONTAS CORRENTES ====================

@app.post(
    "/api/v1/contas",
    response_model=ContaCorrentistaResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Contas Correntes"],
    summary="Criar nova conta corrente",
    description="Cria uma nova conta corrente para um cliente"
)
async def criar_conta(
    conta_data: ContaCorrentistaCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Cria uma nova conta corrente.
    
    **Campos obrigatórios:**
    - **nome**: Nome do titular (mínimo 3 caracteres)
    - **email**: Email válido e único
    - **cpf**: CPF válido e único (apenas números)
    - **saldo_inicial**: Saldo inicial (mínimo 0, máximo 1.000.000)
    """
    try:
        conta = await criar_conta_corrente(db, conta_data)
        logger.info(f"✅ Conta criada com sucesso: {conta.numero_conta}")
        return conta
    except ValueError as e:
        logger.error(f"❌ Erro ao criar conta: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"❌ Erro inesperado: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao criar conta"
        )

@app.get(
    "/api/v1/contas/{numero_conta}",
    response_model=ContaCorrentistaResponse,
    tags=["Contas Correntes"],
    summary="Obter detalhes da conta",
    description="Retorna informações completas de uma conta corrente"
)
async def obter_conta(
    numero_conta: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Obtém informações detalhadas de uma conta corrente.
    
    **Parâmetros:**
    - **numero_conta**: Número da conta (formato: ACC-XXXXX)
    """
    conta = await obter_conta_corrente(db, numero_conta)
    if not conta:
        logger.warning(f"⚠️ Conta não encontrada: {numero_conta}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conta {numero_conta} não encontrada"
        )
    return conta

@app.get(
    "/api/v1/contas",
    response_model=list[ContaCorrentistaResponse],
    tags=["Contas Correntes"],
    summary="Listar todas as contas",
    description="Retorna lista de todas as contas correntes cadastradas"
)
async def listar_contas(
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 100
):
    """
    Lista todas as contas correntes com paginação.
    
    **Parâmetros:**
    - **skip**: Número de registros a pular (padrão: 0)
    - **limit**: Número máximo de registros (padrão: 100, máximo: 1000)
    """
    if limit > 1000:
        limit = 1000
    contas = await obter_todas_contas(db, skip, limit)
    logger.info(f"📋 Listadas {len(contas)} contas")
    return contas

# ==================== OPERAÇÕES BANCÁRIAS ====================

@app.post(
    "/api/v1/operacoes/deposito",
    response_model=OperacaoResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Operações"],
    summary="Realizar depósito",
    description="Realiza um depósito em uma conta corrente"
)
async def depositar(
    deposito: DepositoRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Realiza um depósito em uma conta corrente.
    
    **Campos obrigatórios:**
    - **numero_conta**: Número da conta destino
    - **valor**: Valor do depósito (maior que 0)
    - **descricao**: Descrição da operação (opcional)
    """
    try:
        operacao = await realizar_deposito(db, deposito)
        logger.info(f"✅ Depósito realizado: {operacao.id_operacao}")
        return operacao
    except ValueError as e:
        logger.error(f"❌ Erro ao depositar: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"❌ Erro inesperado: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao realizar depósito"
        )

@app.post(
    "/api/v1/operacoes/saque",
    response_model=OperacaoResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Operações"],
    summary="Realizar saque",
    description="Realiza um saque em uma conta corrente"
)
async def sacar(
    saque: SaqueRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Realiza um saque em uma conta corrente.
    
    **Campos obrigatórios:**
    - **numero_conta**: Número da conta de origem
    - **valor**: Valor do saque (maior que 0)
    - **descricao**: Descrição da operação (opcional)
    
    **Validações:**
    - Saldo suficiente na conta
    - Valor máximo por saque: R$ 10.000
    """
    try:
        operacao = await realizar_saque(db, saque)
        logger.info(f"✅ Saque realizado: {operacao.id_operacao}")
        return operacao
    except ValueError as e:
        logger.error(f"❌ Erro ao sacar: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"❌ Erro inesperado: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao realizar saque"
        )

# ==================== HISTÓRICO ====================

@app.get(
    "/api/v1/contas/{numero_conta}/historico",
    response_model=list[OperacaoResponse],
    tags=["Histórico"],
    summary="Obter histórico de operações",
    description="Retorna o histórico de operações de uma conta"
)
async def obter_historico(
    numero_conta: str,
    db: AsyncSession = Depends(get_db),
    tipo: str = None,
    skip: int = 0,
    limit: int = 50
):
    """
    Obtém o histórico de operações de uma conta corrente.
    
    **Parâmetros:**
    - **numero_conta**: Número da conta
    - **tipo**: Filtrar por tipo (DEPOSITO, SAQUE) - opcional
    - **skip**: Número de registros a pular (padrão: 0)
    - **limit**: Número máximo de registros (padrão: 50)
    """
    # Verificar se conta existe
    conta = await obter_conta_corrente(db, numero_conta)
    if not conta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conta {numero_conta} não encontrada"
        )
    
    operacoes = await obter_historico_operacoes(
        db, numero_conta, tipo, skip, limit
    )
    logger.info(f"📊 Listadas {len(operacoes)} operações da conta {numero_conta}")
    return operacoes

# ==================== TRATAMENTO DE ERROS ====================

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return {
        "status": "erro",
        "codigo": exc.status_code,
        "mensagem": exc.detail,
        "timestamp": datetime.now().isoformat()
    }

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"❌ Erro não tratado: {str(exc)}")
    return {
        "status": "erro",
        "codigo": 500,
        "mensagem": "Erro interno do servidor",
        "timestamp": datetime.now().isoformat()
    }

# ==================== RAÍZ DA API ====================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
