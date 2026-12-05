"""HU-08: informes de ventas. Solo lectura, sin modificaciones de datos."""
from collections import defaultdict
from datetime import datetime, date, time, timedelta, timezone
from decimal import Decimal, InvalidOperation

from bson.decimal128 import Decimal128
from flask import Blueprint, render_template, request
from database import dbConnection

reports_bp = Blueprint('reports', __name__, url_prefix='/reports')
db = dbConnection()
sales = db['sales']
# Bolivia utiliza UTC-04:00 sin cambios estacionales actualmente.
LOCAL_ZONE = timezone(timedelta(hours=-4))
MAX_DAYS = 366


def to_decimal(raw):
    """Convierte montos BSON a Decimal; nunca usa float para dinero."""
    if isinstance(raw, Decimal128):
        result = raw.to_decimal()
    else:
        result = Decimal(str(raw))
    if not result.is_finite():
        raise ValueError('Importe no finito')
    return result


def parse_period(args, today=None):
    today = today or datetime.now(LOCAL_ZONE).date()
    start_text = args.get('start_date') or today.replace(day=1).isoformat()
    end_text = args.get('end_date') or today.isoformat()
    try:
        start = date.fromisoformat(start_text)
        end = date.fromisoformat(end_text)
    except (ValueError, TypeError):
        return None, None, 'Indique fechas válidas en formato AAAA-MM-DD.'
    if start > end:
        return None, None, 'La fecha inicial no puede ser posterior a la final.'
    if (end - start).days >= MAX_DAYS:
        return None, None, 'Seleccione un período máximo de 366 días.'
    return start, end, None


def date_to_utc(day):
    return datetime.combine(day, time.min, tzinfo=LOCAL_ZONE).astimezone(timezone.utc)


def build_report(documents, start, end):
    completed = cancelled = other = 0
    revenue = Decimal('0.00')
    units = 0
    by_product = defaultdict(lambda: {'quantity': 0, 'revenue': Decimal('0.00')})
    by_day = defaultdict(lambda: Decimal('0.00'))
    invalid_amounts = 0

    for sale in documents:
        state = sale.get('status', 'COMPLETED')
        if state == 'CANCELLED':
            cancelled += 1
            continue
        if state != 'COMPLETED':
            other += 1
            continue
        completed += 1
        try:
            total = to_decimal(sale.get('total', 0))
        except (InvalidOperation, TypeError, ValueError):
            invalid_amounts += 1
            continue
        revenue += total
        when = sale.get('date')
        if isinstance(when, datetime):
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            by_day[when.astimezone(LOCAL_ZONE).date().isoformat()] += total
        for item in sale.get('items', []):
            quantity = item.get('quantity', 0)
            if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
                continue
            units += quantity
            # Se usa el nombre histórico y el identificador histórico de la venta.
            product_id = str(item.get('product_id') or '')
            name = str(item.get('product_name') or 'Producto sin nombre')
            key = (product_id, name)
            by_product[key]['quantity'] += quantity
            try:
                by_product[key]['revenue'] += to_decimal(item.get('subtotal', 0))
            except (InvalidOperation, TypeError, ValueError):
                invalid_amounts += 1

    top = sorted(
        ({'name': name, 'quantity': data['quantity'], 'revenue': data['revenue']}
         for (_, name), data in by_product.items()),
        key=lambda value: (-value['quantity'], value['name'].casefold())
    )[:10]
    maximum = max((item['quantity'] for item in top), default=0)
    for item in top:
        item['width'] = round(item['quantity'] * 100 / maximum) if maximum else 0
    daily = []
    for index in range((end - start).days + 1):
        day = (start + timedelta(days=index)).isoformat()
        daily.append({'date': day, 'total': by_day[day]})
    return {
        'completed': completed, 'cancelled': cancelled, 'other': other,
        'revenue': revenue, 'units': units, 'top': top, 'daily': daily,
        'invalid_amounts': invalid_amounts,
    }


@reports_bp.route('', methods=['GET'])
def reports_view():
    start, end, error = parse_period(request.args)
    result = None
    if error is None:
        # Limitar las fechas desde la consulta a MongoDB (UTC, rango semiabierto).
        query = {'date': {'$gte': date_to_utc(start),
                          '$lt': date_to_utc(end + timedelta(days=1))}}
        result = build_report(sales.find(query), start, end)
    return render_template(
        'reports.html',
        report=result, error=error,
        start_date=start.isoformat() if start else request.args.get('start_date', ''),
        end_date=end.isoformat() if end else request.args.get('end_date', ''),
    ), (400 if error else 200)
