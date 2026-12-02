from flask import Flask, redirect, url_for

from routes.categories import categories_bp
from routes.products import products_bp
from routes.customers import customers_bp
from routes.employees import employees_bp
from routes.sales import sales_bp
from routes.general import general_bp

app = Flask(__name__)

# Registrar módulos de la aplicación
app.register_blueprint(categories_bp)
app.register_blueprint(products_bp)
app.register_blueprint(customers_bp)
app.register_blueprint(employees_bp)
app.register_blueprint(sales_bp)
app.register_blueprint(general_bp)

@app.route('/')
def home():
    return redirect(url_for('general.generalView'))

if __name__ == '__main__':
    app.run(debug=True, port=4000)