"""Administración de categorías de productos; no altera productos existentes."""
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.core.dependencies import ROL_ADMINISTRADOR, SesionBD, requiere_rol
from app.core.exceptions import Conflicto
from app.models.categoria_producto import CategoriaProducto
from app.models.producto import Producto

router = APIRouter(dependencies=[Depends(requiere_rol(ROL_ADMINISTRADOR))])


class NuevaCategoria(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)

    @field_validator('nombre', mode='before')
    @classmethod
    def limpiar(cls, valor):
        return ' '.join(valor.split()) if isinstance(valor, str) else valor


def _nombres(sesion):
    # Incluir categorías usadas por productos antiguos o por cargas masivas.
    lista = list(sesion.scalars(select(CategoriaProducto.nombre)))
    lista += [x for x in sesion.scalars(select(Producto.categoria).distinct()) if x and x.strip()]
    resultado = {}
    for nombre in lista:
        nombre = nombre.strip()
        resultado.setdefault(nombre.casefold(), nombre)
    return sorted(resultado.values(), key=str.casefold)


@router.get('')
def listar(sesion: SesionBD):
    return {'items': _nombres(sesion)}


@router.post('', status_code=status.HTTP_201_CREATED)
def crear(datos: NuevaCategoria, sesion: SesionBD):
    if datos.nombre.casefold() in {x.casefold() for x in _nombres(sesion)}:
        raise Conflicto('Ya existe una categoría con ese nombre.')
    sesion.add(CategoriaProducto(nombre=datos.nombre))
    try:
        sesion.commit()
    except IntegrityError:
        sesion.rollback()
        raise Conflicto('Ya existe una categoría con ese nombre.')
    return {'nombre': datos.nombre}
