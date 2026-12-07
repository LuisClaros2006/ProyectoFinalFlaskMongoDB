from flask import Blueprint, request, jsonify, render_template
from database import dbConnection
from models.employee import Employee
import re
from bson import ObjectId
from bson.errors import InvalidId


employees_bp = Blueprint(
    'employees',
    __name__,
    url_prefix='/employees'
)

db = dbConnection()
employees = db['employees']
sales = db['sales']
employee_schedules = db['employee_schedules']


# Validar los datos del empleado
def validateEmployee(data):
    if not isinstance(data, dict):
        return None, 'Se requiere un objeto JSON'

    name = data.get('name', '')
    position = data.get('position', '')
    phone = data.get('phone', '')
    email = data.get('email', '')

    # Validar nombre
    if not isinstance(name, str) or not name.strip():
        return None, 'El nombre es obligatorio'

    # Validar cargo
    if not isinstance(position, str) or not position.strip():
        return None, 'El cargo es obligatorio'

    # Validar teléfono
    if not isinstance(phone, str):
        return None, 'El teléfono debe ser texto'

    # Validar correo
    if not isinstance(email, str):
        return None, 'El correo debe ser texto'

    name = name.strip()
    position = position.strip()
    phone = phone.strip()
    email = email.strip()

    # Validar longitudes
    if len(name) > 100:
        return None, 'El nombre supera los 100 caracteres'

    if len(position) > 60:
        return None, 'El cargo supera los 60 caracteres'

    if len(phone) > 30:
        return None, 'El teléfono es demasiado largo'

    if len(email) > 150:
        return None, 'El correo es demasiado largo'

    # Validar formato de correo, si fue proporcionado
    if email and not re.fullmatch(
        r'[^@\s]+@[^@\s]+\.[^@\s]+',
        email
    ):
        return None, 'El correo electrónico no es válido'

    return {
        'name': name,
        'position': position,
        'phone': phone,
        'email': email
    }, None

# Registrar un empleado
@employees_bp.route('', methods=['POST'])
def addEmployee():
    data = request.get_json(silent=True)

    employee_data, error = validateEmployee(data)

    if error:
        return jsonify({
            'message': error
        }), 400

    employee = Employee(
        employee_data['name'],
        employee_data['position'],
        employee_data['phone'],
        employee_data['email']
    )

    result = employees.insert_one(
        employee.toDBCollection()
    )

    return jsonify({
        'message': 'Empleado registrado correctamente',
        'id': str(result.inserted_id)
    }), 201

# Consultar empleados
@employees_bp.route('', methods=['GET'])
def getEmployees():
    result = []

    for employee in employees.find():
        result.append({
            '_id': str(employee['_id']),
            'name': employee['name'],
            'position': employee['position'],
            'phone': employee.get('phone', ''),
            'email': employee.get('email', ''),
            'status': employee.get('status', True)
        })

    return jsonify(result), 200

# Actualizar un empleado
@employees_bp.route('/edit/<string:employee_id>', methods=['PUT'])
def editEmployee(employee_id):
    try:
        object_id = ObjectId(employee_id)
    except (InvalidId, TypeError):
        return jsonify({
            'message': 'ID de empleado inválido'
        }), 400

    # Verificar que el empleado exista
    employee = employees.find_one({'_id': object_id})

    if not employee:
        return jsonify({
            'message': 'Empleado no encontrado'
        }), 404

    # Obtener y validar los nuevos datos
    data = request.get_json(silent=True)

    employee_data, error = validateEmployee(data)

    if error:
        return jsonify({
            'message': error
        }), 400

    # Construir el empleado actualizado
    updated_employee = Employee(
        employee_data['name'],
        employee_data['position'],
        employee_data['phone'],
        employee_data['email'],
        employee.get('status', True)
    )

    # Actualizar los datos en MongoDB
    employees.update_one(
        {'_id': object_id},
        {'$set': updated_employee.toDBCollection()}
    )

    return jsonify({
        'message': 'Empleado actualizado correctamente'
    }), 200

# Eliminar físicamente un empleado
@employees_bp.route('/delete/<string:employee_id>', methods=['DELETE'])
def deleteEmployee(employee_id):
    try:
        object_id = ObjectId(employee_id)
    except (InvalidId, TypeError):
        return jsonify({
            'message': 'ID de empleado inválido'
        }), 400

    # Buscar el empleado
    employee = employees.find_one({'_id': object_id})

    if not employee:
        return jsonify({
            'message': 'Empleado no encontrado'
        }), 404

    # Verificar que las ventas históricas conserven el nombre
    missing_history = sales.count_documents({
        'employee_id': object_id,
        '$or': [
            {'employee_name': {'$exists': False}},
            {'employee_name': None},
            {'employee_name': ''}
        ]
    })

    if missing_history > 0:
        return jsonify({
            'message': (
                'No se puede eliminar el empleado: '
                f'{missing_history} venta(s) histórica(s) todavía no '
                'guardan su nombre. Ejecute la migración de nombres '
                'históricos antes de borrar empleados.'
            )
        }), 409

    # No dejar horarios huérfanos al eliminar un empleado.
    if employee_schedules.count_documents({'employee_id': object_id}) > 0:
        return jsonify({
            'message': 'No se puede eliminar el empleado: primero elimine sus horarios en HU-10.'
        }), 409

    # Eliminación física del documento
    result = employees.delete_one({'_id': object_id})

    if result.deleted_count != 1:
        return jsonify({
            'message': 'El empleado no pudo eliminarse'
        }), 409

    return jsonify({
        'message': 'Empleado eliminado correctamente'
    }), 200

# Mostrar la interfaz de empleados
@employees_bp.route('/view', methods=['GET'])
def employeesView():
    return render_template('employees.html')