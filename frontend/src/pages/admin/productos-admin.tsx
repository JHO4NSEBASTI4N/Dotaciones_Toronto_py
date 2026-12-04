import { CargaMasiva } from "../../components/carga-masiva";
// src/pages/admin/productos.tsx
//
// Catálogo de dotaciones. No hay DELETE: se inhabilita y se puede rehabilitar.

import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Package, PackageMinus, PackagePlus, Pencil, Plus, RefreshCw, Shirt, Tag, X } from "../../components/iconos";

import { api, pesos, productos, traerTodo, urlImagenProducto } from "../../services/api";
import "../../assets/style/categorias-producto.css";
import { BotonesReportesAdmin } from "../../components/botones-reportes-admin";
import { contarPorCategoria } from "../../services/analitica-reportes";
import type { ReporteAdmin } from "../../services/reportes";
import { useSesion } from "../../context/sesion-contexto";
import {
  Aviso,
  BarraListado,
  CajaBusqueda,
  EncabezadoModulo,
  EtiquetaActivo,
  FiltroEstado,
  FilaIndicadores,
  Indicador,
  TablaCargando,
  TablaVacia,
} from "../../components/indicadores";
import type { Producto } from "../../types";
import { FeedbackValidacion } from "../../components/feedback-validacion";
import { useCamposTocados } from "../../hooks/use-campos-tocados";
import { validarMontoPositivo, validarTextoObligatorio } from "../../utils/validaciones";

interface Formulario {
  nombre: string;
  precio: string;
  categoria: string;
  talla: string;
  color: string;
  imagen: string;
}

// Tallas predefinidas para reducir errores al digitarlas.
const TALLAS_LETRAS = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL", "4XL", "5XL"];
const TALLAS_NUMERICAS = Array.from({ length: 61 }, (_, talla) => String(talla));
const TALLAS_PREDEFINIDAS = new Set([...TALLAS_LETRAS, ...TALLAS_NUMERICAS, "Única"]);

const FORMULARIO_VACIO: Formulario = {
  nombre: "",
  precio: "",
  categoria: "",
  talla: "",
  color: "",
  imagen: "",
};

export default function ProductosAdmin() {
  const { usuario } = useSesion();

  const [lista, setLista] = useState<Producto[]>([]);
  const [cargando, setCargando] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState("");
  const [mensaje, setMensaje] = useState("");

  const [busqueda, setBusqueda] = useState("");
  const [filtroCategoria, setFiltroCategoria] = useState("");
  const [soloInactivos, setSoloInactivos] = useState("");
  const [categoriasCatalogo, setCategoriasCatalogo] = useState<string[]>([]);
  const [categoriasAbiertas, setCategoriasAbiertas] = useState(false);
  const [nombreCategoria, setNombreCategoria] = useState("");
  const [errorCategorias, setErrorCategorias] = useState("");
  const [mensajeCategoria, setMensajeCategoria] = useState("");
  const [cargandoCategorias, setCargandoCategorias] = useState(true);
  const [guardandoCategoria, setGuardandoCategoria] = useState(false);

  const [modalAbierto, setModalAbierto] = useState(false);
  const [editando, setEditando] = useState<Producto | null>(null);
  const [formulario, setFormulario] = useState<Formulario>(FORMULARIO_VACIO);
  const [archivoImagen, setArchivoImagen] = useState<File | null>(null);
  const [vistaPrevia, setVistaPrevia] = useState("");
  const [errorImagen, setErrorImagen] = useState("");
  const [avisoColor, setAvisoColor] = useState("");
  const { tocar, tocarVarios, mostrar, reiniciar } = useCamposTocados();
  const erroresCampos = {
    nombre: validarTextoObligatorio(formulario.nombre, "El nombre", 2, 255),
    categoria: validarTextoObligatorio(formulario.categoria, "La categoría", 1, 100),
    precio: validarMontoPositivo(formulario.precio, "El precio"),
    talla: formulario.talla.length > 255 ? "La talla no puede superar 255 caracteres." : null,
    color: formulario.color.length > 255
      ? "El color no puede superar 255 caracteres."
      : !editando && formulario.color.trim() && (!/[\p{L}]/u.test(formulario.color) || /[^\p{L}\p{M} ]/u.test(formulario.color))
        ? "El color solo admite letras y espacios; no se permiten números ni símbolos."
        : null,
  };

  const cargarDatos = useCallback(async () => {
    setCargando(true);
    setError("");

    try {
      const datos = await traerTodo((saltar, limite) =>
        productos.listar({ saltar, limite, incluir_inhabilitados: true })
      );
      setLista(datos.items);
    } catch (fallo) {
      setError(fallo instanceof Error ? fallo.message : "No se pudo cargar el catálogo.");
    } finally {
      setCargando(false);
    }
  }, []);

  const cargarCategorias = useCallback(async () => {
    setCargandoCategorias(true);
    try {
      const datos = await api.get<{ items: string[] }>("/categorias-producto", { redirigirEnError: false });
      setCategoriasCatalogo(datos.items);
      setErrorCategorias("");
    } catch (fallo) {
      setErrorCategorias(fallo instanceof Error ? fallo.message : "No se pudieron cargar las categorías.");
    } finally {
      setCargandoCategorias(false);
    }
  }, []);

  useEffect(() => {
    void cargarDatos();
    void cargarCategorias();
  }, [cargarDatos, cargarCategorias]);

  const categorias = useMemo(
    () => Array.from(new Set([...categoriasCatalogo, ...lista.map((producto) => producto.categoria).filter(Boolean)])).sort((a, b) => a.localeCompare(b, "es")),
    [lista, categoriasCatalogo]
  );

  const agregarCategoria = async (evento: FormEvent) => {
    evento.preventDefault();
    const nombre = nombreCategoria.trim().replace(/\s+/g, " ");
    if (!nombre) { setErrorCategorias("Escribe el nombre de la categoría."); return; }
    setGuardandoCategoria(true);
    setErrorCategorias("");
    setMensajeCategoria("");
    try {
      await api.post("/categorias-producto", { nombre }, { redirigirEnError: false });
      setNombreCategoria("");
      setMensajeCategoria(`Categoría ${nombre} creada.`);
      await cargarCategorias();
    } catch (fallo) {
      setErrorCategorias(fallo instanceof Error ? fallo.message : "No se pudo crear la categoría.");
    } finally {
      setGuardandoCategoria(false);
    }
  };

  const resumen = useMemo(
    () => ({
      total: lista.length,
      activos: lista.filter((p) => !p.inhabilitado).length,
      inactivos: lista.filter((p) => p.inhabilitado).length,
      categorias: categorias.length,
    }),
    [lista, categorias]
  );

  const filtrados = useMemo(() => {
    const texto = busqueda.trim().toLowerCase();

    return lista.filter((producto) => {
      const coincideTexto =
        !texto ||
        producto.nombre.toLowerCase().includes(texto) ||
        (producto.talla ?? "").toLowerCase().includes(texto) ||
        (producto.color ?? "").toLowerCase().includes(texto);

      const coincideCategoria = !filtroCategoria || producto.categoria === filtroCategoria;

      const coincideEstado =
        !soloInactivos ||
        (soloInactivos === "activos" && !producto.inhabilitado) ||
        (soloInactivos === "inactivos" && producto.inhabilitado);

      return coincideTexto && coincideCategoria && coincideEstado;
    });
  }, [lista, busqueda, filtroCategoria, soloInactivos]);

  const crearReporte = (): ReporteAdmin => ({
    modulo: "productos",
    titulo: "Reporte de productos",
    generado_por: usuario?.nombre ?? "Administrador",
    indicadores: [
      { etiqueta: "Productos filtrados", valor: String(filtrados.length) },
      { etiqueta: "Disponibles", valor: String(filtrados.filter((producto) => !producto.inhabilitado).length) },
      { etiqueta: "Inhabilitados", valor: String(filtrados.filter((producto) => producto.inhabilitado).length) },
    ],
    columnas: [
      { clave: "id", titulo: "ID" },
      { clave: "nombre", titulo: "Producto" },
      { clave: "categoria", titulo: "Categoría" },
      { clave: "talla", titulo: "Talla" },
      { clave: "color", titulo: "Color" },
      { clave: "precio_cop", titulo: "Precio COP" },
      { clave: "estado", titulo: "Estado" },
    ],
    filas: filtrados.map((producto) => ({
      id: producto.id_producto,
      nombre: producto.nombre,
      categoria: producto.categoria,
      talla: producto.talla,
      color: producto.color,
      precio_cop: Number(producto.precio),
      estado: producto.inhabilitado
        ? "Inhabilitado"
        : typeof producto.stock === "number" && producto.stock <= 0
          ? "Agotado"
          : "Disponible",
    })),
    grafica: contarPorCategoria(
      filtrados.map((producto) => producto.categoria),
      "Productos por categoría"
    ),
  });

  const abrirNuevo = () => {
    setEditando(null);
    setAvisoColor("");
    setFormulario(FORMULARIO_VACIO);
    reiniciar();
    setArchivoImagen(null);
    setVistaPrevia("");
    setErrorImagen("");
    setError("");
    setModalAbierto(true);
  };

  const abrirEdicion = (producto: Producto) => {
    setEditando(producto);
    setAvisoColor("");
    setFormulario({
      nombre: producto.nombre,
      precio: String(Number(producto.precio)),
      categoria: producto.categoria,
      talla: producto.talla ?? "",
      color: producto.color ?? "",
      imagen: producto.imagen ?? "",
    });
    setArchivoImagen(null);
    setErrorImagen("");
    reiniciar();
    setVistaPrevia(urlImagenProducto(producto.imagen));
    setError("");
    setModalAbierto(true);
  };

  const guardar = async (evento: FormEvent) => {
    evento.preventDefault();
    const validacion = Object.values(erroresCampos).find(Boolean);
    if (validacion) {
      tocarVarios(Object.keys(erroresCampos));
      setError(validacion);
      return;
    }

    setGuardando(true);
    setError("");

    const datos = {
      nombre: formulario.nombre.trim(),
      precio: Number(formulario.precio),
      categoria: formulario.categoria.trim(),
      talla: formulario.talla.trim() || null,
      color: formulario.color.trim() || null,
      imagen: formulario.imagen.trim() || null,
    };

    try {
      if (archivoImagen) {
        const subida = await productos.subirImagen(archivoImagen);
        datos.imagen = subida.imagen;
      }

      if (editando) {
        await productos.actualizar(editando.id_producto, datos);
        setMensaje(`Producto ${formulario.nombre} actualizado.`);
      } else {
        await productos.crear(datos);
        setMensaje(`Producto ${formulario.nombre} creado.`);
      }

      setModalAbierto(false);
      await cargarDatos();
    } catch (fallo) {
      setError(fallo instanceof Error ? fallo.message : "No se pudo guardar el producto.");
    } finally {
      setGuardando(false);
    }
  };

  const alternarEstado = async (producto: Producto) => {
    const confirmado = window.confirm(
      producto.inhabilitado
        ? `¿Volver a habilitar ${producto.nombre}?`
        : `¿Inhabilitar ${producto.nombre}? Dejará de aparecer en el catálogo, pero no se borra.`
    );
    if (!confirmado) return;

    try {
      if (producto.inhabilitado) await productos.habilitar(producto.id_producto);
      else await productos.inhabilitar(producto.id_producto);

      setMensaje(
        producto.inhabilitado
          ? `${producto.nombre} quedó habilitado.`
          : `${producto.nombre} quedó inhabilitado.`
      );
      await cargarDatos();
    } catch (fallo) {
      setError(fallo instanceof Error ? fallo.message : "No se pudo cambiar el estado.");
    }
  };

  const seleccionarImagen = (evento: React.ChangeEvent<HTMLInputElement>) => {
    const archivo = evento.currentTarget.files?.[0];
    evento.currentTarget.value = "";
    if (!archivo) return;

    const tiposPermitidos = ["image/jpeg", "image/png", "image/webp"];
    if (!tiposPermitidos.includes(archivo.type)) {
      setArchivoImagen(null);
      setVistaPrevia(editando ? urlImagenProducto(editando.imagen) : "");
      tocar("imagen");
      setErrorImagen("Selecciona una imagen JPG, PNG o WebP.");
      return;
    }
    if (archivo.size > 5 * 1024 * 1024) {
      setArchivoImagen(null);
      setVistaPrevia(editando ? urlImagenProducto(editando.imagen) : "");
      tocar("imagen");
      setErrorImagen("La imagen no puede superar 5 MB.");
      return;
    }

    setError("");
    setErrorImagen("");
    tocar("imagen");
    setArchivoImagen(archivo);
    const lector = new FileReader();
    lector.onload = () => setVistaPrevia(String(lector.result ?? ""));
    lector.readAsDataURL(archivo);
  };

  const quitarImagen = () => {
    setArchivoImagen(null);
    setErrorImagen("");
    setVistaPrevia("");
    setFormulario((previo) => ({ ...previo, imagen: "" }));
  };

  const cierraSiEsFondo = (evento: React.MouseEvent<HTMLDivElement>) => {
    if (evento.target === evento.currentTarget) setModalAbierto(false);
  };

  return (
    <section className="dt-modulo">
      <EncabezadoModulo
        seccion="Administración"
        titulo="Productos"
        descripcion="Dotaciones que vende la empresa, con su precio en pesos y su talla."
        rol={usuario ? { nombre: usuario.nombre_rol, clase: "admin" } : undefined}
        accion={
          <div className="dt-acciones-admin-encabezado">
            <BotonesReportesAdmin crearReporte={crearReporte} alError={setError} deshabilitado={cargando} />
            <button type="button" className="dt-accion-principal" onClick={abrirNuevo}>
              <Plus size={15} />
              Nuevo producto
            </button>
          </div>
        }
      />

      <CargaMasiva tipo="productos" alGuardar={() => { void cargarDatos(); void cargarCategorias(); }} />

      <section className="dt-categorias" aria-label="Categorías de productos">
        <button type="button" className="dt-categorias__cabecera" onClick={() => setCategoriasAbiertas(!categoriasAbiertas)} aria-expanded={categoriasAbiertas} aria-controls="categorias-producto-panel">
          <span><Tag size={18} /> <strong>Categorías de productos</strong></span>
          <span>{categoriasAbiertas ? "Ocultar" : "Ver y agregar"}</span>
        </button>
        {categoriasAbiertas && <div id="categorias-producto-panel" className="dt-categorias__contenido">
          <p>Consulta las categorías y agrega las que necesites antes de crear un producto.</p>
          <form onSubmit={(e) => void agregarCategoria(e)} className="dt-categorias__formulario">
            <label htmlFor="nueva-categoria">Nombre de la categoría</label>
            <div><input id="nueva-categoria" value={nombreCategoria} onChange={(e) => setNombreCategoria(e.target.value)} maxLength={100} placeholder="Ejemplo: Pantalones" required />
            <button type="submit" className="dt-accion-principal" disabled={guardandoCategoria || cargandoCategorias}>{guardandoCategoria ? "Guardando…" : "Agregar categoría"}</button></div>
          </form>
          {errorCategorias && <p className="dt-categorias__error" role="alert">{errorCategorias}</p>}
          {mensajeCategoria && <p className="dt-categorias__exito" role="status">{mensajeCategoria}</p>}
          {cargandoCategorias ? <p>Cargando categorías…</p> : categorias.length ? <ul className="dt-categorias__lista">{categorias.map((categoria) => <li key={categoria}>{categoria}</li>)}</ul> : <p>Aún no hay categorías disponibles.</p>}
          {errorCategorias && <button type="button" className="dt-boton-secundario" onClick={() => void cargarCategorias()}>Reintentar consulta</button>}
        </div>}
      </section>
      {errorCategorias && !categoriasAbiertas && <Aviso tipo="error" mensaje={`No se pudieron consultar las categorías: ${errorCategorias}`} onCerrar={() => setCategoriasAbiertas(true)} />}

      {error && !modalAbierto && <Aviso tipo="error" mensaje={error} onCerrar={() => setError("")} />}
      {mensaje && <Aviso tipo="exito" mensaje={mensaje} onCerrar={() => setMensaje("")} />}

      <FilaIndicadores>
        <Indicador etiqueta="Productos" valor={resumen.total} descripcion="En el catálogo" icono={Package} tono="azul" cargando={cargando} />
        <Indicador etiqueta="Disponibles" valor={resumen.activos} descripcion="Visibles para el cliente" icono={PackagePlus} tono="verde" cargando={cargando} />
        <Indicador etiqueta="Inhabilitados" valor={resumen.inactivos} descripcion="Fuera del catálogo" icono={PackageMinus} tono="rojo" cargando={cargando} />
        <Indicador etiqueta="Categorías" valor={resumen.categorias} descripcion="Tipos de dotación" icono={Tag} tono="morado" cargando={cargando} />
      </FilaIndicadores>

      <section className="dt-listado">
        <BarraListado
          titulo="Catálogo"
          descripcion={`${filtrados.length} de ${lista.length} productos`}
          Icono={Shirt}
        >
          <CajaBusqueda valor={busqueda} onCambio={setBusqueda} marcador="Nombre, talla o color" />

          <FiltroEstado
            valor={filtroCategoria}
            onCambio={setFiltroCategoria}
            opciones={[
              { valor: "", texto: "Todas las categorías" },
              ...categorias.map((categoria) => ({ valor: categoria, texto: categoria })),
            ]}
          />

          <FiltroEstado
            valor={soloInactivos}
            onCambio={setSoloInactivos}
            opciones={[
              { valor: "", texto: "Todos" },
              { valor: "activos", texto: "Disponibles" },
              { valor: "inactivos", texto: "Inhabilitados" },
            ]}
          />

          <button
            type="button"
            className="dt-boton-icono"
            onClick={() => void cargarDatos()}
            disabled={cargando}
            title="Refrescar"
          >
            <RefreshCw size={15} className={cargando ? "dt-girando" : ""} />
          </button>
        </BarraListado>

        {cargando ? (
          <TablaCargando mensaje="Consultando el catálogo…" />
        ) : filtrados.length === 0 ? (
          <TablaVacia
            titulo="No hay productos"
            mensaje="Ajusta los filtros o crea el primer producto del catálogo."
            Icono={Package}
            accion={
              <button type="button" className="dt-accion-principal" onClick={abrirNuevo}>
                <Plus size={15} /> Nuevo producto
              </button>
            }
          />
        ) : (
          <div className="dt-tabla-scroll">
            <table className="dt-tabla">
              <thead>
                <tr>
                  <th>Producto</th>
                  <th>Categoría</th>
                  <th>Talla</th>
                  <th>Color</th>
                  <th>Precio</th>
                  <th>Estado</th>
                  <th className="dt-columna-acciones">Acciones</th>
                </tr>
              </thead>

              <tbody>
                {filtrados.map((producto) => (
                  <tr key={producto.id_producto}>
                    <td>
                      <div className="dt-identidad-fila">
                        <span className="dt-avatar-fila">
                          {producto.imagen ? (
                            <img
                              className="dt-producto-miniatura"
                              src={urlImagenProducto(producto.imagen)}
                              alt={producto.nombre}
                            />
                          ) : (
                            <Shirt size={16} />
                          )}
                        </span>
                        <div>
                          <span className="dt-fila-principal">{producto.nombre}</span>
                          <span className="dt-fila-secundaria">
                            Código #{producto.id_producto}
                          </span>
                        </div>
                      </div>
                    </td>

                    <td>{producto.categoria}</td>
                    <td>{producto.talla ?? "—"}</td>
                    <td>{producto.color ?? "—"}</td>
                    <td>
                      <span className="dt-fila-principal">{pesos(producto.precio)}</span>
                    </td>

                    <td>
                      <EtiquetaActivo
                        activo={
                          !producto.inhabilitado &&
                          !(typeof producto.stock === "number" && producto.stock <= 0)
                        }
                        textoActivo="Disponible"
                        textoInactivo={producto.inhabilitado ? "Inhabilitado" : "Agotado"}
                      />
                    </td>

                    <td>
                      <div className="dt-acciones-fila">
                        <button
                          type="button"
                          className="dt-boton-icono"
                          title="Editar"
                          onClick={() => abrirEdicion(producto)}
                        >
                          <Pencil size={14} />
                        </button>

                        <button
                          type="button"
                          className="dt-boton-icono dt-boton-peligro"
                          title={producto.inhabilitado ? "Habilitar" : "Inhabilitar"}
                          onClick={() => void alternarEstado(producto)}
                        >
                          {producto.inhabilitado ? <PackagePlus size={14} /> : <PackageMinus size={14} />}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {modalAbierto && (
        <div className="dt-modal-fondo" onMouseDown={cierraSiEsFondo}>
          <section className="dt-modal" role="dialog" aria-modal="true">
            <header className="dt-modal-encabezado">
              <span className="dt-modal-icono">
                <Shirt size={21} />
              </span>

              <div className="dt-modal-titulo-grupo">
                <span className="dt-migas">{editando ? "Editar" : "Nuevo producto"}</span>
                <h2>{editando ? editando.nombre : "Registrar dotación"}</h2>
                <p>El precio se escribe en pesos colombianos, sin puntos ni comas.</p>
              </div>

              <button
                type="button"
                className="dt-boton-cerrar-modal"
                onClick={() => setModalAbierto(false)}
                aria-label="Cerrar"
              >
                <X size={16} />
              </button>
            </header>

            {error && <Aviso tipo="error" mensaje={error} onCerrar={() => setError("")} />}

            <form onSubmit={guardar} noValidate>
              <div className="dt-formulario-contenido">
                <div className="dt-formulario-grid">
                  <label className="dt-campo-ancho">
                    Nombre <span>*</span>
                    <input
                      minLength={2}
                      maxLength={255}
                      value={formulario.nombre}
                      onChange={(e) => { setFormulario({ ...formulario, nombre: e.target.value }); tocar("nombre"); }}
                      onBlur={() => tocar("nombre")}
                      aria-invalid={mostrar("nombre") && Boolean(erroresCampos.nombre)}
                      aria-describedby="producto-nombre-feedback"
                      required
                    />
                    <FeedbackValidacion id="producto-nombre-feedback" error={erroresCampos.nombre} mostrar={mostrar("nombre")} />
                  </label>

                  <label>
                    Categoría <span>*</span>
                    <select
                      value={formulario.categoria}
                      onChange={(e) => { setFormulario({ ...formulario, categoria: e.target.value }); tocar("categoria"); }}
                      onBlur={() => tocar("categoria")}
                      aria-invalid={mostrar("categoria") && Boolean(erroresCampos.categoria)}
                      aria-describedby="producto-categoria-feedback"
                      required
                    >
                      <option value="">Selecciona una categoría</option>
                      {editando && formulario.categoria && !categorias.includes(formulario.categoria) && <option value={formulario.categoria}>{formulario.categoria} (actual)</option>}
                      {categorias.map((categoria) => <option key={categoria} value={categoria}>{categoria}</option>)}
                    </select>
                    <FeedbackValidacion id="producto-categoria-feedback" error={erroresCampos.categoria} mostrar={mostrar("categoria")} />
                  </label>

                  <label>
                    Precio (COP) <span>*</span>
                    <input
                      type="number"
                      min={0.01}
                      step={0.01}
                      value={formulario.precio}
                      onChange={(e) => { setFormulario({ ...formulario, precio: e.target.value }); tocar("precio"); }}
                      onBlur={() => tocar("precio")}
                      aria-invalid={mostrar("precio") && Boolean(erroresCampos.precio)}
                      aria-describedby="producto-precio-feedback"
                      required
                    />
                    <FeedbackValidacion id="producto-precio-feedback" error={erroresCampos.precio} mostrar={mostrar("precio")} />
                  </label>

                  <label>
                    Talla
                    <select
                      value={formulario.talla}
                      onChange={(e) => { setFormulario({ ...formulario, talla: e.target.value }); tocar("talla"); }}
                      onBlur={() => tocar("talla")}
                      aria-invalid={mostrar("talla") && Boolean(erroresCampos.talla)}
                      aria-describedby="producto-talla-feedback"
                    >
                      <option value="">Sin talla / seleccionar</option>
                      {editando && editando.talla && !TALLAS_PREDEFINIDAS.has(editando.talla) && (
                        <option value={editando.talla}>{editando.talla} (talla actual)</option>
                      )}
                      <option value="Única">Talla única</option>
                      <optgroup label="Tallas en letras">
                        {TALLAS_LETRAS.map((talla) => <option key={talla} value={talla}>{talla}</option>)}
                      </optgroup>
                      <optgroup label="Tallas numéricas">
                        {TALLAS_NUMERICAS.map((talla) => <option key={talla} value={talla}>{talla}</option>)}
                      </optgroup>
                    </select>
                    <FeedbackValidacion id="producto-talla-feedback" error={erroresCampos.talla} mostrar={mostrar("talla")} valido="Talla opcional válida." />
                  </label>

                  <label>
                    Color
                    <input
                      maxLength={255}
                      value={formulario.color}
                      onChange={(e) => {
                        const valor = e.target.value;
                        tocar("color");
                        if (!editando && /[^\p{L}\p{M} ]/u.test(valor)) {
                          setAvisoColor("Solo se permiten letras y espacios; no se agregó el carácter.");
                          return;
                        }
                        setAvisoColor("");
                        setFormulario({ ...formulario, color: valor });
                      }}
                      onBlur={() => tocar("color")}
                      aria-invalid={mostrar("color") && Boolean(erroresCampos.color)}
                      aria-describedby="producto-color-feedback producto-color-aviso"
                      placeholder="Ejemplo: Azul oscuro"
                    />
                    <FeedbackValidacion id="producto-color-feedback" error={erroresCampos.color} mostrar={mostrar("color")} valido="Color opcional válido." />
                    <small id="producto-color-aviso" role="status">{avisoColor}</small>
                  </label>

                  <div className="dt-campo-ancho dt-imagen-producto-campo">
                    <span>Imagen del producto</span>
                    <input
                      className="dt-selector-imagen"
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      onChange={seleccionarImagen}
                      disabled={guardando}
                      aria-label="Elegir imagen del producto"
                      aria-invalid={mostrar("imagen") && Boolean(errorImagen)}
                      aria-describedby="producto-imagen-feedback"
                    />
                    <small>JPG, PNG o WebP · máximo 5 MB</small>
                    <FeedbackValidacion id="producto-imagen-feedback" error={errorImagen || null} mostrar={mostrar("imagen")} valido={archivoImagen ? "Imagen compatible seleccionada." : "La imagen es opcional."} />
                    {vistaPrevia && (
                      <div className="dt-imagen-producto-previa">
                        <img src={vistaPrevia} alt="Vista previa del producto" />
                        <div>
                          <strong>{archivoImagen?.name ?? "Imagen actual"}</strong>
                          <button type="button" className="dt-boton-secundario" onClick={quitarImagen} disabled={guardando}>
                            Quitar imagen
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>

              <footer className="dt-modal-acciones">
                <button
                  type="button"
                  className="dt-boton-secundario"
                  onClick={() => setModalAbierto(false)}
                  disabled={guardando}
                >
                  Cancelar
                </button>

                <button type="submit" className="dt-accion-principal" disabled={guardando}>
                  {guardando ? <span className="dt-spinner" /> : <Package size={15} />}
                  {editando ? "Guardar cambios" : "Crear producto"}
                </button>
              </footer>
            </form>
          </section>
        </div>
      )}
    </section>
  );
}
