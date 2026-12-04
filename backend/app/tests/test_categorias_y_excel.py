"""Pruebas con SQLite y archivos Excel de prueba, sin servicios externos."""
from io import BytesIO
from openpyxl import load_workbook
from sqlalchemy import select
from app.models.categoria_producto import CategoriaProducto
from app.models.producto import Producto
from app.models.usuario import Usuario
from app.tests.test_carga_masiva import acceso, xlsx, enviar


def test_categorias_crear_listar_y_permisos(cliente, sesion):
    CategoriaProducto.__table__.create(sesion.bind, checkfirst=True)
    admin = acceso(cliente, sesion); cliente_h = acceso(cliente, sesion, 2)
    sesion.add(Producto(nombre='Prenda antigua', precio=100, categoria='Camisas', inhabilitado=False)); sesion.commit()
    url = '/api/v1/categorias-producto'
    assert cliente.get(url).status_code == 401
    assert cliente.get(url, headers=cliente_h).status_code == 403
    assert cliente.post(url, headers=cliente_h, json={'nombre': 'Botas'}).status_code == 403
    r = cliente.post(url, headers=admin, json={'nombre': '  Protección   industrial  '})
    assert r.status_code == 201 and r.json()['nombre'] == 'Protección industrial'
    assert cliente.post(url, headers=admin, json={'nombre': 'protección industrial'}).status_code == 409
    assert cliente.post(url, headers=admin, json={'nombre': 'camisas'}).status_code == 409
    assert cliente.post(url, headers=admin, json={'nombre': '   '}).status_code == 422
    items = cliente.get(url, headers=admin).json()['items']
    assert 'Protección industrial' in items and 'Camisas' in items
    assert sesion.scalar(select(CategoriaProducto).where(CategoriaProducto.nombre == 'Protección industrial')) is not None


def test_usuario_excel_numericos_como_texto(cliente, sesion, monkeypatch):
    from app.services import carga_masiva
    enviados = []
    monkeypatch.setattr(carga_masiva, 'notificar', lambda destinatarios: enviados.extend(destinatarios) or [{'fila': d['fila'], 'correo': d['correo'], 'estado': 'aceptado'} for d in destinatarios])
    h = acceso(cliente, sesion)
    archivo = xlsx(cliente, h, 'usuarios', [['María Pérez', 'maria@example.com', 12345678, 3201234567, 12345, 2]])
    assert enviar(cliente, h, 'usuarios', archivo).json()['validos'] == 1
    assert not enviados
    r = enviar(cliente, h, 'usuarios', archivo, True).json()
    assert r['guardados'] == 1 and len(enviados) == 1
    persona = sesion.scalar(select(Usuario).where(Usuario.correo == 'maria@example.com'))
    assert (persona.documento, persona.telefono, persona.direccion) == ('12345678', '3201234567', '12345')


def test_ceros_formato_numerico_simple_y_como_texto(cliente, sesion):
    h = acceso(cliente, sesion)
    archivo = xlsx(cliente, h, 'usuarios', [['Ana Pérez', 'ana@example.com', 123456, '003201234567', '005', 2]])
    w = load_workbook(BytesIO(archivo)); w['Datos']['C2'].number_format = '00000000'
    buf=BytesIO(); w.save(buf)
    r=enviar(cliente, h, 'usuarios', buf.getvalue(), True).json()
    assert r['guardados'] == 1, r
    persona=sesion.scalar(select(Usuario).where(Usuario.correo == 'ana@example.com'))
    assert (persona.documento, persona.telefono, persona.direccion) == ('00123456', '003201234567', '005')


def test_valores_numericos_con_decimales_y_mas_15_digitos_rechazados(cliente, sesion):
    h = acceso(cliente, sesion)
    for dato in [1.5, 1234567890123456]:
        archivo=xlsx(cliente, h, 'usuarios', [['Ana Pérez', 'ana@example.com', 12345678, 3201234567, dato, 2]])
        r=enviar(cliente, h, 'usuarios', archivo, True).json()
        assert r['guardados'] == 0 and 'direccion' in r['errores'][0]['mensaje']
    assert sesion.scalar(select(Usuario).where(Usuario.correo == 'ana@example.com')) is None
