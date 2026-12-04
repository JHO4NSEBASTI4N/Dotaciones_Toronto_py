"""Agregador de routers de la version 1 de la API."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    carrito,
    carga_masiva,
    categorias_producto,
    contacto,
    correos_admin,
    descuento,
    devolucion,
    factura_electronica,
    inventario,
    pedido,
    producto,
    reportes,
    rol,
    usuario,
    venta,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Autenticacion"])
api_router.include_router(carga_masiva.router, prefix="/cargas-masivas", tags=["Cargas masivas"])
api_router.include_router(contacto.router, prefix="/contacto", tags=["Contacto"])
api_router.include_router(correos_admin.router, prefix="/correos-admin", tags=["Correos administrador"])
api_router.include_router(producto.router, prefix="/productos", tags=["Productos"])
api_router.include_router(categorias_producto.router, prefix="/categorias-producto", tags=["Categorías de productos"])
api_router.include_router(inventario.router, prefix="/inventario", tags=["Inventario"])
api_router.include_router(descuento.router, prefix="/descuentos", tags=["Descuentos"])
api_router.include_router(carrito.router, prefix="/carrito", tags=["Carrito"])
api_router.include_router(pedido.router, prefix="/pedidos", tags=["Pedidos"])
api_router.include_router(venta.router, prefix="/ventas", tags=["Ventas"])
api_router.include_router(
    devolucion.router, prefix="/devoluciones", tags=["Devoluciones"]
)
api_router.include_router(rol.router, prefix="/roles", tags=["Roles"])
api_router.include_router(usuario.router, prefix="/usuarios", tags=["Usuarios"])
api_router.include_router(
    factura_electronica.router,
    prefix="/facturas-electronicas",
    tags=["Facturacion electronica (DIAN)"],
)
api_router.include_router(reportes.router, prefix="/reportes", tags=["Reportes"])
