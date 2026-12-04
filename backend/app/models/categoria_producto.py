"""Categorías del catálogo, independientes de la existencia de productos."""
from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base


class CategoriaProducto(Base):
    __tablename__ = 'categoria_producto'
    id_categoria: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
