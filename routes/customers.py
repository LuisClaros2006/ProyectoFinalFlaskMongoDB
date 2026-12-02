from flask import Blueprint, request, jsonify, render_template
from database import dbConnection
from models.customer import Customer
import re
from bson import ObjectId
from bson.errors import InvalidId

customers_bp = Blueprint(
    'customers',
    __name__,
    url_prefix='/customers'
)

db = dbConnection()
customers = db['customers']
sales = db['sales']


# Validar los datos de un cliente
def validateCustomer(data):
    if not isinstance(data, dict):
        return None, 'Se requiere un objeto JSON'

    name = data.get('name', '')
    phone = data.get('phone', '')
    email = data.get('email', '')

    if not isinstance(name, str) or not name.strip():
        return None, 'El nombre es obligatorio'

    if not isinstance(phone, str):
        return None, 'El teléfono debe ser texto'

    if not isinstance(email, str):
        return None, 'El correo debe ser texto'

    name = name.strip()
    phone = phone.strip()
    email = email.strip()

    if len(name) > 100:
        return None, 'El nombre supera los 100 caracteres'

    if len(phone) > 30:
        return None, 'El teléfono es demasiado largo'

    if len(email) > 150:
        return None, 'El correo es demasiado largo'

    if email and not re.fullmatch(
        r'[^@\s]+@[^@\s]+\.[^@\s]+', email
    ):
        return None, 'El correo electrónico no es válido'

    return {
        'name': name,
        'phone': phone,
        'email': email
    }, None

# Registrar un cliente
@customers_bp.route('', methods=['POST'])
def addCustomer():
    data = request.get_json(silent=True)

    customer_data, error = validateCustomer(data)

    if error:
        return jsonify({
            'message': error
        }), 400

    customer = Customer(
        customer_data['name'],
        customer_data['phone'],
        customer_data['email']
    )

    result = customers.insert_one(
        customer.toDBCollection()
    )

    return jsonify({
        'message': 'Cliente registrado correctamente',
        'id': str(result.inserted_id)
    }), 201

# Consultar clientes
@customers_bp.route('', methods=['GET'])
def getCustomers():
    result = []

    for customer in customers.find():
        result.append({
            '_id': str(customer['_id']),
            'name': customer['name'],
            'phone': customer.get('phone', ''),
            'email': customer.get('email', ''),
            'status': customer.get('status', True)
        })

    return jsonify(result), 200

# Actualizar un cliente
@customers_bp.route('/edit/<string:customer_id>', methods=['PUT'])
def editCustomer(customer_id):
    try:
        object_id = ObjectId(customer_id)
    except (InvalidId, TypeError):
        return jsonify({
            'message': 'ID de cliente inválido'
        }), 400

    # Verificar que el cliente exista
    customer = customers.find_one({'_id': object_id})

    if not customer:
        return jsonify({
            'message': 'Cliente no encontrado'
        }), 404

    # Obtener y validar datos
    data = request.get_json(silent=True)

    customer_data, error = validateCustomer(data)

    if error:
        return jsonify({
            'message': error
        }), 400

    # Construir el cliente actualizado
    updated_customer = Customer(
        customer_data['name'],
        customer_data['phone'],
        customer_data['email'],
        customer.get('status', True)
    )

    # Actualizar en MongoDB
    customers.update_one(
        {'_id': object_id},
        {'$set': updated_customer.toDBCollection()}
    )

    return jsonify({
        'message': 'Cliente actualizado correctamente'
    }), 200

# Eliminar físicamente un cliente
@customers_bp.route('/delete/<string:customer_id>', methods=['DELETE'])
def deleteCustomer(customer_id):
    try:
        object_id = ObjectId(customer_id)
    except (InvalidId, TypeError):
        return jsonify({
            'message': 'ID de cliente inválido'
        }), 400

    # Buscar el cliente
    customer = customers.find_one({'_id': object_id})

    if not customer:
        return jsonify({
            'message': 'Cliente no encontrado'
        }), 404

    # Verificar que las ventas históricas conserven el nombre
    missing_history = sales.count_documents({
        'customer_id': object_id,
        '$or': [
            {'customer_name': {'$exists': False}},
            {'customer_name': None},
            {'customer_name': ''}
        ]
    })

    if missing_history > 0:
        return jsonify({
            'message': (
                'No se puede eliminar el cliente: '
                f'{missing_history} venta(s) histórica(s) todavía no '
                'guardan su nombre. Ejecute la migración de nombres '
                'históricos antes de borrar clientes.'
            )
        }), 409

    # Eliminación física del documento
    result = customers.delete_one({'_id': object_id})

    if result.deleted_count != 1:
        return jsonify({
            'message': 'El cliente no pudo eliminarse'
        }), 409

    return jsonify({
        'message': 'Cliente eliminado correctamente'
    }), 200

# Mostrar la interfaz de clientes
@customers_bp.route('/view', methods=['GET'])
def customersView():
    return render_template('customers.html')