"""
Operações CRUD Assíncronas para Banco de Dados
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import and_, desc, func, or_
from datetime import datetime, timedelta
import uuid
import logging

from models import ContaCorrentes, Operacoes, TipoOperacao, StatusOperacao
from schemas import (
    ContaCorrentistaCreate, DepositoRequest, SaqueRequest,
    ContaCorrentistaResponse, OperacaoResponse
)

logger = logging.getLogger(__name__)

# ==================== CONTAS CORRENTES ====================

async def criar_conta_corrente(
    db: AsyncSession,
    conta_data: ContaCorrentistaCreate
) -> ContaCorrentistaResponse:
    """
    Cria uma nova conta corrente no banco de dados
    
    Args:
        db: Sessão do banco de dados
        conta_data: Dados da conta
        
    Returns:
        ContaCorrentistaResponse com dados da conta criada
        
    Raises:
        ValueError: Se email ou CPF já existem
    """
    # Verificar se email já existe
    result = await db.execute(
        select(ContaCorrentes).where(ContaCorrentes.email == conta_data.email)
    )
    if result.scalar_one_or_none():
        raise ValueError(f"Email {conta_data.email} já registrado")
    
    # Verificar se CPF já existe
    result = await db.execute(
        select(ContaCorrentes).where(ContaCorrentes.cpf == conta_data.cpf)
    )
    if result.scalar_one_or_none():
        raise ValueError(f"CPF {conta_data.cpf} já registrado")
    
    # Gerar número de conta único
    numero_conta = f"ACC-{str(uuid.uuid4()).split('-')[0].upper()}"
    
    # Criar nova conta
    conta = ContaCorrentes(
        numero_conta=numero_conta,
        nome=conta_data.nome,
        cpf=conta_data.cpf,
        email=conta_data.email,
        saldo=conta_data.saldo_inicial,
        limite_credito=conta_data.limite_credito,
        ativa=1,
        data_criacao=datetime.utcnow(),
        data_atualizacao=datetime.utcnow()
    )
    
    db.add(conta)
    await db.commit()
    await db.refresh(conta)
    
    logger.info(f"✅ Conta criada: {numero_conta} - {conta_data.nome}")
    
    return ContaCorrentistaResponse(
        numero_conta=conta.numero_conta,
        nome=conta.nome,
        cpf=conta.cpf,
        email=conta.email,
        saldo=conta.saldo,
        limite_credito=conta.limite_credito,
        ativa=conta.ativa,
        data_criacao=conta.data_criacao,
        data_atualizacao=conta.data_atualizacao,
        saldo_disponivel=conta.saldo + conta.limite_credito,
        total_operacoes=0
    )

async def obter_conta_corrente(
    db: AsyncSession,
    numero_conta: str
) -> ContaCorrentistaResponse:
    """
    Obtém informações de uma conta corrente
    
    Args:
        db: Sessão do banco de dados
        numero_conta: Número da conta
        
    Returns:
        ContaCorrentistaResponse com dados da conta
    """
    result = await db.execute(
        select(ContaCorrentes)
        .where(ContaCorrentes.numero_conta == numero_conta)
        .options(selectinload(ContaCorrentes.operacoes))
    )
    conta = result.scalar_one_or_none()
    
    if not conta:
        return None
    
    total_operacoes = len(conta.operacoes) if conta.operacoes else 0
    
    return ContaCorrentistaResponse(
        numero_conta=conta.numero_conta,
        nome=conta.nome,
        cpf=conta.cpf,
        email=conta.email,
        saldo=conta.saldo,
        limite_credito=conta.limite_credito,
        ativa=conta.ativa,
        data_criacao=conta.data_criacao,
        data_atualizacao=conta.data_atualizacao,
        saldo_disponivel=conta.saldo + conta.limite_credito,
        total_operacoes=total_operacoes
    )

async def obter_todas_contas(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 100
) -> list[ContaCorrentistaResponse]:
    """
    Obtém todas as contas com paginação
    
    Args:
        db: Sessão do banco de dados
        skip: Número de registros a pular
        limit: Número máximo de registros
        
    Returns:
        Lista de ContaCorrentistaResponse
    """
    result = await db.execute(
        select(ContaCorrentes)
        .where(ContaCorrentes.ativa == 1)
        .order_by(desc(ContaCorrentes.data_criacao))
        .offset(skip)
        .limit(limit)
        .options(selectinload(ContaCorrentes.operacoes))
    )
    contas = result.scalars().all()
    
    return [
        ContaCorrentistaResponse(
            numero_conta=conta.numero_conta,
            nome=conta.nome,
            cpf=conta.cpf,
            email=conta.email,
            saldo=conta.saldo,
            limite_credito=conta.limite_credito,
            ativa=conta.ativa,
            data_criacao=conta.data_criacao,
            data_atualizacao=conta.data_atualizacao,
            saldo_disponivel=conta.saldo + conta.limite_credito,
            total_operacoes=len(conta.operacoes) if conta.operacoes else 0
        )
        for conta in contas
    ]

# ==================== OPERAÇÕES BANCÁRIAS ====================

async def realizar_deposito(
    db: AsyncSession,
    deposito: DepositoRequest
) -> OperacaoResponse:
    """
    Realiza um depósito em uma conta
    
    Args:
        db: Sessão do banco de dados
        deposito: Dados do depósito
        
    Returns:
        OperacaoResponse com dados da operação
        
    Raises:
        ValueError: Se conta não existe ou valor inválido
    """
    # Buscar conta
    result = await db.execute(
        select(ContaCorrentes).where(
            ContaCorrentes.numero_conta == deposito.numero_conta
        )
    )
    conta = result.scalar_one_or_none()
    
    if not conta:
        raise ValueError(f"Conta {deposito.numero_conta} não encontrada")
    
    if conta.ativa == 0:
        raise ValueError("Conta inativa. Operação não permitida")
    
    # Validar valor
    if deposito.valor <= 0:
        raise ValueError("Valor deve ser maior que 0")
    
    if deposito.valor > 1000000:
        raise ValueError("Valor máximo de depósito é R$ 1.000.000")
    
    # Realizar depósito
    saldo_anterior = conta.saldo
    conta.saldo += deposito.valor
    conta.data_atualizacao = datetime.utcnow()
    
    # Registrar operação
    operacao = Operacoes(
        id_operacao=str(uuid.uuid4()),
        numero_conta=conta.numero_conta,
        tipo=TipoOperacao.DEPOSITO,
        valor=deposito.valor,
        descricao=deposito.descricao or "Depósito",
        status=StatusOperacao.CONCLUIDA,
        saldo_apos=conta.saldo,
        data_operacao=datetime.utcnow()
    )
    
    db.add(operacao)
    await db.commit()
    await db.refresh(operacao)
    
    logger.info(
        f"✅ Depósito realizado: {conta.numero_conta} - "
        f"R$ {deposito.valor:.2f} (Saldo anterior: R$ {saldo_anterior:.2f})"
    )
    
    return OperacaoResponse(
        id_operacao=operacao.id_operacao,
        numero_conta=operacao.numero_conta,
        tipo=operacao.tipo.value,
        valor=operacao.valor,
        descricao=operacao.descricao,
        status=operacao.status.value,
        saldo_apos=operacao.saldo_apos,
        data_operacao=operacao.data_operacao,
        numero_conta_destino=operacao.numero_conta_destino,
        tempo_desde_operacao=_calcular_tempo_decorrido(operacao.data_operacao)
    )

async def realizar_saque(
    db: AsyncSession,
    saque: SaqueRequest
) -> OperacaoResponse:
    """
    Realiza um saque de uma conta
    
    Args:
        db: Sessão do banco de dados
        saque: Dados do saque
        
    Returns:
        OperacaoResponse com dados da operação
        
    Raises:
        ValueError: Se conta não existe, saldo insuficiente, etc
    """
    # Buscar conta com lock (pessimistic lock)
    result = await db.execute(
        select(ContaCorrentes).where(
            ContaCorrentes.numero_conta == saque.numero_conta
        )
    )
    conta = result.scalar_one_or_none()
    
    if not conta:
        raise ValueError(f"Conta {saque.numero_conta} não encontrada")
    
    if conta.ativa == 0:
        raise ValueError("Conta inativa. Operação não permitida")
    
    # Validar valor
    if saque.valor <= 0:
        raise ValueError("Valor deve ser maior que 0")
    
    if saque.valor > 10000:
        raise ValueError("Valor máximo de saque é R$ 10.000")
    
    # Verificar saldo (saldo + limite)
    saldo_disponivel = conta.saldo + conta.limite_credito
    
    if saque.valor > saldo_disponivel:
        raise ValueError(
            f"Saldo insuficiente. Disponível: R$ {saldo_disponivel:.2f}"
        )
    
    # Realizar saque
    saldo_anterior = conta.saldo
    conta.saldo -= saque.valor
    conta.data_atualizacao = datetime.utcnow()
    
    # Registrar operação
    operacao = Operacoes(
        id_operacao=str(uuid.uuid4()),
        numero_conta=conta.numero_conta,
        tipo=TipoOperacao.SAQUE,
        valor=saque.valor,
        descricao=saque.descricao or "Saque",
        status=StatusOperacao.CONCLUIDA,
        saldo_apos=conta.saldo,
        data_operacao=datetime.utcnow()
    )
    
    db.add(operacao)
    await db.commit()
    await db.refresh(operacao)
    
    logger.info(
        f"✅ Saque realizado: {conta.numero_conta} - "
        f"R$ {saque.valor:.2f} (Saldo anterior: R$ {saldo_anterior:.2f})"
    )
    
    return OperacaoResponse(
        id_operacao=operacao.id_operacao,
        numero_conta=operacao.numero_conta,
        tipo=operacao.tipo.value,
        valor=operacao.valor,
        descricao=operacao.descricao,
        status=operacao.status.value,
        saldo_apos=operacao.saldo_apos,
        data_operacao=operacao.data_operacao,
        numero_conta_destino=operacao.numero_conta_destino,
        tempo_desde_operacao=_calcular_tempo_decorrido(operacao.data_operacao)
    )

# ==================== HISTÓRICO ====================

async def obter_historico_operacoes(
    db: AsyncSession,
    numero_conta: str,
    tipo: str = None,
    skip: int = 0,
    limit: int = 50
) -> list[OperacaoResponse]:
    """
    Obtém histórico de operações de uma conta
    
    Args:
        db: Sessão do banco de dados
        numero_conta: Número da conta
        tipo: Filtro por tipo (DEPOSITO, SAQUE)
        skip: Número de registros a pular
        limit: Número máximo de registros
        
    Returns:
        Lista de OperacaoResponse
    """
    query = select(Operacoes).where(
        Operacoes.numero_conta == numero_conta
    )
    
    if tipo:
        try:
            tipo_enum = TipoOperacao[tipo.upper()]
            query = query.where(Operacoes.tipo == tipo_enum)
        except KeyError:
            logger.warning(f"Tipo inválido: {tipo}")
    
    result = await db.execute(
        query
        .order_by(desc(Operacoes.data_operacao))
        .offset(skip)
        .limit(limit)
    )
    
    operacoes = result.scalars().all()
    
    return [
        OperacaoResponse(
            id_operacao=op.id_operacao,
            numero_conta=op.numero_conta,
            tipo=op.tipo.value,
            valor=op.valor,
            descricao=op.descricao,
            status=op.status.value,
            saldo_apos=op.saldo_apos,
            data_operacao=op.data_operacao,
            numero_conta_destino=op.numero_conta_destino,
            tempo_desde_operacao=_calcular_tempo_decorrido(op.data_operacao)
        )
        for op in operacoes
    ]

# ==================== FUNÇÕES AUXILIARES ====================

def _calcular_tempo_decorrido(data_operacao: datetime) -> str:
    """Calcula tempo decorrido em formato legível"""
    agora = datetime.utcnow()
    diferenca = agora - data_operacao
    
    if diferenca.seconds < 60:
        return "Agora"
    elif diferenca.seconds < 3600:
        minutos = diferenca.seconds // 60
        return f"Há {minutos}m"
    elif diferenca.seconds < 86400:
        horas = diferenca.seconds // 3600
        return f"Há {horas}h"
    else:
        dias = diferenca.days
        return f"Há {dias}d"

# ==================== ESTATÍSTICAS ====================

async def obter_estatisticas_conta(
    db: AsyncSession,
    numero_conta: str
) -> dict:
    """
    Obtém estatísticas de operações de uma conta
    
    Args:
        db: Sessão do banco de dados
        numero_conta: Número da conta
        
    Returns:
        Dicionário com estatísticas
    """
    # Total de depósitos
    result = await db.execute(
        select(
            func.count(Operacoes.id_operacao).label('total'),
            func.sum(Operacoes.valor).label('soma')
        ).where(
            and_(
                Operacoes.numero_conta == numero_conta,
                Operacoes.tipo == TipoOperacao.DEPOSITO
            )
        )
    )
    depositos = result.one()
    
    # Total de saques
    result = await db.execute(
        select(
            func.count(Operacoes.id_operacao).label('total'),
            func.sum(Operacoes.valor).label('soma')
        ).where(
            and_(
                Operacoes.numero_conta == numero_conta,
                Operacoes.tipo == TipoOperacao.SAQUE
            )
        )
    )
    saques = result.one()
    
    return {
        "total_depositos": depositos.total or 0,
        "soma_depositos": float(depositos.soma or 0),
        "total_saques": saques.total or 0,
        "soma_saques": float(saques.soma or 0),
    }
