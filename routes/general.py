from flask import Blueprint, render_template

general_bp = Blueprint(
    'general',
    __name__,
    url_prefix='/general'
)


# Mostrar el panel principal
@general_bp.route('/view', methods=['GET'])
def generalView():
    return render_template('general.html')