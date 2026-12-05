from bson import ObjectId
from flask import Blueprint, flash, redirect, render_template, request, url_for
from pymongo.errors import PyMongoError
from pymongo.write_concern import WriteConcern

from database import dbConnection
from models.inventory_movement import InventoryMovement

inventory_bp = Blueprint('inventory', __name__, url_prefix='/inventory')
db = dbConnection()
products = db['products']
movements = db['inventory_movements']


class InventoryError(Exception):
    pass


def validate_movement(data):
    errors = {}
    product_id = data.get('product_id', '')
    oid = ObjectId(product_id) if ObjectId.is_valid(product_id) else None
    if oid is None:
        errors['product_id'] = 'Seleccione un producto válido.'
    kind = data.get('movement_type', '')
    if kind not in ('RESTOCK', 'ADJUSTMENT_IN', 'ADJUSTMENT_OUT'):
        errors['movement_type'] = 'Seleccione un tipo de movimiento válido.'
    raw = str(data.get('quantity', '')).strip()
    quantity = int(raw) if raw.isdecimal() else None
    if quantity is None or quantity <= 0 or quantity > 1000000:
        errors['quantity'] = 'La cantidad debe ser un entero entre 1 y 1000000.'
    reason = (data.get('reason') or '').strip()
    if not 3 <= len(reason) <= 250:
        errors['reason'] = 'El motivo debe tener entre 3 y 250 caracteres.'
    return {'product_id': oid, 'movement_type': kind,
            'quantity': quantity, 'reason': reason}, errors


def register_movement(data):
    values, errors = validate_movement(data)
    if errors:
        raise InventoryError(' '.join(errors.values()))
    oid = values['product_id']
    quantity = values['quantity']
    kind = values['movement_type']
    delta = -quantity if kind == 'ADJUSTMENT_OUT' else quantity

    # El descuento y la bitácora se confirman o revierten juntos.
    with db.client.start_session() as session:
        with session.start_transaction(write_concern=WriteConcern('majority')):
            product = products.find_one({'_id': oid}, session=session)
            if not product:
                raise InventoryError('El producto no existe.')
            old_stock = product.get('stock', 0)
            if not isinstance(old_stock, int) or old_stock < 0:
                raise InventoryError('El producto tiene un stock inválido.')
            new_stock = old_stock + delta
            if new_stock < 0:
                raise InventoryError('Stock insuficiente para el ajuste de salida.')
            query = {'_id': oid, 'stock': old_stock}
            if delta < 0:
                query['stock'] = {'$gte': quantity, '$eq': old_stock}
            updated = products.update_one(query, {'$inc': {'stock': delta}},
                                          session=session)
            if updated.matched_count != 1:
                raise InventoryError('El stock cambió durante la operación; vuelva a intentarlo.')
            movement = InventoryMovement(oid, product.get('name', ''), kind,
                                         quantity, old_stock, new_stock,
                                         values['reason'])
            movements.insert_one(movement.toDBCollection(), session=session)


@inventory_bp.route('', methods=['GET'])
def inventory_view():
    product_docs = list(products.find({}, {'name': 1, 'stock': 1}).sort('name', 1))
    history = list(movements.find({}).sort('date', -1).limit(100))
    return render_template('inventory.html', products=product_docs, history=history)


@inventory_bp.route('/movements', methods=['POST'])
def add_movement():
    try:
        register_movement(request.form)
    except InventoryError as error:
        flash(str(error), 'error')
    except PyMongoError as error:
        if error.has_error_label('UnknownTransactionCommitResult'):
            flash('No se pudo confirmar el resultado. Revise el stock y el historial antes de reintentar.', 'warning')
        elif error.has_error_label('TransientTransactionError'):
            flash('Conflicto concurrente: compruebe el stock y vuelva a intentar.', 'error')
        else:
            flash('Error de base de datos. Verifique el movimiento antes de reintentar.', 'error')
    else:
        flash('Movimiento registrado y stock actualizado correctamente.', 'success')
    return redirect(url_for('inventory.inventory_view'))
