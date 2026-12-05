import re

from bson import ObjectId
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from pymongo.errors import PyMongoError

from database import dbConnection
from models.supplier import Supplier

suppliers_bp = Blueprint('suppliers', __name__, url_prefix='/suppliers')
db = dbConnection()
suppliers = db['suppliers']


def parse_id(value):
    return ObjectId(value) if ObjectId.is_valid(value) else None


def validate_supplier(data):
    values = {field: (data.get(field) or '').strip() for field in
              ('name', 'phone', 'email', 'address')}
    errors = {}
    if not 2 <= len(values['name']) <= 100:
        errors['name'] = 'El nombre debe contener entre 2 y 100 caracteres.'
    if len(values['phone']) > 30:
        errors['phone'] = 'El teléfono supera los 30 caracteres.'
    if len(values['email']) > 120 or (values['email'] and not re.fullmatch(
            r'[^\s@]+@[^\s@]+\.[^\s@]+', values['email'])):
        errors['email'] = 'Ingrese un correo válido de hasta 120 caracteres.'
    if len(values['address']) > 200:
        errors['address'] = 'La dirección supera los 200 caracteres.'
    return values, errors


def duplicate_name(name, excluded=None):
    query = {'name': {'$regex': '^' + re.escape(name) + '$', '$options': 'i'}}
    if excluded is not None:
        query['_id'] = {'$ne': excluded}
    return suppliers.find_one(query) is not None


@suppliers_bp.route('', methods=['GET'])
def list_suppliers():
    search = request.args.get('q', '').strip()
    query = {'name': {'$regex': re.escape(search), '$options': 'i'}} if search else {}
    docs = list(suppliers.find(query).sort('name', 1))
    return render_template('suppliers.html', suppliers=docs, search=search)


@suppliers_bp.route('/new', methods=['GET', 'POST'])
def create_supplier():
    if request.method == 'GET':
        return render_template('supplier_form.html', title='Registrar proveedor',
                               values={}, errors={}, action=url_for('suppliers.create_supplier'))
    values, errors = validate_supplier(request.form)
    if not errors and duplicate_name(values['name']):
        errors['name'] = 'Ya existe un proveedor con ese nombre.'
    if errors:
        return render_template('supplier_form.html', title='Registrar proveedor',
                               values=values, errors=errors,
                               action=url_for('suppliers.create_supplier')), 400
    try:
        suppliers.insert_one(Supplier(**values).toDBCollection())
    except PyMongoError:
        flash('No fue posible registrar el proveedor.', 'error')
        return redirect(url_for('suppliers.list_suppliers'))
    flash('Proveedor registrado correctamente.', 'success')
    return redirect(url_for('suppliers.list_suppliers'))


@suppliers_bp.route('/<supplier_id>/edit', methods=['GET', 'POST'])
def edit_supplier(supplier_id):
    oid = parse_id(supplier_id)
    if oid is None:
        abort(404)
    original = suppliers.find_one({'_id': oid})
    if not original:
        abort(404)
    action = url_for('suppliers.edit_supplier', supplier_id=supplier_id)
    if request.method == 'GET':
        return render_template('supplier_form.html', title='Editar proveedor',
                               values=original, errors={}, action=action)
    values, errors = validate_supplier(request.form)
    if not errors and duplicate_name(values['name'], oid):
        errors['name'] = 'Ya existe otro proveedor con ese nombre.'
    if errors:
        return render_template('supplier_form.html', title='Editar proveedor',
                               values=values, errors=errors, action=action), 400
    try:
        suppliers.update_one({'_id': oid}, {'$set': Supplier(**values).toDBCollection()})
    except PyMongoError:
        flash('No fue posible actualizar el proveedor.', 'error')
        return redirect(url_for('suppliers.list_suppliers'))
    flash('Proveedor actualizado correctamente.', 'success')
    return redirect(url_for('suppliers.list_suppliers'))


@suppliers_bp.route('/<supplier_id>/delete', methods=['GET', 'POST'])
def delete_supplier(supplier_id):
    oid = parse_id(supplier_id)
    if oid is None:
        abort(404)
    supplier = suppliers.find_one({'_id': oid})
    if not supplier:
        abort(404)
    if request.method == 'GET':
        return render_template('supplier_delete.html', supplier=supplier)
    try:
        result = suppliers.delete_one({'_id': oid})
    except PyMongoError:
        flash('No fue posible eliminar el proveedor.', 'error')
        return redirect(url_for('suppliers.list_suppliers'))
    if result.deleted_count != 1:
        abort(404)
    flash('Proveedor eliminado correctamente.', 'success')
    return redirect(url_for('suppliers.list_suppliers'))
