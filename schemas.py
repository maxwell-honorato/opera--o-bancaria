"""
Schemas Pydantic para Validação de Dados
"""

from pydantic import BaseModel, Field, EmailStr, field_validator, ConfigDict
from datetime import datetime
from typing import Optional
import re

# ==================== CONTAS CORRENTES ====================

class ContaCorrentistaCreate(BaseModel):
    """Schema para criar uma nova conta corrente"""
    
    nome: str = Field(
        ...,
        min_length=3,
        max_length=150,
        description="Nome completo do titular",
        example="João Silva Santos"
    )
    cpf: str = Field(
        ...,
        min_length=11,
        max_length=11,
        description="CPF do titular (apenas números)",
        example="12345678900"
    )
    email: EmailStr = Field(
        ...,
        description="Email único do titular",
        example="joao@example.com"
    )
    saldo_inicial: float = Field(
        default=0.0,
        ge=0.0,
        le=1000000.0,
        description="Saldo inicial da conta",
        example=1000.00
    )
    limite_credito: float = Field(
        default=0.0,
        ge=0.0,
        le=100000.0,
        description="Limite de crédito da conta",
        example=5000.00
    )
    
    @field_validator('cpf')
    @classmethod
    def validar_cpf(cls, v):
        """Valida formato do CPF"""
        if not re.match(r'^\d{11}$', v):
            raise ValueError('CPF deve conter 11 dígitos')
        
        # Validação de CPF (algoritmo simplificado)
        if v == v[0] * 11:
            raise ValueError('CPF inválido')
        
        return v
    
    @field_validator('nome')
    @classmethod
    def validar_nome(cls, v):
        """Valida nome"""
        if not re.match(r'^[a-zA-ZÀ-ÿ\s]+$', v):
            raise ValueError('Nome deve conter apenas letras')
        return v.title()
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "nome": "João Silva Santos",
                "cpf": "12345678900",
                "email": "joao@example.com",
                "saldo_inicial": 1000.00,
                "limite_credito": 5000.00
            }
        }
    )

class ContaCorrente(BaseModel):
    """Schema base para conta corrente"""
    
    numero_conta: str = Field(..., description="Número único da conta")
    nome: str = Field(..., description="Nome do titular")
    cpf: str = Field(..., description="CPF do titular")
    email: str = Field(..., description="Email do titular")
    saldo: float = Field(..., description="Saldo atual")
    limite_credito: float = Field(..., description="Limite de crédito")
    ativa: int = Field(..., description="Status da conta (1=ativa, 0=inativa)")
    data_criacao: datetime = Field(..., description="Data de criação")
    data_atualizacao: datetime = Field(..., description="Data da última atualização")
    
    model_config = ConfigDict(from_attributes=True)

class ContaCorrentistaResponse(ContaCorrente):
    """Schema para resposta de conta corrente com cálculos"""
    
    saldo_disponivel: float = Field(..., description="Saldo disponível (saldo + limite)")
    total_operacoes: int = Field(default=0, description="Total de operações realizadas")
    
    @property
    def saldo_disponivel(self) -> float:
        return self.saldo + self.limite_credito

# ==================== OPERAÇÕES ====================

class OperacaoBase(BaseModel):
    """Schema base para operações"""
    
    valor: float = Field(
        ...,
        gt=0.0,
        description="Valor da operação"
    )
    descricao: Optional[str] = Field(
        None,
        max_length=255,
        description="Descrição da operação"
    )

class DepositoRequest(OperacaoBase):
    """Schema para requisição de depósito"""
    
    numero_conta: str = Field(
        ...,
        description="Número da conta destino",
        example="ACC-00001"
    )
    
    @field_validator('valor')
    @classmethod
    def validar_valor_deposito(cls, v):
        """Valida valor do depósito"""
        if v <= 0:
            raise ValueError('Valor deve ser maior que 0')
        if v > 1000000:
            raise ValueError('Valor máximo de depósito é R$ 1.000.000')
        return round(v, 2)
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "numero_conta": "ACC-00001",
                "valor": 1000.00,
                "descricao": "Depósito de salário"
            }
        }
    )

class SaqueRequest(OperacaoBase):
    """Schema para requisição de saque"""
    
    numero_conta: str = Field(
        ...,
        description="Número da conta de origem",
        example="ACC-00001"
    )
    
    @field_validator('valor')
    @classmethod
    def validar_valor_saque(cls, v):
        """Valida valor do saque"""
        if v <= 0:
            raise ValueError('Valor deve ser maior que 0')
        if v > 10000:
            raise ValueError('Valor máximo de saque é R$ 10.000')
        return round(v, 2)
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "numero_conta": "ACC-00001",
                "valor": 500.00,
                "descricao": "Saque para compras"
            }
        }
    )

class TransferenciaRequest(BaseModel):
    """Schema para requisição de transferência"""
    
    numero_conta_origem: str = Field(..., description="Conta de origem")
    numero_conta_destino: str = Field(..., description="Conta de destino")
    valor: float = Field(..., gt=0, le=100000, description="Valor a transferir")
    descricao: Optional[str] = Field(None, max_length=255)
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "numero_conta_origem": "ACC-00001",
                "numero_conta_destino": "ACC-00002",
                "valor": 500.00,
                "descricao": "Pagamento de conta"
            }
        }
    )

class Operacao(BaseModel):
    """Schema base para operação"""
    
    id_operacao: str = Field(..., description="ID único da operação")
    numero_conta: str = Field(..., description="Número da conta")
    tipo: str = Field(..., description="Tipo de operação")
    valor: float = Field(..., description="Valor da operação")
    descricao: Optional[str] = Field(None, description="Descrição")
    status: str = Field(..., description="Status da operação")
    saldo_apos: float = Field(..., description="Saldo após operação")
    data_operacao: datetime = Field(..., description="Data da operação")
    numero_conta_destino: Optional[str] = Field(None, description="Conta destino (se aplicável)")
    
    model_config = ConfigDict(from_attributes=True)

class OperacaoResponse(Operacao):
    """Schema para resposta de operação"""
    
    tempo_desde_operacao: str = Field(..., description="Tempo decorrido desde operação")
    
    class Config:
        from_attributes = True

class ListaOperacoesResponse(BaseModel):
    """Schema para lista de operações com paginação"""
    
    total: int = Field(..., description="Total de operações")
    skip: int = Field(..., description="Registros pulados")
    limit: int = Field(..., description="Limite de registros")
    operacoes: list[OperacaoResponse] = Field(..., description="Lista de operações")

# ==================== RESPOSTAS PADRÃO ====================

class RespostaErro(BaseModel):
    """Schema para resposta de erro"""
    
    status: str = Field(default="erro", description="Status da resposta")
    codigo: int = Field(..., description="Código de erro HTTP")
    mensagem: str = Field(..., description="Mensagem de erro")
    timestamp: datetime = Field(..., description="Timestamp do erro")
    detalhes: Optional[dict] = Field(None, description="Detalhes adicionais")

class RespostaSucesso(BaseModel):
    """Schema para resposta de sucesso"""
    
    status: str = Field(default="sucesso", description="Status da resposta")
    mensagem: str = Field(..., description="Mensagem de sucesso")
    data: Optional[dict] = Field(None, description="Dados da resposta")
    timestamp: datetime = Field(..., description="Timestamp")

# ==================== ESTATÍSTICAS ====================

class EstatisticasConta(BaseModel):
    """Schema para estatísticas de uma conta"""
    
    numero_conta: str = Field(..., description="Número da conta")
    saldo_atual: float = Field(..., description="Saldo atual")
    total_depositos: int = Field(..., description="Total de depósitos")
    soma_depositos: float = Field(..., description="Soma de todos os depósitos")
    total_saques: int = Field(..., description="Total de saques")
    soma_saques: float = Field(..., description="Soma de todos os saques")
    saldo_medio: float = Field(..., description="Saldo médio")
    maior_deposito: float = Field(..., description="Maior depósito")
    maior_saque: float = Field(..., description="Maior saque")

# ==================== FILTROS ====================

class FiltroOperacoes(BaseModel):
    """Schema para filtros de operações"""
    
    tipo: Optional[str] = Field(None, description="Tipo de operação (DEPOSITO, SAQUE)")
    data_inicio: Optional[datetime] = Field(None, description="Data inicial")
    data_fim: Optional[datetime] = Field(None, description="Data final")
    valor_minimo: Optional[float] = Field(None, description="Valor mínimo")
    valor_maximo: Optional[float] = Field(None, description="Valor máximo")
    skip: int = Field(default=0, ge=0, description="Registros a pular")
    limit: int = Field(default=50, ge=1, le=1000, description="Limite de registros")
