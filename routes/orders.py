"""HU-11: pedidos operativos, independientes de la venta y del inventario."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from bson import ObjectId
from bson.decimal128 import Decimal128
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from pymongo.errors import PyMongoError

from database import dbConnection
from models.order import Order
from routes.product_helpers import decimalToText

orders_bp = Blueprint('orders', __name__, url_prefix='/orders')
db = dbConnection()
orders = db['orders']
products = db['products']
employees = db['employees']
customers = db['customers']
TRANSITIONS = {
    'PENDING': {'PREPARING', 'CANCELLED'},
    'PREPARING': {'READY', 'CANCELLED'},
    'READY': {'DELIVERED', 'CANCELLED'},
    'DELIVERED': set(),
    'CANCELLED': set(),
}
STATUS_LABELS = {'PENDING': 'Pendiente', 'PREPARING': 'En preparación',
                 'READY': 'Listo', 'DELIVERED': 'Entregado', 'CANCELLED': 'Cancelado'}


def parse_oid(text):
    return ObjectId(text) if isinstance(text, str) and ObjectId.is_valid(text) else None


def options():
    return {'products': list(products.find({'status': {'$ne': False}}).sort('name', 1)),
            'employees': list(employees.find({'status': {'$ne': False}}).sort('name', 1)),
            'customers': list(customers.find({'status': {'$ne': False}}).sort('name', 1))}


def build_order(data):
    employee_id = parse_oid(data.get('employee_id'))
    emp = employees.find_one({'_id': employee_id}) if employee_id else None
    if not emp or emp.get('status', True) is False:
        raise ValueError('Seleccione un empleado válido.')
    customer_id = parse_oid(data.get('customer_id')) if data.get('customer_id') else None
    if data.get('customer_id') and not customer_id:
        raise ValueError('Cliente inválido.')
    customer = customers.find_one({'_id': customer_id}) if customer_id else None
    if customer_id and (not customer or customer.get('status', True) is False):
        raise ValueError('El cliente seleccionado no existe.')

    product_ids = data.getlist('product_id')
    quantities = data.getlist('quantity')
    if not product_ids or len(product_ids) != len(quantities) or len(product_ids) > 50:
        raise ValueError('El pedido debe contener entre 1 y 50 productos.')
    seen = set()
    items = []
    total = Decimal('0.00')
    for identifier, raw_quantity in zip(product_ids, quantities):
        oid = parse_oid(identifier)
        if not oid or oid in seen:
            raise ValueError('Los productos deben ser válidos y no repetidos.')
        seen.add(oid)
        if not isinstance(raw_quantity, str) or not raw_quantity.isdecimal() or len(raw_quantity) > 7:
            raise ValueError('La cantidad debe ser un entero positivo.')
        quantity = int(raw_quantity)
        if not 1 <= quantity <= 1000000:
            raise ValueError('La cantidad debe estar entre 1 y 1000000.')
        product = products.find_one({'_id': oid})
        if not product or product.get('status', True) is False:
            raise ValueError('Uno de los productos no existe o está inactivo.')
        try:
            stored = product.get('price')
            unit_price = stored.to_decimal() if isinstance(stored, Decimal128) else Decimal(str(stored))
            if not unit_price.is_finite() or unit_price < 0 or unit_price.as_tuple().exponent < -2:
                raise ValueError
        except (ValueError, TypeError, InvalidOperation):
            raise ValueError('Un producto tiene un precio inválido.')
        subtotal = unit_price * quantity
        total += subtotal
        items.append({'product_id': oid, 'product_name': product['name'],
                      'quantity': quantity, 'unit_price': unit_price, 'subtotal': subtotal})
    notes = (data.get('notes') or '').strip()
    if len(notes) > 300:
        raise ValueError('Las notas no deben superar 300 caracteres.')
    return Order(employee_id, emp['name'], customer_id,
                 customer['name'] if customer else 'Consumidor final', items, total, notes)


@orders_bp.route('', methods=['GET'])
def index():
    status = request.args.get('status', '')
    query = {'status': status} if status in TRANSITIONS else {}
    documents = list(orders.find(query).sort('created_at', -1).limit(200))
    return render_template('orders.html', orders=documents, selected=status,
                           statuses=STATUS_LABELS, money=decimalToText)


@orders_bp.route('/new', methods=['GET', 'POST'])
def create():
    if request.method == 'POST':
        try:
            order = build_order(request.form)
        except ValueError as error:
            flash(str(error), 'error')
            return render_template('order_form.html', **options()), 400
        orders.insert_one(order.toDBCollection())
        flash('Pedido registrado. No se ha descontado inventario.', 'success')
        return redirect(url_for('orders.index'))
    return render_template('order_form.html', **options())


@orders_bp.route('/<order_id>', methods=['GET'])
def detail(order_id):
    oid = parse_oid(order_id)
    document = orders.find_one({'_id': oid}) if oid else None
    if not document:
        abort(404)
    return render_template('order_detail.html', order=document,
                           statuses=STATUS_LABELS, next_states=TRANSITIONS.get(document['status'], set()),
                           money=decimalToText)


@orders_bp.route('/<order_id>/status', methods=['POST'])
def update_status(order_id):
    oid = parse_oid(order_id)
    if not oid:
        abort(404)
    doc = orders.find_one({'_id': oid})
    if not doc:
        abort(404)
    current = doc.get('status')
    desired = request.form.get('status')
    if desired not in TRANSITIONS.get(current, set()):
        flash('Transición de estado no permitida.', 'error')
        return redirect(url_for('orders.detail', order_id=order_id))
    result = orders.update_one({'_id': oid, 'status': current},
                               {'$set': {'status': desired, 'updated_at': datetime.now(timezone.utc)}})
    if result.modified_count != 1:
        flash('El estado cambió en otra operación. Actualice la página.', 'error')
    else:
        flash('Estado actualizado.', 'success')
    return redirect(url_for('orders.detail', order_id=order_id))
