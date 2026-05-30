"""
Modelos SQLAlchemy para Operações Bancárias
"""

from sqlalchemy import Column, String, Float, DateTime, Integer, ForeignKey, Enum, Index, CheckConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
import uuid

Base = declarative_base()

class TipoOperacao(str, enum.Enum):
    """Enum para tipos de operação"""
    DEPOSITO = "DEPOSITO"
    SAQUE = "SAQUE"
    TRANSFERENCIA = "TRANSFERENCIA"

class StatusOperacao(str, enum.Enum):
    """Enum para status de operação"""
    PENDENTE = "PENDENTE"
    CONCLUIDA = "CONCLUIDA"
    FALHA = "FALHA"
    CANCELADA = "CANCELADA"

class ContaCorrentes(Base):
    """
    Modelo para Contas Correntes
    """
    __tablename__ = "contas_correntes"
    
    # Identificadores
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    numero_conta = Column(String(20), unique=True, nullable=False, index=True)
    
    # Informações do Titular
    nome = Column(String(150), nullable=False)
    cpf = Column(String(11), unique=True, nullable=False, index=True)
    email = Column(String(150), unique=True, nullable=False, index=True)
    
    # Dados Bancários
    saldo = Column(Float(precision=2), nullable=False, default=0.0)
    limite_credito = Column(Float(precision=2), nullable=False, default=0.0)
    
    # Status
    ativa = Column(Integer, nullable=False, default=1)  # 1=ativa, 0=inativa
    
    # Timestamps
    data_criacao = Column(DateTime, nullable=False, default=datetime.utcnow)
    data_atualizacao = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    operacoes = relationship("Operacoes", back_populates="conta", cascade="all, delete-orphan")
    
    # Constraints
    __table_args__ = (
        CheckConstraint('saldo >= 0', name='check_saldo_positivo'),
        CheckConstraint('limite_credito >= 0', name='check_limite_positivo'),
        Index('idx_email_cpf', 'email', 'cpf'),
    )
    
    def __repr__(self):
        return f"<ContaCorrente {self.numero_conta} - {self.nome}>"

class Operacoes(Base):
    """
    Modelo para Operações Bancárias (Depósitos, Saques, Transferências)
    """
    __tablename__ = "operacoes"
    
    # Identificadores
    id_operacao = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    numero_conta = Column(String(20), ForeignKey('contas_correntes.numero_conta'), nullable=False, index=True)
    
    # Dados da Operação
    tipo = Column(Enum(TipoOperacao), nullable=False, index=True)
    valor = Column(Float(precision=2), nullable=False)
    descricao = Column(String(255), nullable=True)
    
    # Status
    status = Column(Enum(StatusOperacao), nullable=False, default=StatusOperacao.CONCLUIDA, index=True)
    
    # Referência de transferência (se aplicável)
    numero_conta_destino = Column(String(20), ForeignKey('contas_correntes.numero_conta'), nullable=True)
    numero_conta_origem = Column(String(20), nullable=True)
    
    # Saldo após operação
    saldo_apos = Column(Float(precision=2), nullable=False)
    
    # Timestamps
    data_operacao = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    
    # Relacionamentos
    conta = relationship("ContaCorrentes", back_populates="operacoes", foreign_keys=[numero_conta])
    
    # Constraints
    __table_args__ = (
        CheckConstraint('valor > 0', name='check_valor_positivo'),
        Index('idx_conta_data', 'numero_conta', 'data_operacao'),
        Index('idx_tipo_data', 'tipo', 'data_operacao'),
    )
    
    def __repr__(self):
        return f"<Operacao {self.id_operacao} - {self.tipo} - R$ {self.valor}>"

class AuditoriaOperacoes(Base):
    """
    Modelo para Auditoria de Operações
    Registra todas as alterações para segurança
    """
    __tablename__ = "auditoria_operacoes"
    
    # Identificadores
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    id_operacao = Column(String(36), nullable=False, index=True)
    
    # Informações de Auditoria
    acao = Column(String(50), nullable=False)  # CRIADA, EXECUTADA, CANCELADA, etc
    usuario = Column(String(150), nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    
    # Dados da Operação (snapshot)
    numero_conta = Column(String(20), nullable=False, index=True)
    tipo = Column(String(50), nullable=False)
    valor = Column(Float(precision=2), nullable=False)
    saldo_antes = Column(Float(precision=2), nullable=True)
    saldo_depois = Column(Float(precision=2), nullable=True)
    
    # Status
    status = Column(String(50), nullable=False)
    
    # Detalhes
    detalhes = Column(String(500), nullable=True)
    
    # Timestamp
    data_auditoria = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    
    __table_args__ = (
        Index('idx_operacao_data', 'id_operacao', 'data_auditoria'),
    )
    
    def __repr__(self):
        return f"<Auditoria {self.id} - {self.acao}>"
