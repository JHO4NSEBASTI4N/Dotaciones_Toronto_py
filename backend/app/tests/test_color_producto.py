"""Validación de color para nuevas creaciones y compatibilidad con datos anteriores."""
import pytest
from pydantic import ValidationError
from app.schemas.producto import ProductoCrear, ProductoActualizar, ProductoRespuesta
from app.tests.test_carga_masiva import acceso, xlsx, enviar

@pytest.mark.parametrize('color', ['Azul', 'Azul oscuro', 'Café', 'Rojo y blanco', 'VERDE', ''])
def test_colores_permitidos(color):
    producto = ProductoCrear(nombre='Camisa', precio=100, color=color)
    assert producto.color == (color or None)

@pytest.mark.parametrize('color', ['Azul123', '123', 'Rojo!', 'Azul/Negro', '#ffffff', 'Verde-azul'])
def test_numeros_y_simbolos_no_se_admiten(color):
    with pytest.raises(ValidationError, match='solo admite letras y espacios'):
        ProductoCrear(nombre='Camisa', precio=100, color=color)

def test_productos_previos_con_color_inusual_se_pueden_leer_y_editar():
    producto = ProductoRespuesta(id_producto=1, nombre='Camisa', precio=100, color='Azul 2')
    assert producto.color == 'Azul 2'
    assert ProductoActualizar(color='Azul 2').color == 'Azul 2'

def test_api_crear_rechaza_color_invalido_y_acepta_color_valido(cliente, sesion):
    h = acceso(cliente, sesion)
    datos = {'nombre': 'Camisa nueva', 'precio': 12000, 'categoria': 'Camisas'}
    invalido = cliente.post('/api/v1/productos', headers=h, json={**datos, 'color': 'Rojo123'})
    assert invalido.status_code == 422 and 'solo admite letras y espacios' in invalido.text
    valido = cliente.post('/api/v1/productos', headers=h, json={**datos, 'color': 'Café oscuro'})
    assert valido.status_code == 201 and valido.json()['color'] == 'Café oscuro'

def test_carga_masiva_rechaza_color_invalido_y_no_guarda(cliente, sesion):
    h = acceso(cliente, sesion)
    archivo = xlsx(cliente, h, 'productos', [['Camisa nueva', 100, 'Camisas', 'M', 'Azul1', None]])
    r = enviar(cliente, h, 'productos', archivo, True)
    assert r.status_code == 200
    assert r.json()['guardados'] == 0 and 'solo admite letras y espacios' in r.json()['errores'][0]['mensaje']
