from decimal import Decimal
from unicodedata import category
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _limpiar_texto(valor: object) -> object:
    if isinstance(valor, str):
        return " ".join(valor.split())
    return valor


def _limpiar_opcional(valor: object) -> object:
    valor = _limpiar_texto(valor)
    return valor or None if isinstance(valor, str) else valor


class ProductoBase(BaseModel):
    nombre: str = Field(min_length=2, max_length=255)
    precio: Decimal = Field(gt=0, max_digits=38, decimal_places=2)
    talla: Optional[str] = Field(default=None, max_length=255)
    color: Optional[str] = Field(default=None, max_length=255)
    imagen: Optional[str] = Field(default=None, max_length=255)
    categoria: str = Field(default="General", min_length=1, max_length=100)

    @field_validator("nombre", "categoria", mode="before")
    @classmethod
    def limpiar_requeridos(cls, valor: object) -> object:
        return _limpiar_texto(valor)

    @field_validator("nombre", "categoria")
    @classmethod
    def no_vacio(cls, valor: str) -> str:
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError("Este campo no puede quedar vacío.")
        return valor

    @field_validator("talla", "color", "imagen", mode="before")
    @classmethod
    def limpiar_opcionales(cls, valor: object) -> object:
        return _limpiar_opcional(valor)


class ProductoCrear(ProductoBase):
    """No incluye id_producto, estado ni inhabilitado: los pone el servidor."""

    @field_validator("color")
    @classmethod
    def color_solo_letras(cls, valor: Optional[str]) -> Optional[str]:
        # Se aplica solo a nuevas creaciones; no altera los productos existentes.
        if valor is not None and (
            not any(category(c).startswith("L") for c in valor)
            or any(c != " " and category(c)[0] not in {"L", "M"} for c in valor)
        ):
            raise ValueError("El color solo admite letras y espacios; no se permiten números ni símbolos.")
        return valor


class ProductoActualizar(BaseModel):
    """Todos los campos opcionales: permite PATCH parcial."""

    nombre: Optional[str] = Field(default=None, min_length=2, max_length=255)
    precio: Optional[Decimal] = Field(default=None, gt=0, max_digits=38, decimal_places=2)
    talla: Optional[str] = Field(default=None, max_length=255)
    color: Optional[str] = Field(default=None, max_length=255)
    imagen: Optional[str] = Field(default=None, max_length=255)
    categoria: Optional[str] = Field(default=None, min_length=1, max_length=100)

    @field_validator("nombre", "categoria", mode="before")
    @classmethod
    def limpiar_requeridos(cls, valor: object) -> object:
        return _limpiar_texto(valor)

    @field_validator("nombre", "categoria")
    @classmethod
    def no_vacio(cls, valor: Optional[str]) -> Optional[str]:
        if valor is None or not valor.strip():
            raise ValueError("Este campo no puede quedar vacío.")
        return valor

    @field_validator("precio")
    @classmethod
    def precio_no_nulo(cls, valor: Optional[Decimal]) -> Optional[Decimal]:
        if valor is None:
            raise ValueError("El precio debe ser mayor que cero.")
        return valor

    @field_validator("talla", "color", "imagen", mode="before")
    @classmethod
    def limpiar_opcionales(cls, valor: object) -> object:
        return _limpiar_opcional(valor)


class ProductoRespuesta(ProductoBase):
    model_config = ConfigDict(from_attributes=True)

    id_producto: int
    estado: Optional[str] = None
    inhabilitado: bool = False
    stock: Optional[int] = None

    @field_validator("inhabilitado", mode="before")
    @classmethod
    def convertir_bit_a_booleano(cls, valor: object) -> bool:
        """En MySQL esas columnas son BIT(1) y PyMySQL las devuelve como bytes.

        Sin esto, bool(b"\\x00") es True en Python: un producto inhabilitado
        se leeria como habilitado. Aqui se interpreta el byte correctamente.
        """
        if isinstance(valor, (bytes, bytearray)):
            # PyMySQL normalmente entrega BIT(1) como b"\x00" / b"\x01".
            # Algunos controladores o datos migrados lo entregan como b"0" / b"1".
            try:
                texto = bytes(valor).decode("ascii").strip()
                if texto in {"0", "1"}:
                    return texto == "1"
            except UnicodeDecodeError:
                pass
            return any(valor)
        if isinstance(valor, str):
            texto = valor.strip().lower()
            if texto in {"0", "false", "f", "no", "n", ""}:
                return False
            if texto in {"1", "true", "t", "yes", "s"}:
                return True
        return bool(valor)