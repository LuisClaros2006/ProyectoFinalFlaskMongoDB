from flask import Blueprint, request, render_template, redirect
from flask import url_for, flash, abort
from bson.errors import InvalidId
from decimal import InvalidOperation
import re

from database import dbConnection
from models.product import Product
from routes.product_helpers import (
    buildProductQuery,
    buildProductView,
    countCompletedSalesForProduct,
    decimalToText,
    deleteProductSafely,
    parseFilters,
    parseObjectId,
    validateProductData,
    ProductDeletionError
)


products_bp = Blueprint(
    'products',
    __name__,
    url_prefix='/products'
)

db = dbConnection()
products = db['products']
categories = db['categories']
sales = db['sales']

DEFAULT_IMAGE = 'images/default-product.svg'

FORM_FIELDS = (
    'name',
    'description',
    'category_id',
    'price',
    'stock',
    'min_stock',
    'image_url'
)


# Consultar los nombres de las categorías en una sola operación
def loadCategoryNames():
    return {
        str(category['_id']): category['name']
        for category in categories.find({}, {'name': 1})
    }


# Consultar las categorías disponibles para los formularios
def loadCategoryOptions():
    return list(categories.find().sort('name', 1))


# Leer los valores enviados por el formulario
def readFormValues(form):
    return {
        field: (form.get(field) or '')
        for field in FORM_FIELDS
    }


# Verificar la categoría seleccionada
def validateCategoryReference(values, errors):
    if 'category_id' not in values:
        return

    category = categories.find_one({
        '_id': values['category_id']
    })

    if not category:
        errors['category_id'] = 'La categoría seleccionada no existe'


# Verificar que el nombre no esté repetido
def validateUniqueName(values, errors, product_id=None):
    if 'name' not in values:
        return

    query = {
        'name': {
            '$regex': '^' + re.escape(values['name']) + '$',
            '$options': 'i'
        }
    }

    if product_id is not None:
        query['_id'] = {'$ne': product_id}

    if products.find_one(query):
        errors['name'] = 'Ya existe un producto con ese nombre'


# Mostrar el listado con filtros combinados
@products_bp.route('', methods=['GET'])
def productsList():
    values, filters, error = parseFilters(request.args)

    query = buildProductQuery(values)
    category_names = loadCategoryNames()

    result = [
        buildProductView(product, category_names)
        for product in products.find(query).sort('name', 1)
    ]

    return render_template(
        'products.html',
        products=result,
        categories=loadCategoryOptions(),
        filters=filters,
        error=error,
        default_image=DEFAULT_IMAGE
    )


# Mostrar el formulario de registro
@products_bp.route('/new', methods=['GET'])
def productsNewView():
    return render_template(
        'products_form.html',
        mode='new',
        title='Registrar producto',
        form_action=url_for('products.createProduct'),
        form_values={field: '' for field in FORM_FIELDS},
        errors={},
        categories=loadCategoryOptions(),
        current_image='',
        default_image=DEFAULT_IMAGE,
        cancel_url=url_for('products.productsList')
    )


# Registrar un producto desde el formulario
@products_bp.route('/new', methods=['POST'])
def createProduct():
    values, errors = validateProductData(request.form)

    validateCategoryReference(values, errors)
    validateUniqueName(values, errors)

    if errors:
        return render_template(
            'products_form.html',
            mode='new',
            title='Registrar producto',
            form_action=url_for('products.createProduct'),
            form_values=readFormValues(request.form),
            errors=errors,
            categories=loadCategoryOptions(),
            current_image=(request.form.get('image_url') or '').strip(),
            default_image=DEFAULT_IMAGE,
            cancel_url=url_for('products.productsList')
        ), 400

    try:
        product = Product(
            values['name'],
            values['description'],
            values['category_id'],
            values['price'],
            values['stock'],
            True,
            values['image_url'],
            values['min_stock']
        )

        products.insert_one(product.toDBCollection())

    except (InvalidOperation, ValueError):
        errors['price'] = 'El precio no puede almacenarse'

        return render_template(
            'products_form.html',
            mode='new',
            title='Registrar producto',
            form_action=url_for('products.createProduct'),
            form_values=readFormValues(request.form),
            errors=errors,
            categories=loadCategoryOptions(),
            current_image=(request.form.get('image_url') or '').strip(),
            default_image=DEFAULT_IMAGE,
            cancel_url=url_for('products.productsList')
        ), 400

    flash('Producto registrado correctamente', 'success')

    return redirect(url_for('products.productsList'))


# Mostrar el detalle de un producto
@products_bp.route('/<string:product_id>', methods=['GET'])
def productDetailView(product_id):
    object_id = parseObjectId(product_id)

    if object_id is None:
        abort(404)

    document = products.find_one({'_id': object_id})

    if not document:
        abort(404)

    product = buildProductView(document, loadCategoryNames())

    return render_template(
        'products_detail.html',
        product=product,
        default_image=DEFAULT_IMAGE
    )


# Mostrar el formulario de edición
@products_bp.route('/<string:product_id>/edit', methods=['GET'])
def productEditView(product_id):
    object_id = parseObjectId(product_id)

    if object_id is None:
        abort(404)

    document = products.find_one({'_id': object_id})

    if not document:
        abort(404)

    product = buildProductView(document, loadCategoryNames())

    form_values = {
        'name': document.get('name', ''),
        'description': document.get('description', ''),
        'category_id': str(document.get('category_id')),
        'price': decimalToText(document.get('price')),
        'stock': str(document.get('stock', 0)),
        'min_stock': str(document.get('min_stock', 5)),
        'image_url': document.get('image_url', '') or ''
    }

    return render_template(
        'products_form.html',
        mode='edit',
        title='Editar producto',
        form_action=url_for(
            'products.updateProduct',
            product_id=product['_id']
        ),
        form_values=form_values,
        errors={},
        categories=loadCategoryOptions(),
        current_image=form_values['image_url'],
        default_image=DEFAULT_IMAGE,
        cancel_url=url_for(
            'products.productDetailView',
            product_id=product['_id']
        )
    )


# Actualizar un producto desde el formulario
@products_bp.route('/<string:product_id>/edit', methods=['POST'])
def updateProduct(product_id):
    object_id = parseObjectId(product_id)

    if object_id is None:
        abort(404)

    document = products.find_one({'_id': object_id})

    if not document:
        abort(404)

    values, errors = validateProductData(request.form)

    validateCategoryReference(values, errors)
    validateUniqueName(values, errors, object_id)

    if not errors and values['stock'] != document.get('stock', 0):
        errors['stock'] = 'Modifique las existencias desde Gestión de Inventario.'

    if errors:
        return render_template(
            'products_form.html',
            mode='edit',
            title='Editar producto',
            form_action=url_for(
                'products.updateProduct',
                product_id=product_id
            ),
            form_values=readFormValues(request.form),
            errors=errors,
            categories=loadCategoryOptions(),
            current_image=(request.form.get('image_url') or '').strip(),
            default_image=DEFAULT_IMAGE,
            cancel_url=url_for(
                'products.productDetailView',
                product_id=product_id
            )
        ), 400

    try:
        updated_product = Product(
            values['name'],
            values['description'],
            values['category_id'],
            values['price'],
            document.get('stock', 0),
            document.get('status', True),
            values['image_url'],
            values['min_stock']
        )

        products.update_one(
            {'_id': object_id},
            {'$set': {key: value for key, value in updated_product.toDBCollection().items() if key != 'stock'}}
        )

    except (InvalidOperation, ValueError):
        errors['price'] = 'El precio no puede almacenarse'

        return render_template(
            'products_form.html',
            mode='edit',
            title='Editar producto',
            form_action=url_for(
                'products.updateProduct',
                product_id=product_id
            ),
            form_values=readFormValues(request.form),
            errors=errors,
            categories=loadCategoryOptions(),
            current_image=(request.form.get('image_url') or '').strip(),
            default_image=DEFAULT_IMAGE,
            cancel_url=url_for(
                'products.productDetailView',
                product_id=product_id
            )
        ), 400

    flash('Producto actualizado correctamente', 'success')

    return redirect(url_for(
        'products.productDetailView',
        product_id=product_id
    ))


# Mostrar la confirmación de eliminación
@products_bp.route('/<string:product_id>/delete', methods=['GET'])
def productDeleteView(product_id):
    object_id = parseObjectId(product_id)

    if object_id is None:
        abort(404)

    document = products.find_one({'_id': object_id})

    if not document:
        abort(404)

    product = buildProductView(document, loadCategoryNames())

    pending_sales = countCompletedSalesForProduct(
        sales,
        object_id
    )

    cancelled_sales = sales.count_documents({
        'status': 'CANCELLED',
        'items.product_id': object_id
    })

    return render_template(
        'products_delete.html',
        product=product,
        pending_sales=pending_sales,
        cancelled_sales=cancelled_sales,
        default_image=DEFAULT_IMAGE
    )


# Eliminar físicamente un producto
@products_bp.route('/<string:product_id>/delete', methods=['POST'])
def deleteProduct(product_id):
    object_id = parseObjectId(product_id)

    if object_id is None:
        abort(404)

    try:
        deleteProductSafely(db, object_id)

    except ProductDeletionError as error:
        flash(str(error), 'error')

        if error.status_code == 404:
            return redirect(url_for('products.productsList'))

        return redirect(url_for(
            'products.productDeleteView',
            product_id=product_id
        ))

    except InvalidId:
        abort(404)

    flash('Producto eliminado correctamente', 'success')

    return redirect(url_for('products.productsList'))


# Compatibilidad con el enlace anterior del panel principal
@products_bp.route('/view', methods=['GET'])
def productsView():
    return redirect(url_for('products.productsList'))
