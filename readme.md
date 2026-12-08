# Sistema de Gestión de Cafetería y Repostería

**Proyecto Final — Bases de Datos II**

Aplicación web desarrollada con Python, Flask y MongoDB Atlas para administrar las operaciones de una cafetería y repostería.

El sistema cuenta con 11 historias de usuario que permiten gestionar productos, inventario, proveedores, ventas, pedidos, empleados y otras funcionalidades administrativas.

## Tecnologías utilizadas

- **Python y Flask:** desarrollo del backend y gestión de rutas.
- **MongoDB Atlas:** base de datos NoSQL orientada a documentos.
- **PyMongo:** conexión y operaciones con MongoDB.
- **HTML, CSS y JavaScript:** desarrollo de interfaces.
- **Bootstrap 5:** diseño visual y componentes.
- **Jinja2:** generación de páginas HTML.

## Historias de usuario implementadas

| Código | Funcionalidad | Descripción |
|---|---|---|
| HU-01 | Gestión de Categorías | Registrar, consultar, editar y eliminar categorías. |
| HU-02 | Gestión de Productos | Administrar productos, precios, imágenes, categorías y existencias. |
| HU-03 | Gestión de Clientes | Registrar, consultar, editar y eliminar clientes. |
| HU-04 | Gestión de Empleados | Administrar la información de los empleados. |
| HU-05 | Gestión de Ventas | Registrar ventas, consultar historial y cancelar operaciones. |
| HU-06 | Gestión de Inventario | Registrar reposiciones, ajustes y movimientos de stock. |
| HU-07 | Gestión de Proveedores | Administrar proveedores mediante operaciones CRUD. |
| HU-08 | Reportes de Ventas | Consultar ingresos, ventas por fechas y productos más vendidos. |
| HU-09 | Alertas de Stock Bajo | Identificar productos con existencias bajas o agotadas. |
| HU-10 | Horarios de Empleados | Registrar, consultar y administrar turnos de trabajo. |
| HU-11 | Gestión de Pedidos | Registrar pedidos y controlar sus estados de preparación y entrega. |

## Integración NoSQL con MongoDB

El proyecto utiliza MongoDB Atlas como sistema de almacenamiento de información.

Se implementan colecciones para administrar los diferentes módulos de la aplicación, utilizando documentos BSON e identificadores `ObjectId`.

En módulos como **Ventas y Pedidos**, los documentos almacenan arreglos de productos con sus cantidades, precios unitarios y subtotales, permitiendo conservar la información histórica de cada operación.

Además, se utilizan transacciones de MongoDB para garantizar la integridad del inventario al registrar o cancelar ventas y al realizar movimientos de stock.

## Instalación y ejecución

**1. Clonar el repositorio**

```bash
git clone https://github.com/LuisClaros2006/ProyectoFinalFlaskMongoDB.git
cd ProyectoFinalFlaskMongoDB
```

**2. Instalar las dependencias**

```bash
py -m pip install -r requirements.txt
```

**3. Configurar MongoDB Atlas**

Configurar la conexión a MongoDB Atlas en `database.py`, utilizando credenciales propias y una dirección IP autorizada.

**4. Iniciar la aplicación**

```bash
py app.py
```

Abrir en el navegador:

http://127.0.0.1:4000

Desde el panel principal se puede acceder a las 11 historias de usuario.

## Desarrollo

Se utilizó **Trello** para organizar las actividades y **GitHub** para gestionar el código mediante ramas de desarrollo, commits y Pull Requests.

Las funcionalidades fueron implementadas y probadas antes de integrarse a la rama principal `main`.

## Enlaces del proyecto

**Repositorio GitHub:**

https://github.com/LuisClaros2006/ProyectoFinalFlaskMongoDB

**Tablero Trello:**

https://trello.com/b/t4vgbC2a/proyecto-final-flask-mongodb

**Video de presentación del Sprint Final:**

[[Pegar aquí el enlace de YouTube]](https://youtu.be/kzTmsiz5KTc)
