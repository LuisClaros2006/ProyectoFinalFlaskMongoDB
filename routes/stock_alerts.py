"""HU-09: alertas calculadas, sin duplicar información ni modificar stock."""
from flask import Blueprint, render_template, request
from database import dbConnection

stock_alerts_bp = Blueprint('stock_alerts', __name__, url_prefix='/stock-alerts')
products = dbConnection()['products']
DEFAULT_MIN_STOCK = 5


@stock_alerts_bp.route('', methods=['GET'])
def alerts_view():
    view = request.args.get('filter', 'all')
    if view not in ('all', 'low', 'out'):
        view = 'all'
    # Documentos anteriores sin min_stock se evalúan con el valor por defecto.
    min_value = {'$ifNull': ['$min_stock', DEFAULT_MIN_STOCK]}
    query = {
        'status': {'$ne': False},
        'stock': {'$type': 'number', '$gte': 0},
    }
    if view == 'out':
        query['stock']['$eq'] = 0
    elif view == 'low':
        query['$expr'] = {'$and': [
            {'$gt': ['$stock', 0]},
            {'$lte': ['$stock', min_value]}
        ]}
    else:
        query['$expr'] = {'$lte': ['$stock', min_value]}

    docs = list(products.find(query).sort([('stock', 1), ('name', 1)]))
    alerts = [{
        'id': str(product['_id']),
        'name': product.get('name', 'Sin nombre'),
        'stock': product.get('stock', 0),
        'min_stock': product.get('min_stock', DEFAULT_MIN_STOCK),
        'out': product.get('stock', 0) == 0,
    } for product in docs]
    return render_template('stock_alerts.html', alerts=alerts, selected=view)
