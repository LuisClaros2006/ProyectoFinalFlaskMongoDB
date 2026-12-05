from flask import Blueprint, request, jsonify
from bson.errors import InvalidId
from decimal import InvalidOperation
import re

from database import dbConnection
from models.product import Product
from routes.product_helpers import (
    buildProductQuery,
    buildProductView,
    deleteProductSafely,
    parseFilters,
    parseObjectId,
    validateProductData,
    ProductDeletionError
)


products_api_bp = Blueprint(
    'products_api',
    __name__,
    url_prefix='/api/products'
)

db = dbConnection()
products = db['products']
categories = db['categories']


# Registrar un producto
@products_api_bp.route('', methods=['POST'])
def addProduct():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            'message': 'Se requiere un objeto JSON'
        }), 400

    values, errors = validateProductData(data)

    if errors:
        return jsonify({
            'message': next(iter(errors.values()))
        }), 400

    # Validar que la categoría exista
    category = categories.find_one({
        '_id': values['category_id']
    })

    if not category:
        return jsonify({
            'message': 'La categoría no existe'
        }), 400

    # Evitar nombres duplicados
    existing = products.find_one({
        'name': {
            '$regex': '^' + re.escape(values['name']) + '$',
            '$options': 'i'
        }
    })

    if existing:
        return jsonify({
            'message': 'El producto ya existe'
        }), 409

    # Crear y registrar producto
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

        result = products.insert_one(
            product.toDBCollection()
        )
    except (InvalidOperation, ValueError):
        return jsonify({
            'message': 'El precio no puede almacenarse'
        }), 400

    return jsonify({
        'message': 'Producto registrado correctamente',
        'id': str(result.inserted_id)
    }), 201


# Consultar los productos
@products_api_bp.route('', methods=['GET'])
def getProducts():
    values, _, error = parseFilters(request.args)

    if error:
        return jsonify({
            'message': error
        }), 400

    query = buildProductQuery(values)

    category_names = {
        str(category['_id']): category['name']
        for category in categories.find({}, {'name': 1})
    }

    result = [
        buildProductView(product, category_names)
        for product in products.find(query).sort('name', 1)
    ]

    return jsonify(result), 200


# Actualizar un producto
@products_api_bp.route('/edit/<string:product_id>', methods=['PUT'])
def editProduct(product_id):
    object_id = parseObjectId(product_id)

    if object_id is None:
        return jsonify({
            'message': 'ID de producto inválido'
        }), 400

    # Verificar que el producto exista
    product = products.find_one({'_id': object_id})

    if not product:
        return jsonify({
            'message': 'Producto no encontrado'
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            'message': 'Se requiere un objeto JSON'
        }), 400

    values, errors = validateProductData(data)

    if errors:
        return jsonify({
            'message': next(iter(errors.values()))
        }), 400

    if values['stock'] != product.get('stock', 0):
        return jsonify({'message': 'Modifique las existencias desde Gestión de Inventario.'}), 400

    # Validar referencia de categoría
    category = categories.find_one({
        '_id': values['category_id']
    })

    if not category:
        return jsonify({
            'message': 'La categoría no existe'
        }), 400

    # Evitar nombres duplicados
    existing = products.find_one({
        'name': {
            '$regex': '^' + re.escape(values['name']) + '$',
            '$options': 'i'
        },
        '_id': {'$ne': object_id}
    })

    if existing:
        return jsonify({
            'message': 'Ya existe otro producto con ese nombre'
        }), 409

    # Actualizar el producto
    try:
        updated_product = Product(
            values['name'],
            values['description'],
            values['category_id'],
            values['price'],
            product.get('stock', 0),
            product.get('status', True),
            values['image_url'],
            values['min_stock']
        )

        products.update_one(
            {'_id': object_id},
            {'$set': {key: value for key, value in updated_product.toDBCollection().items() if key != 'stock'}}
        )
    except (InvalidOperation, ValueError):
        return jsonify({
            'message': 'El precio no puede almacenarse'
        }), 400

    return jsonify({
        'message': 'Producto actualizado correctamente'
    }), 200


# Eliminar físicamente un producto
@products_api_bp.route('/<string:product_id>', methods=['DELETE'])
def deleteProductApi(product_id):
    object_id = parseObjectId(product_id)

    if object_id is None:
        return jsonify({
            'message': 'ID de producto inválido'
        }), 400

    try:
        deleteProductSafely(db, object_id)

    except ProductDeletionError as error:
        return jsonify({
            'message': str(error)
        }), error.status_code

    except InvalidId:
        return jsonify({
            'message': 'ID de producto inválido'
        }), 400

    return jsonify({
        'message': 'Producto eliminado correctamente'
    }), 200
