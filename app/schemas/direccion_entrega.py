from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlmodel import Field, SQLModel


class DireccionEntregaBase(SQLModel):
    alias: Optional[str] = Field(default=None, max_length=50)
    etiqueta: Optional[str] = Field(default=None, max_length=80)
    linea1: str = Field(min_length=1)
    linea2: Optional[str] = None
    ciudad: str = Field(min_length=1, max_length=100)
    provincia: Optional[str] = Field(default=None, max_length=100)
    codigo_postal: Optional[str] = Field(default=None, max_length=10)
    latitud: Optional[Decimal] = Field(default=None)
    longitud: Optional[Decimal] = Field(default=None)
    es_principal: bool = Field(default=False)


class DireccionEntregaCreate(DireccionEntregaBase):
    pass


class DireccionEntregaUpdate(SQLModel):
    alias: Optional[str] = Field(default=None, max_length=50)
    etiqueta: Optional[str] = Field(default=None, max_length=80)
    linea1: Optional[str] = Field(default=None, min_length=1)
    linea2: Optional[str] = None
    ciudad: Optional[str] = Field(default=None, min_length=1, max_length=100)
    provincia: Optional[str] = Field(default=None, max_length=100)
    codigo_postal: Optional[str] = Field(default=None, max_length=10)
    latitud: Optional[Decimal] = Field(default=None)
    longitud: Optional[Decimal] = Field(default=None)
    es_principal: Optional[bool] = Field(default=None)


class DireccionEntregaRead(SQLModel):
    id: int
    usuario_id: int
    alias: Optional[str]
    etiqueta: Optional[str]
    linea1: str
    linea2: Optional[str]
    ciudad: str
    provincia: Optional[str]
    codigo_postal: Optional[str]
    latitud: Optional[Decimal]
    longitud: Optional[Decimal]
    es_principal: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
