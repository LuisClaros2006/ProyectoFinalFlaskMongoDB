from flask import Blueprint, request, jsonify, render_template
from bson import ObjectId
from bson.errors import InvalidId
from bson.decimal128 import Decimal128
from decimal import Decimal, InvalidOperation
from pymongo.errors import PyMongoError
from pymongo.write_concern import WriteConcern
from datetime import timezone

from database import dbConnection
from models.sale import Sale
from routes.product_helpers import decimalToText


sales_bp = Blueprint(
    'sales',
    __name__,
    url_prefix='/sales'
)

db = dbConnection()

sales = db['sales']
products = db['products']
customers = db['customers']
employees = db['employees']


# Error controlado para las validaciones
class SaleValidationError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code

# Convertir identificadores de MongoDB
def parseObjectId(value, field_name):
    if not isinstance(value, str):
        raise SaleValidationError(
            f'{field_name} debe ser un identificador válido'
        )

    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise SaleValidationError(
            f'{field_name} es inválido'
        )

# Validar la solicitud antes de abrir la transacción
def validateSale(data):
    if not isinstance(data, dict):
        raise SaleValidationError(
            'Se requiere un objeto JSON'
        )

    employee_id = parseObjectId(
        data.get('employee_id'),
        'El ID de empleado'
    )

    customer_value = data.get('customer_id')

    if customer_value is None or customer_value == '':
        customer_id = None
    else:
        customer_id = parseObjectId(
            customer_value,
            'El ID de cliente'
        )

    items = data.get('items')

    if not isinstance(items, list) or len(items) == 0:
        raise SaleValidationError(
            'La venta debe contener al menos un producto'
        )

    if len(items) > 50:
        raise SaleValidationError(
            'La venta admite máximo 50 productos distintos'
        )

    validated_items = []
    seen_products = set()

    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise SaleValidationError(
                f'El producto {index} debe ser un objeto JSON'
            )

        product_id = parseObjectId(
            item.get('product_id'),
            f'El ID del producto {index}'
        )

        quantity = item.get('quantity')

        if type(quantity) is not int or quantity <= 0:
            raise SaleValidationError(
                f'La cantidad del producto {index} '
                'debe ser un entero positivo'
            )

        if product_id in seen_products:
            raise SaleValidationError(
                'No se puede repetir un producto en la venta'
            )

        seen_products.add(product_id)

        validated_items.append({
            'product_id': product_id,
            'quantity': quantity
        })

    return employee_id, customer_id, validated_items

# Registrar venta
@sales_bp.route('', methods=['POST'])
def addSale():
    data = request.get_json(silent=True)

    try:
        employee_id, customer_id, items = validateSale(data)

    except SaleValidationError as error:
        return jsonify({
            'message': str(error)
        }), error.status_code

    try:
        # Utilizar el mismo cliente MongoDB que las colecciones
        with db.client.start_session() as session:

            with session.start_transaction(
                write_concern=WriteConcern('majority')
            ):

                # Verificar empleado activo
                employee = employees.find_one(
                    {
                        '_id': employee_id,
                        'status': True
                    },
                    session=session
                )

                if not employee:
                    raise SaleValidationError(
                        'El empleado no existe o está inactivo'
                    )

                # Conservar el nombre histórico del empleado
                employee_name = employee['name']

                # Verificar cliente, si fue seleccionado
                customer_name = 'Consumidor final'

                if customer_id is not None:
                    customer = customers.find_one(
                        {
                            '_id': customer_id,
                            'status': True
                        },
                        session=session
                    )

                    if not customer:
                        raise SaleValidationError(
                            'El cliente no existe o está inactivo'
                        )

                    # Conservar el nombre histórico del cliente
                    customer_name = customer['name']

                sale_items = []
                total = Decimal('0.00')

                # Procesar productos
                for item in items:
                    product_id = item['product_id']
                    quantity = item['quantity']

                    product = products.find_one(
                        {
                            '_id': product_id,
                            'status': True
                        },
                        session=session
                    )

                    if not product:
                        raise SaleValidationError(
                            'Uno de los productos no existe '
                            'o está inactivo'
                        )

                    # Obtener precio almacenado en MongoDB
                    stored_price = product.get('price')

                    try:
                        if isinstance(stored_price, Decimal128):
                            unit_price = stored_price.to_decimal()
                        else:
                            unit_price = Decimal(str(stored_price))

                        if (
                            not unit_price.is_finite()
                            or unit_price < 0
                        ):
                            raise InvalidOperation

                        if unit_price.as_tuple().exponent < -2:
                            raise InvalidOperation

                    except (InvalidOperation, ValueError, TypeError):
                        raise SaleValidationError(
                            'El producto tiene un precio inválido'
                        )

                    subtotal = unit_price * quantity

                    # Descuento condicionado por stock disponible
                    result = products.update_one(
                        {
                            '_id': product_id,
                            'status': True,
                            'stock': {'$gte': quantity}
                        },
                        {
                            '$inc': {'stock': -quantity}
                        },
                        session=session
                    )

                    if result.matched_count != 1:
                        raise SaleValidationError(
                            'Stock insuficiente para '
                            f'{product["name"]}'
                        )

                    sale_items.append({
                        'product_id': product_id,
                        'product_name': product['name'],
                        'quantity': quantity,
                        'unit_price': unit_price,
                        'subtotal': subtotal
                    })

                    total += subtotal

                # Construir la venta
                sale = Sale(
                    employee_id=employee_id,
                    customer_id=customer_id,
                    items=sale_items,
                    total=total,
                    employee_name=employee_name,
                    customer_name=customer_name
                )

                # Registrar dentro de la misma transacción
                result = sales.insert_one(
                    sale.toDBCollection(),
                    session=session
                )

                sale_id = str(result.inserted_id)

            # Aquí terminó la transacción correctamente

        return jsonify({
            'message': 'Venta registrada correctamente',
            'id': sale_id,
            'total': format(total, '.2f')
        }), 201

    except SaleValidationError as error:
        return jsonify({
            'message': str(error)
        }), error.status_code

    except PyMongoError as error:
        # No reintentar automáticamente desde el navegador
        if error.has_error_label('UnknownTransactionCommitResult'):
            return jsonify({
                'message': (
                    'No se pudo confirmar el resultado de la venta. '
                    'Verifica los registros antes de volver a intentar.'
                )
            }), 503

        if error.has_error_label('TransientTransactionError'):
            return jsonify({
                'message': (
                    'Otra operación modificó los datos durante '
                    'la venta. Comprueba el stock e inténtalo '
                    'nuevamente.'
                )
            }), 409

        return jsonify({
            'message': (
                'Error de MongoDB al registrar la venta. '
                'Verifica el estado de la base de datos.'
            )
        }), 503

# Consultar el historial de ventas
@sales_bp.route('', methods=['GET'])
def getSales():
    result = []

    # Mostrar primero las ventas más recientes
    sale_documents = sales.find().sort([
        ('date', -1),
        ('_id', -1)
    ])

    for sale in sale_documents:

        # Recuperar el nombre histórico del empleado
        employee_name = sale.get('employee_name')

        if not employee_name:
            employee = employees.find_one({
                '_id': sale.get('employee_id')
            })

            employee_name = (
                employee['name']
                if employee
                else 'Empleado no disponible'
            )

        # Consultar cliente opcional
        customer_id = sale.get('customer_id')
        customer_name = sale.get('customer_name')

        if not customer_name:
            if customer_id is None:
                customer_name = 'Consumidor final'
            else:
                customer = customers.find_one({
                    '_id': customer_id
                })

                customer_name = (
                    customer['name']
                    if customer
                    else 'Cliente no disponible'
                )

        # Preparar detalle de productos
        sale_items = []

        for item in sale.get('items', []):
            sale_items.append({
                'product_id': str(item['product_id']),
                'product_name': item['product_name'],
                'quantity': item['quantity'],
                'unit_price': decimalToText(
                    item.get('unit_price')
                ),
                'subtotal': decimalToText(
                    item.get('subtotal')
                )
            })

        # Convertir fecha de MongoDB a formato ISO
        sale_date = sale['date']

        if sale_date.tzinfo is None:
            sale_date = sale_date.replace(
                tzinfo=timezone.utc
            )

        # Construir respuesta JSON
        result.append({
            '_id': str(sale['_id']),
            'employee_id': str(sale['employee_id']),
            'employee_name': employee_name,
            'customer_id': (
                str(customer_id)
                if customer_id is not None
                else None
            ),
            'customer_name': customer_name,
            'items': sale_items,
            'total': decimalToText(sale.get('total')),
            'date': sale_date.isoformat(),
            'status': sale.get('status', 'COMPLETED')
        })

    return jsonify(result), 200

# Cancelar una venta y restaurar existencias
@sales_bp.route('/cancel/<string:sale_id>', methods=['PUT'])
def cancelSale(sale_id):

    try:
        object_id = ObjectId(sale_id)
    except (InvalidId, TypeError):
        return jsonify({
            'message': 'ID de venta inválido'
        }), 400

    try:
        with db.client.start_session() as session:

            with session.start_transaction(
                write_concern=WriteConcern('majority')
            ):

                # Buscar la venta
                sale = sales.find_one(
                    {'_id': object_id},
                    session=session
                )

                if not sale:
                    raise SaleValidationError(
                        'Venta no encontrada',
                        404
                    )

                if sale.get('status') != 'COMPLETED':
                    raise SaleValidationError(
                        'La venta ya está cancelada '
                        'o no puede cancelarse',
                        400
                    )

                # Cambiar estado solo si sigue completada
                result = sales.update_one(
                    {
                        '_id': object_id,
                        'status': 'COMPLETED'
                    },
                    {
                        '$set': {
                            'status': 'CANCELLED'
                        }
                    },
                    session=session
                )

                if result.modified_count != 1:
                    raise SaleValidationError(
                        'La venta ya fue modificada '
                        'por otra operación',
                        409
                    )

                # Restaurar cada producto vendido
                for item in sale.get('items', []):
                    product_id = item['product_id']
                    quantity = item['quantity']

                    if type(quantity) is not int or quantity <= 0:
                        raise SaleValidationError(
                            'La venta contiene una cantidad inválida',
                            409
                        )

                    result = products.update_one(
                        {
                            '_id': product_id
                        },
                        {
                            '$inc': {
                                'stock': quantity
                            }
                        },
                        session=session
                    )

                    if result.matched_count != 1:
                        raise SaleValidationError(
                            'No se encontró uno de los productos de la '
                            'venta. La venta no se canceló y el stock no '
                            'fue modificado.',
                            409
                        )

                # Si todo termina correctamente,
                # la transacción confirma ambos cambios

        return jsonify({
            'message': 'Venta cancelada y stock restaurado correctamente'
        }), 200

    except SaleValidationError as error:
        return jsonify({
            'message': str(error)
        }), error.status_code

    except PyMongoError as error:
        if error.has_error_label('UnknownTransactionCommitResult'):
            return jsonify({
                'message': (
                    'No se pudo confirmar el resultado de la '
                    'cancelación. Consulta el estado de la venta '
                    'y el stock antes de volver a intentar.'
                )
            }), 503

        if error.has_error_label('TransientTransactionError'):
            return jsonify({
                'message': (
                    'La venta está siendo modificada. '
                    'Actualiza el historial antes de intentar '
                    'cancelarla nuevamente.'
                )
            }), 409

        return jsonify({
            'message': (
                'Error de MongoDB al cancelar la venta. '
                'Verifica su estado antes de reintentar.'
            )
        }), 503

# Mostrar la interfaz de ventas
@sales_bp.route('/view', methods=['GET'])
def salesView():
    return render_template('sales.html')