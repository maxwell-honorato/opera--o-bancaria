"""
Configuração do Banco de Dados Assíncrono
Suporta SQLite (desenvolvimento) e PostgreSQL (produção)
"""

import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import event

# ==================== CONFIGURAÇÕES ====================

# Variáveis de ambiente
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite+aiosqlite:///./banco_dados.db"  # Padrão: SQLite local
)

# Para PostgreSQL, use:
# DATABASE_URL = "postgresql+asyncpg://user:password@localhost/database_name"

ECHO_SQL = os.getenv("ECHO_SQL", "False") == "True"

# ==================== BASE ====================

Base = declarative_base()

# ==================== ENGINE ====================

# Criar engine assíncrono
engine = create_async_engine(
    DATABASE_URL,
    echo=ECHO_SQL,  # Mostrar SQL gerado (útil para debug)
    future=True,
    pool_pre_ping=True,  # Verificar conexão antes de usar
    pool_recycle=3600,  # Reciclar conexões a cada 1 hora
    pool_size=20,  # Tamanho padrão do pool
    max_overflow=40,  # Máximo de conexões overflow
    connect_args={
        "timeout": 30,
        "check_same_thread": False,
    } if "sqlite" in DATABASE_URL else {}
)

# ==================== SESSION FACTORY ====================

# Factory para criar sessões assíncronas
async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False
)

# ==================== DEPENDÊNCIA PARA FASTAPI ====================

async def get_db() -> AsyncSession:
    """
    Dependência para obter sessão de banco de dados
    Uso: async def minha_funcao(db: AsyncSession = Depends(get_db))
    """
    async with async_session() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            raise e
        finally:
            await session.close()

# ==================== INICIALIZAR BANCO DE DADOS ====================

async def init_db():
    """
    Cria todas as tabelas no banco de dados
    Execute uma vez no startup da aplicação
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def drop_db():
    """
    Remove todas as tabelas do banco de dados
    Use com cuidado - para desenvolvimento apenas
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

# ==================== INTEGRIDADE REFERENCIAL ====================

# Para SQLite, habilitar foreign keys
@event.listens_for(engine, "connect")
async def set_sqlite_pragma(dbapi_connection, connection_record):
    """Habilita foreign keys no SQLite"""
    if "sqlite" in DATABASE_URL:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

# ==================== CONNECTION POOL ====================

import logging

logger = logging.getLogger(__name__)

async def check_db_connection():
    """Verifica se consegue se conectar ao banco de dados"""
    try:
        async with engine.connect() as conn:
            await conn.execute(sqlalchemy.text("SELECT 1"))
        logger.info("✅ Conexão com banco de dados estabelecida")
        return True
    except Exception as e:
        logger.error(f"❌ Erro ao conectar ao banco de dados: {str(e)}")
        return False

# ==================== MIGRATIONS ====================

"""
Para usar Alembic com SQLAlchemy assíncrono:

1. Instale alembic:
   pip install alembic

2. Inicialize o alembic:
   alembic init alembic

3. Configure alembic.ini para usar DATABASE_URL assíncrona

4. Crie a primeira migration:
   alembic revision --autogenerate -m "Initial migration"

5. Execute a migration:
   alembic upgrade head

Exemplo de alembic/env.py para async:
```python
from sqlalchemy.ext.asyncio import create_async_engine
from alembic import context

async def run_migrations_online() -> None:
    configuration = context.config
    configuration.set_main_option("sqlalchemy.url", os.getenv("DATABASE_URL"))

    connectable = create_async_engine(
        configuration.get_section(
            configuration.config_ini_section
        )["sqlalchemy.url"],
        future=True,
        echo=False,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()
```
"""

# ==================== INFORMAÇÕES ====================

DATABASE_INFO = {
    "tipo": "SQLite" if "sqlite" in DATABASE_URL else "PostgreSQL",
    "url": DATABASE_URL.replace("password", "****"),
    "echo_sql": ECHO_SQL,
    "pool_size": 20,
    "max_overflow": 40,
}

if __name__ == "__main__":
    print("📦 Configuração do Banco de Dados:")
    print(f"   Tipo: {DATABASE_INFO['tipo']}")
    print(f"   URL: {DATABASE_INFO['url']}")
    print(f"   Echo SQL: {DATABASE_INFO['echo_sql']}")
    print("\n✅ Configuração pronta para usar!")
