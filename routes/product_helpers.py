import re
from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse

from bson import ObjectId
from bson.decimal128 import Decimal128
from bson.errors import InvalidId
from pymongo.errors import PyMongoError
from pymongo.write_concern import WriteConcern


MAX_NAME_LENGTH = 100
MAX_DESCRIPTION_LENGTH = 500
MAX_IMAGE_URL_LENGTH = 500


# Error controlado para las validaciones de productos
class ProductDeletionError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


# Convertir un precio almacenado a texto con dos decimales
def decimalToText(value):
    if value is None:
        return '0.00'

    try:
        if isinstance(value, Decimal128):
            amount = value.to_decimal()
        elif isinstance(value, Decimal):
            amount = value
        elif isinstance(value, bool):
            return '0.00'
        else:
            amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return '0.00'

    if not amount.is_finite():
        return '0.00'

    try:
        return format(amount.quantize(Decimal('0.01')), '.2f')
    except InvalidOperation:
        return '0.00'


# Convertir identificadores de MongoDB
def parseObjectId(value):
    if isinstance(value, ObjectId):
        return value

    if not isinstance(value, str) or not value.strip():
        return None

    try:
        return ObjectId(value.strip())
    except (InvalidId, TypeError):
        return None


# Validar un precio manteniendo la precisión decimal
def parsePrice(value):
    if value is None or isinstance(value, bool):
        return None, 'El precio es obligatorio'

    if isinstance(value, str):
        value = value.strip()

        if not value:
            return None, 'El precio es obligatorio'

    try:
        price = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None, 'El precio debe ser numérico'

    if not price.is_finite() or price < 0:
        return None, 'El precio debe ser válido y no negativo'

    if price.as_tuple().exponent < -2:
        return None, 'El precio admite máximo 2 decimales'

    return price, None


# Validar el stock como entero no negativo
def parseStock(value):
    if isinstance(value, bool):
        return None, 'El stock debe ser un entero no negativo'

    if isinstance(value, int):
        stock = value
    elif isinstance(value, str) and re.fullmatch(r'[0-9]+', value.strip()):
        stock = int(value.strip())
    else:
        return None, 'El stock debe ser un entero no negativo'

    if stock < 0:
        return None, 'El stock debe ser un entero no negativo'

    return stock, None


# Validar la URL de la imagen
def parseImageUrl(value):
    if value is None:
        return '', None

    if not isinstance(value, str):
        return None, 'La URL de la imagen debe ser texto'

    value = value.strip()

    if not value:
        return '', None

    if len(value) > MAX_IMAGE_URL_LENGTH:
        return None, 'La URL de la imagen supera los 500 caracteres'

    if any(character.isspace() for character in value):
        return None, 'La URL de la imagen no admite espacios'

    parsed = urlparse(value)

    if parsed.scheme not in ('http', 'https') or not parsed.netloc:
        return None, (
            'La URL de la imagen debe iniciar con http:// o https://'
        )

    return value, None


# Validar todos los campos de un producto
def validateProductData(data):
    if not isinstance(data, dict):
        data = {}

    values = {}
    errors = {}

    name = data.get('name')

    if not isinstance(name, str) or not name.strip():
        errors['name'] = 'El nombre es obligatorio'
    else:
        name = name.strip()

        if len(name) > MAX_NAME_LENGTH:
            errors['name'] = 'El nombre supera los 100 caracteres'
        else:
            values['name'] = name

    description = data.get('description', '')

    if description is None:
        description = ''

    if not isinstance(description, str):
        errors['description'] = 'La descripción debe ser texto'
    else:
        description = description.strip()

        if len(description) > MAX_DESCRIPTION_LENGTH:
            errors['description'] = (
                'La descripción supera los 500 caracteres'
            )
        else:
            values['description'] = description

    category_id = parseObjectId(data.get('category_id'))

    if category_id is None:
        errors['category_id'] = 'Seleccione una categoría válida'
    else:
        values['category_id'] = category_id

    price, price_error = parsePrice(data.get('price'))

    if price_error:
        errors['price'] = price_error
    else:
        values['price'] = price

    stock, stock_error = parseStock(data.get('stock'))

    if stock_error:
        errors['stock'] = stock_error
    else:
        values['stock'] = stock

    min_stock, minimum_error = parseStock(data.get('min_stock', 5))
    if minimum_error or min_stock > 1000000:
        errors['min_stock'] = 'El stock mínimo debe ser un entero entre 0 y 1000000'
    else:
        values['min_stock'] = min_stock

    image_url, image_error = parseImageUrl(data.get('image_url'))

    if image_error:
        errors['image_url'] = image_error
    else:
        values['image_url'] = image_url

    return values, errors


# Leer los filtros del listado de productos
def parseFilters(args):
    state = {
        'category': (args.get('category') or '').strip(),
        'q': (args.get('q') or '').strip(),
        'min_price': (args.get('min_price') or '').strip(),
        'max_price': (args.get('max_price') or '').strip()
    }

    values = {
        'category_id': None,
        'q': state['q'][:MAX_NAME_LENGTH],
        'min_price': None,
        'max_price': None
    }

    error = None

    if state['category']:
        values['category_id'] = parseObjectId(state['category'])

        if values['category_id'] is None:
            error = 'La categoría seleccionada no es válida'

    if state['min_price']:
        min_price, min_error = parsePrice(state['min_price'])

        if min_error:
            error = 'El precio mínimo no es válido'
        else:
            values['min_price'] = min_price

    if state['max_price']:
        max_price, max_error = parsePrice(state['max_price'])

        if max_error:
            error = 'El precio máximo no es válido'
        else:
            values['max_price'] = max_price

    if (
        values['min_price'] is not None
        and values['max_price'] is not None
        and values['min_price'] > values['max_price']
    ):
        error = (
            'El precio mínimo no puede ser mayor que el precio máximo'
        )
        values['min_price'] = None
        values['max_price'] = None

    return values, state, error


# Construir la consulta MongoDB de los filtros combinados
def buildProductQuery(values):
    query = {}

    if values.get('category_id') is not None:
        query['category_id'] = values['category_id']

    if values.get('q'):
        query['name'] = {
            '$regex': re.escape(values['q']),
            '$options': 'i'
        }

    price_query = {}

    if values.get('min_price') is not None:
        price_query['$gte'] = Decimal128(values['min_price'])

    if values.get('max_price') is not None:
        price_query['$lte'] = Decimal128(values['max_price'])

    if price_query:
        query['price'] = price_query

    return query


# Preparar un producto para las plantillas y la API
def buildProductView(document, category_names=None):
    category_names = category_names or {}
    category_key = str(document.get('category_id'))

    return {
        '_id': str(document['_id']),
        'name': document.get('name', ''),
        'description': document.get('description', ''),
        'category_id': category_key,
        'category_name': category_names.get(
            category_key,
            'Sin categoría'
        ),
        'price': decimalToText(document.get('price')),
        'stock': document.get('stock', 0),
        'min_stock': document.get('min_stock', 5),
        'status': document.get('status', True),
        'image_url': (document.get('image_url') or '').strip()
    }


# Contar ventas completadas que todavía pueden restaurar stock
def countCompletedSalesForProduct(sales, product_id, session=None):
    return sales.count_documents(
        {
            'status': 'COMPLETED',
            'items.product_id': product_id
        },
        session=session
    )


# Eliminar físicamente un producto sin romper el inventario
def deleteProductSafely(db, product_id):
    products = db['products']
    sales = db['sales']

    try:
        with db.client.start_session() as session:

            with session.start_transaction(
                write_concern=WriteConcern('majority')
            ):

                product = products.find_one(
                    {'_id': product_id},
                    session=session
                )

                if not product:
                    raise ProductDeletionError(
                        'Producto no encontrado',
                        404
                    )

                pending_sales = countCompletedSalesForProduct(
                    sales,
                    product_id,
                    session
                )

                if pending_sales > 0:
                    raise ProductDeletionError(
                        'No se puede eliminar el producto: pertenece a '
                        f'{pending_sales} venta(s) completada(s) que '
                        'todavía pueden cancelarse y restaurar stock. '
                        'Cancele esas ventas antes de borrar el producto.',
                        409
                    )

                result = products.delete_one(
                    {'_id': product_id},
                    session=session
                )

                if result.deleted_count != 1:
                    raise ProductDeletionError(
                        'El producto no pudo eliminarse',
                        409
                    )

    except PyMongoError:
        raise ProductDeletionError(
            'Error de MongoDB al eliminar el producto. '
            'Verifique su estado antes de reintentar.',
            503
        )

    return True
