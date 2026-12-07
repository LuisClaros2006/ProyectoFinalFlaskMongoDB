"""HU-10: CRUD de horarios semanales de empleados."""
import re
from bson import ObjectId
from flask import Blueprint, flash, redirect, render_template, request, url_for, abort
from pymongo.errors import PyMongoError

from database import dbConnection
from models.employee_schedule import EmployeeSchedule

schedules_bp = Blueprint('schedules', __name__, url_prefix='/schedules')
db = dbConnection()
employees = db['employees']
schedules = db['employee_schedules']
DAYS = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']


def parse_oid(value):
    return ObjectId(value) if isinstance(value, str) and ObjectId.is_valid(value) else None


def validate(data, exclude_id=None):
    errors = []
    employee_id = parse_oid(data.get('employee_id'))
    employee = employees.find_one({'_id': employee_id}) if employee_id else None
    if not employee or employee.get('status', True) is False:
        errors.append('Seleccione un empleado válido y activo.')
    try:
        weekday = int(data.get('weekday', ''))
        if str(weekday) != str(data.get('weekday', '')) or not 0 <= weekday <= 6:
            raise ValueError
    except (ValueError, TypeError):
        weekday = None
        errors.append('Seleccione un día de la semana válido.')

    start = (data.get('start_time') or '').strip()
    end = (data.get('end_time') or '').strip()
    time_pattern = re.compile(r'^(?:[01]\d|2[0-3]):[0-5]\d$')
    if not time_pattern.fullmatch(start) or not time_pattern.fullmatch(end) or start >= end:
        errors.append('El horario debe ser HH:MM y la salida posterior a la entrada (sin cruzar medianoche).')

    if not errors:
        query = {
            'employee_id': employee_id, 'weekday': weekday,
            'start_time': {'$lt': end}, 'end_time': {'$gt': start},
        }
        if exclude_id:
            query['_id'] = {'$ne': exclude_id}
        if schedules.find_one(query):
            errors.append('El horario se superpone con otro turno del empleado.')
    return {'employee_id': employee_id, 'employee': employee, 'weekday': weekday,
            'start_time': start, 'end_time': end}, errors


def form_context(values=None, editing=None):
    return {'employees': list(employees.find({'status': {'$ne': False}}).sort('name', 1)),
            'days': list(enumerate(DAYS)), 'values': values or {}, 'editing': editing}


@schedules_bp.route('', methods=['GET'])
def index():
    employee_filter = request.args.get('employee_id', '')
    oid = parse_oid(employee_filter)
    query = {'employee_id': oid} if oid else {}
    docs = list(schedules.find(query).sort([('weekday', 1), ('start_time', 1)]))
    names = {e['_id']: e.get('name', '') for e in employees.find({}, {'name': 1})}
    for doc in docs:
        doc['employee_display'] = names.get(doc['employee_id'], doc.get('employee_name', 'Empleado eliminado'))
        doc['day_display'] = DAYS[doc['weekday']]
    return render_template('schedules.html', schedules=docs, days=DAYS,
                           employees=list(employees.find().sort('name', 1)), selected=employee_filter)


@schedules_bp.route('/new', methods=['GET', 'POST'])
def create():
    if request.method == 'POST':
        vals, errors = validate(request.form)
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('schedule_form.html', **form_context(request.form)), 400
        schedule = EmployeeSchedule(vals['employee_id'], vals['employee']['name'],
                                    vals['weekday'], vals['start_time'], vals['end_time'])
        schedules.insert_one(schedule.toDBCollection())
        flash('Horario registrado.', 'success')
        return redirect(url_for('schedules.index'))
    return render_template('schedule_form.html', **form_context())


@schedules_bp.route('/<schedule_id>/edit', methods=['GET', 'POST'])
def edit(schedule_id):
    oid = parse_oid(schedule_id)
    doc = schedules.find_one({'_id': oid}) if oid else None
    if not doc:
        abort(404)
    if request.method == 'POST':
        vals, errors = validate(request.form, exclude_id=oid)
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('schedule_form.html', **form_context(request.form, doc)), 400
        schedules.update_one({'_id': oid}, {'$set': {
            'employee_id': vals['employee_id'], 'employee_name': vals['employee']['name'],
            'weekday': vals['weekday'], 'start_time': vals['start_time'],
            'end_time': vals['end_time'],
        }})
        flash('Horario actualizado.', 'success')
        return redirect(url_for('schedules.index'))
    values = {k: str(doc.get(k, '')) for k in ('weekday', 'start_time', 'end_time')}
    values['employee_id'] = str(doc['employee_id'])
    return render_template('schedule_form.html', **form_context(values, doc))


@schedules_bp.route('/<schedule_id>/delete', methods=['GET', 'POST'])
def delete(schedule_id):
    oid = parse_oid(schedule_id)
    doc = schedules.find_one({'_id': oid}) if oid else None
    if not doc:
        abort(404)
    if request.method == 'POST':
        schedules.delete_one({'_id': oid})
        flash('Horario eliminado.', 'success')
        return redirect(url_for('schedules.index'))
    return render_template('schedule_delete.html', schedule=doc,
                           day=DAYS[doc['weekday']])
