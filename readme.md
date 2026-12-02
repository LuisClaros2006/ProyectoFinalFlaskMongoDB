# Sistema de Gestión de Cafetería y Repostería

Proyecto Final de la asignatura **Bases de Datos II**.

Aplicación web desarrollada con **Python, Flask, MongoDB Atlas, PyMongo y
Jinja2** para administrar categorías, productos, clientes, empleados y
ventas de una cafetería y repostería.

---

## 1. Descripción del sistema

El sistema permite gestionar la operación básica de una cafetería:

- Organizar el catálogo mediante categorías.
- Registrar productos con nombre, descripción, precio, stock, categoría e
  imagen.
- Administrar clientes y empleados.
- Registrar ventas con uno o varios productos, descontando stock de forma
  automática y segura.
- Consultar el historial de ventas y cancelar operaciones restaurando las
  existencias.

La aplicación conserva la arquitectura modular original basada en Flask
Blueprints, modelos independientes y plantillas Jinja2 con Bootstrap 5.

---

## 2. Objetivos generales

- Implementar un CRUD completo de productos sobre MongoDB.
- Aplicar operaciones de consulta, filtrado y búsqueda directamente en la
  base de datos.
- Mantener la integridad del inventario mediante transacciones.
- Conservar el historial de ventas aunque se eliminen clientes, empleados o
  productos.
- Ofrecer una interfaz web sencilla, consistente y responsive con Bootstrap.

---

## 3. Tecnologías utilizadas

| Tecnología | Uso |
|---|---|
| Python 3 | Lenguaje del servidor |
| Flask | Framework web y Blueprints |
| PyMongo | Acceso a MongoDB |
| MongoDB Atlas | Base de datos documental en la nube |
| BSON ObjectId | Identificadores de documentos |
| BSON Decimal128 | Almacenamiento exacto de importes monetarios |
| Jinja2 | Renderizado de plantillas HTML |
| HTML5 | Estructura de las vistas |
| Bootstrap 5 | Diseño y componentes de interfaz |
| JavaScript (Fetch API) | Operaciones dinámicas en las historias de usuario existentes |

---

## 4. Requisitos previos

- Python 3.10 o superior.
- Una cuenta y un clúster de MongoDB Atlas.
- Acceso a Internet para cargar Bootstrap desde su CDN.
- Git (opcional, para el control de versiones).

En Windows, si el comando `python` no está disponible en el PATH, se puede
utilizar el lanzador `py`.

---

## 5. Instalación

1. Clonar el repositorio:

```bash
git clone https://github.com/LuisClaros2006/ProyectoFinalFlaskMongoDB.git
cd ProyectoFinalFlaskMongoDB
```

2. Crear y activar un entorno virtual:

```bash
py -m venv .venv
.venv\Scripts\activate
```

En Linux o macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

3. Instalar las dependencias:

```bash
py -m pip install -r requirements.txt
```

---

## 6. Dependencias

El archivo `requirements.txt` contiene las dependencias necesarias:

```text
Flask==3.1.3
pymongo==4.20.1
certifi==2026.11.20
```

`certifi` se utiliza para validar el certificado TLS de la conexión con
MongoDB Atlas.

---

## 7. Configuración de MongoDB Atlas

1. Crear un clúster en MongoDB Atlas.
2. Crear un usuario de base de datos con permisos de lectura y escritura.
3. Permitir el acceso desde la dirección IP del equipo.
4. Obtener la cadena de conexión del clúster.
5. Configurar la cadena y el nombre de la base de datos en `database.py`.

La aplicación utiliza la base de datos `cafeteria_db` y las colecciones
`categories`, `products`, `customers`, `employees` y `sales`.

**Importante:** la cadena de conexión es un dato sensible. No debe
publicarse en el repositorio, en capturas de pantalla ni en la
documentación. En un entorno productivo se recomienda trasladarla a
variables de entorno.

---

## 8. Ejecución de la aplicación

Desde la raíz del proyecto:

```bash
py app.py
```

La aplicación se inicia en:

```text
http://127.0.0.1:4000
```

La ruta raíz `/` redirige automáticamente al panel principal
`/general/view`.

---

## 9. Estructura de carpetas

```text
ProyectoFinalFlaskMongoDB/
├── app.py
├── database.py
├── requirements.txt
├── README.md
├── GUION_VIDEO.md
├── models/
│   ├── category.py
│   ├── product.py
│   ├── customer.py
│   ├── employee.py
│   └── sale.py
├── routes/
│   ├── categories.py
│   ├── products.py
│   ├── products_api.py
│   ├── product_helpers.py
│   ├── customers.py
│   ├── employees.py
│   ├── sales.py
│   └── general.py
├── templates/
│   ├── base.html
│   ├── general.html
│   ├── categories.html
│   ├── products.html
│   ├── products_form.html
│   ├── products_detail.html
│   ├── products_delete.html
│   ├── customers.html
│   ├── employees.html
│   ├── sales.html
│   └── 404.html
├── static/
│   └── images/
│       └── default-product.svg
├── migrations/
│   └── backfill_sale_history.py
├── scripts/
│   └── audit_data.py
└── tests/
    ├── test_validation.py
    └── test_flows.py
```

---

## 10. Historias de usuario

### HU-01. Gestión de categorías

- Registrar, consultar y editar categorías.
- Eliminar físicamente una categoría con confirmación previa.
- Bloquear la eliminación cuando existen productos asociados, indicando
  cuántos son.

### HU-02. Gestión de productos

- CRUD completo con vistas independientes.
- Registro de nombre, descripción, categoría, precio, stock y URL de imagen.
- Listado con imágenes y filtros combinados.
- Imagen predeterminada cuando falta la URL o la imagen externa no carga.
- Eliminación física con página de confirmación.

### HU-03. Gestión de clientes

- Registrar, consultar y editar clientes.
- Eliminar físicamente un cliente con confirmación.
- Conservar el nombre histórico dentro de las ventas.

### HU-04. Gestión de empleados

- Registrar, consultar y editar empleados.
- Eliminar físicamente un empleado con confirmación.
- Conservar el nombre histórico dentro de las ventas.

### HU-05. Gestión de ventas

- Registrar ventas con empleado, cliente opcional y varios productos.
- Calcular subtotales y total con precisión decimal.
- Validar stock y descontarlo dentro de una transacción.
- Consultar el historial y el detalle de cada venta.
- Cancelar ventas restaurando el stock.
- Impedir cancelaciones duplicadas.
- Mantener la eliminación lógica de ventas (`COMPLETED` / `CANCELLED`).

---

## 11. Rutas principales

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/` | Redirección al panel principal |
| GET | `/general/view` | Panel de acceso a las cinco historias |
| GET | `/categories/view` | Interfaz de categorías |
| GET | `/customers/view` | Interfaz de clientes |
| GET | `/employees/view` | Interfaz de empleados |
| GET | `/sales/view` | Interfaz de ventas |
| GET | `/products` | Listado HTML de productos con filtros |
| GET | `/products/new` | Formulario de registro |
| POST | `/products/new` | Guardar un producto |
| GET | `/products/<id>` | Detalle del producto |
| GET | `/products/<id>/edit` | Formulario de edición |
| POST | `/products/<id>/edit` | Actualizar el producto |
| GET | `/products/<id>/delete` | Confirmación de eliminación |
| POST | `/products/<id>/delete` | Eliminar físicamente el producto |
| GET | `/api/products` | Listado JSON de productos |
| POST | `/api/products` | Registrar producto vía JSON |
| PUT | `/api/products/edit/<id>` | Actualizar producto vía JSON |
| DELETE | `/api/products/<id>` | Eliminar producto vía JSON |

---

## 12. Funcionalidades de productos

- **Listado:** imagen, nombre, categoría, precio, stock y acciones.
- **Filtro por categoría:** selección de una categoría existente.
- **Búsqueda por nombre:** coincidencia parcial sin distinguir mayúsculas.
- **Rango de precios:** precio mínimo y máximo validados.
- **Filtros combinados:** las tres condiciones se aplican simultáneamente
  en una única consulta de MongoDB.
- **Imagen:** se almacena una URL HTTP o HTTPS. Si está vacía o falla, se
  muestra `static/images/default-product.svg`.
- **Vistas independientes:** listado, registro, detalle, edición y
  confirmación de eliminación.
- **Eliminación protegida:** no se permite borrar un producto que pertenece
  a una venta completada que todavía podría cancelarse y restaurar stock.

La API JSON se mantiene separada en `/api/products` para no interferir con
las páginas HTML y para que la historia de ventas siga funcionando.

---

## 13. Control de stock

El registro de una venta se ejecuta dentro de una transacción de MongoDB
con `WriteConcern('majority')`:

1. Se valida el empleado, el cliente opcional y cada producto.
2. El precio se lee desde la base de datos y se convierte a `Decimal`.
3. El stock se descuenta con una actualización condicionada:
   `stock >= cantidad`.
4. Si algún producto no tiene stock suficiente, la transacción se aborta
   por completo y no se descuenta nada.
5. La venta se inserta dentro de la misma transacción.

La cancelación cambia el estado de `COMPLETED` a `CANCELLED` y restaura las
existencias dentro de la misma transacción. Si la venta ya estaba cancelada,
la operación se rechaza y el stock no se restaura por segunda vez.

Cada ítem de venta conserva `product_name`, `unit_price` y `subtotal`, por
lo que el historial no depende de los documentos actuales de productos.

---

## 14. Eliminación física e historial

- **Categorías:** se eliminan con `delete_one()` solo si no tienen
  productos asociados.
- **Productos:** se eliminan con `delete_one()` si no tienen ventas
  completadas pendientes de cancelación.
- **Clientes y empleados:** se eliminan con `delete_one()` cuando todas sus
  ventas ya guardan el nombre histórico.
- **Ventas:** nunca se eliminan físicamente; solo cambian de estado.

Las ventas nuevas guardan `employee_name` y `customer_name`. Para las
ventas antiguas se incluye un script de migración que completa esos campos.

---

## 15. Pruebas y verificación

### Pruebas unitarias sin base de datos

```bash
py -m unittest discover -s tests -p "test_validation.py"
```

Validan precios, stock, URLs, filtros, conversión de importes y
validaciones del modelo.

### Pruebas de flujo con base aislada

Estas pruebas crean una base de datos temporal con nombre único, ejecutan
los flujos y la eliminan al finalizar. Nunca utilizan `cafeteria_db`.

```powershell
$env:RUN_DB_TESTS = "1"
py -m unittest discover -s tests -p "test_flows.py"
```

### Auditoría de solo lectura

```bash
py scripts/audit_data.py
```

Informa cuántas ventas carecen de nombres históricos, cuántos productos
tienen ventas completadas y cuántos registros conservan `status` falso.

### Migración de nombres históricos

```bash
py migrations/backfill_sale_history.py
py migrations/backfill_sale_history.py --apply
```

Sin `--apply` el script solo simula y no modifica documentos. La ejecución
con escritura debe realizarse únicamente con autorización expresa.

### Verificación manual recomendada

1. Abrir `/` y comprobar la redirección a `/general/view`.
2. Recorrer las cinco historias de usuario.
3. Registrar un producto con y sin imagen.
4. Probar los filtros por separado y combinados.
5. Editar todos los campos del producto.
6. Abrir la página de eliminación y confirmar el borrado.
7. Registrar una venta con varios productos y verificar el stock.
8. Cancelar la venta y comprobar la restauración del stock.
9. Intentar cancelar dos veces la misma venta.
10. Verificar que el historial conserva nombres e importes.

---

## 16. Visualización de la aplicación

1. Iniciar la aplicación con `py app.py`.
2. Abrir `http://127.0.0.1:4000` en el navegador.
3. Usar el panel principal para acceder a cada módulo.
4. La gestión de productos se encuentra en `/products`.

El guion sugerido para la demostración en video se encuentra en
`GUION_VIDEO.md`.

---

## Nota académica

Este proyecto fue desarrollado con fines académicos para la asignatura
Bases de Datos II. La configuración de conexión debe mantenerse fuera del
control de versiones en entornos reales.
