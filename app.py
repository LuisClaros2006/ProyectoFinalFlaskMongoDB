import os

from flask import Flask, redirect, url_for, render_template
from flask import jsonify, request

from routes.categories import categories_bp
from routes.products import products_bp
from routes.products_api import products_api_bp
from routes.customers import customers_bp
from routes.employees import employees_bp
from routes.sales import sales_bp
from routes.general import general_bp
from routes.inventory import inventory_bp
from routes.suppliers import suppliers_bp
from routes.reports import reports_bp
from routes.stock_alerts import stock_alerts_bp
from routes.schedules import schedules_bp
from routes.orders import orders_bp

from routes.product_helpers import decimalToText

app = Flask(__name__)

# Clave utilizada por los mensajes flash de las vistas HTML
app.secret_key = os.environ.get(
    'FLASK_SECRET_KEY',
    'cafeteria-reposteria-clave-local'
)

# Registrar módulos de la aplicación
app.register_blueprint(categories_bp)
app.register_blueprint(products_bp)
app.register_blueprint(products_api_bp)
app.register_blueprint(customers_bp)
app.register_blueprint(employees_bp)
app.register_blueprint(sales_bp)
app.register_blueprint(general_bp)
app.register_blueprint(inventory_bp)
app.register_blueprint(suppliers_bp)
app.register_blueprint(reports_bp)
app.register_blueprint(stock_alerts_bp)
app.register_blueprint(schedules_bp)
app.register_blueprint(orders_bp)


# Formato monetario para las plantillas Jinja2
@app.template_filter('money')
def moneyFilter(value):
    return decimalToText(value)


@app.errorhandler(404)
def notFound(error):
    # Las rutas de la API mantienen respuestas JSON
    if request.path.startswith('/api/'):
        return jsonify({
            'message': 'Recurso no encontrado'
        }), 404

    return render_template('404.html'), 404


@app.route('/')
def home():
    return redirect(url_for('general.generalView'))


if __name__ == '__main__':
    app.run(debug=True, port=4000)
