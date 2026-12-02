# Sistema de Gestión de Cafetería y Repostería

**Proyecto Final — Bases de Datos II**

Aplicación web desarrollada con Python, Flask y MongoDB Atlas para administrar categorías, productos, clientes, empleados y ventas de una cafetería.

## Tecnologías utilizadas

- Python y Flask
- MongoDB Atlas y PyMongo
- HTML, CSS y JavaScript
- Bootstrap 5
- Jinja2

## Funcionalidades

El sistema cuenta con cinco módulos principales:

1. **Categorías:** registrar, consultar, editar y eliminar categorías.
2. **Productos:** gestionar productos con nombre, descripción, precio, stock, categoría e imagen. Incluye búsqueda, filtros y vistas independientes.
3. **Clientes:** registrar, consultar, editar y eliminar clientes.
4. **Empleados:** administrar la información de los empleados.
5. **Ventas:** registrar ventas, calcular importes, actualizar existencias, consultar el historial y cancelar ventas.

Las operaciones de ventas utilizan transacciones de MongoDB para mantener la integridad del inventario.

## Instalación

**1. Clonar el repositorio**

```bash
git clone https://github.com/LuisClaros2006/ProyectoFinalFlaskMongoDB.git
cd ProyectoFinalFlaskMongoDB
```

**2. Instalar las dependencias**

```bash
py -m pip install -r requirements.txt
```

**3. Configurar MongoDB**

Configurar la conexión con MongoDB Atlas en `database.py`, utilizando credenciales propias y sin publicarlas.

**4. Ejecutar la aplicación**

```bash
py app.py
```

Abrir en el navegador:

http://127.0.0.1:4000

## Navegación

La aplicación dispone de un panel principal desde el cual se puede acceder a los cinco módulos.

La gestión de productos incluye las siguientes vistas:

- `/products` — Listado y filtros.
- `/products/new` — Registrar producto.
- `/products/<id>` — Consultar producto.
- `/products/<id>/edit` — Editar producto.
- `/products/<id>/delete` — Eliminar producto.

VIDEO:
https://drive.google.com/file/d/1ZqGYO1ruNpGb8KHYQphVta9AX1W5plts/view?usp=sharing
