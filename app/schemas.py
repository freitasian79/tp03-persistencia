from pydantic import BaseModel, ConfigDict, Field

from datetime import datetime


class MongoSchema(BaseModel):
    id: str = Field(alias="_id")

    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True,
    )



class GabineteOut(MongoSchema):
    id_deputado: str
    nome: str | None = None
    predio: str | None = None
    siglaPartido: str | None = None
    siglaUf: str | None = None
    sala: str | None = None
    andar: str | None = None
    telefone: str | None = None
    email: str | None = None
    situacao: str | None = None



class OcupacaoOut(MongoSchema):
    id_deputado: str
    uri: str | None = None
    titulo: str | None = None
    entidade: str | None = None
    entidadeUF: str | None = None
    entidadePais: str | None = None
    anoInicio: int | None = None
    anoFim: int | None = None




class DespesaOut(MongoSchema):
    id_deputado: str
    ano: int
    mes: int
    tipoDespesa: str
    nomeFornecedor: str | None = None
    cnpjCpfFornecedor: str | None = None
    valorDocumento: float
    valorLiquido: float
    dataDocumento: datetime | None = None
    urlDocumento: str | None = None



class CoordenadorOut(BaseModel):
    id_deputado: str | None = None
    nome: str | None = None
    siglaPartido: str | None = None
    siglaUf: str | None = None


class FrenteOut(MongoSchema):
    id_frente: str
    titulo: str
    idLegislatura: int | None = None
    situacao: str | None = None
    telefone: str | None = None
    email: str | None = None
    urlDocumento: str | None = None
    coordenador: CoordenadorOut | None = None
    deputados_ids: list[str] = Field(default_factory=list)



class DeputadoOut(MongoSchema):
    id_deputado: str
    uri: str
    nome: str
    idLegislaturaInicial: int | None = None
    idLegislaturaFinal: int | None = None
    nomeCivil: str | None = None
    cpf: str | None = None
    siglaSexo: str | None = None
    urlRedeSocial: list[str] = Field(default_factory=list)
    urlWebsite: str | None = None
    dataNascimento: datetime | None = None
    dataFalecimento: datetime | None = None
    ufNascimento: str | None = None
    municipioNascimento: str | None = None


class DeputadoDetalheOut(DeputadoOut):
    """Schema usado no GET /deputados/{id_deputado} com junções ($lookup)."""
    gabinete: GabineteOut | None = None
    ocupacoes: list[OcupacaoOut] = Field(default_factory=list)
    frentes: list[FrenteOut] = Field(default_factory=list)
    despesas: list[DespesaOut] = Field(default_factory=list)  



class PaginaDeputados(BaseModel):
    total: int
    pagina: int
    tamanho: int
    total_paginas: int
    itens: list[DeputadoOut]  


class EstatisticaPorUF(BaseModel):
    uf: str
    total_deputados: int


class EstatisticaDespesaDeputado(BaseModel):
    id_deputado: str
    nome: str | None = None
    partido: str | None = None
    uf: str | None = None
    total_gasto: float
    quantidade_notas: int
    ticket_medio: float


class FrenteResumoOut(BaseModel):
    id_frente: str
    titulo: str
    idLegislatura: int | None = None


class FrenteDetalheOut(FrenteOut):
    """Schema usado no GET /frentes/{id_frente} com membros cruzados."""

    membros: list[DeputadoOut] = Field(default_factory=list)


class DeputadoComparativoOut(BaseModel):
    id_deputado: str
    nome: str
    ufNascimento: str | None = None
    siglaSexo: str | None = None
    dataNascimento: datetime | None = None
    partido_atual: str | None = None
    uf_representacao: str | None = None
    situacao: str | None = None
    total_legislaturas: int
    total_redes_sociais: int
    total_gasto: float
    quantidade_notas: int
    ticket_medio: float
    principal_categoria_despesa: str | None = None
    valor_principal_categoria: float
    total_frentes: int
    frentes: list[FrenteResumoOut] = Field(default_factory=list)
    total_ocupacoes: int


class ComparativoDeputadosOut(BaseModel):
    ano_referencia: int
    total_comparados: int
    frentes_em_comum: list[FrenteResumoOut] = Field(default_factory=list)
    deputados: list[DeputadoComparativoOut] = Field(default_factory=list)


# --- Envelopes de Paginação das Coleções Secundárias ---
class PaginaGabinetes(BaseModel):
    total: int
    pagina: int
    tamanho: int
    total_paginas: int
    itens: list[GabineteOut]


class PaginaDespesas(BaseModel):
    total: int
    pagina: int
    tamanho: int
    total_paginas: int
    itens: list[DespesaOut]


class PaginaOcupacoes(BaseModel):
    total: int
    pagina: int
    tamanho: int
    total_paginas: int
    itens: list[OcupacaoOut]


class PaginaFrentes(BaseModel):
    total: int
    pagina: int
    tamanho: int
    total_paginas: int
    itens: list[FrenteOut]



class EstatisticaDespesaPartido(BaseModel):
    partido: str
    total_gasto: float
    quantidade_notas: int
    deputados_com_despesa: int
    media_por_deputado: float


class EstatisticaTopFornecedor(BaseModel):
    cnpj_cpf: str
    fornecedor: str | None = None
    total_recebido: float
    quantidade_notas: int
    deputados_atendidos: int


class EstatisticaDespesaMes(BaseModel):
    ano: int
    mes: int
    valor_bruto: float
    valor_liquido: float
    quantidade_notas: int


class EstatisticaRedeSocial(BaseModel):
    plataforma: str
    total_perfis: int


class EstatisticaGeneroPartido(BaseModel):
    partido: str
    sexo: str
    total_deputados: int


class EstatisticaFrenteNumerosa(BaseModel):
    id_frente: str
    titulo: str
    idLegislatura: int | None = None
    total_membros: int
