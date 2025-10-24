from flask import Blueprint, render_template
from flask_login import login_required

bp = Blueprint('pwa', __name__)

@bp.route('/pwa')
@login_required
def pwa():
    return render_template('pwa.html')
