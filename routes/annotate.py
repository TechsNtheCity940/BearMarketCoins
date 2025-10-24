"""Routes for annotation UI."""
from flask import Blueprint, render_template
from flask_login import login_required

bp = Blueprint('annotate_ui', __name__)

@bp.route('/annotate')
@login_required
def annotate():
    return render_template('annotate.html')