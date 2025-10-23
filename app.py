import os
from flask import Flask, request, redirect, url_for, render_template, session, g, jsonify
from werkzeug.utils import secure_filename
from models import db, User, Coin
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from utils.image import process_image_save_coins
import json

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///coins.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.secret_key = 'dev-secret'
login_manager = LoginManager()
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

db.init_app(app)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def create_tables_and_folders(app):
    with app.app_context():
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        db.create_all()


# ensure folders and DB exist when module imported / app created
create_tables_and_folders(app)


@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    from flask import send_from_directory
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.route('/')
def index():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        coins = Coin.query.filter_by(user_id=user.id).all()
        return render_template('index.html', user=user, coins=coins)
    return render_template('index.html', user=None, coins=[])


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form.get('password')
        if User.query.filter_by(username=username).first():
            return 'username taken', 400
        user = User(username=username)
        if password:
            user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        return redirect(url_for('index'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if not user or (password and not user.check_password(password)):
            return 'invalid credentials', 400
        login_user(user)
        return redirect(url_for('index'))
    return render_template('login.html')


@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index'))


@app.route('/upload', methods=['POST'])
@login_required
def upload():
    user = current_user
    if 'file' not in request.files:
        return 'no file', 400
    file = request.files['file']
    if file.filename == '':
        return 'no filename', 400
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(path)
        # process image, create Coin entries
        created = process_image_save_coins(path, user)
        # record uploaded image for annotation workflow
        from models import ImageFile
        imgrec = ImageFile(user_id=user.id, filename=filename)
        db.session.add(imgrec)
        db.session.commit()
        return jsonify({'created': created})
    return 'invalid', 400


@app.route('/analyze/<int:coin_id>', methods=['POST'])
@login_required
def analyze_coin(coin_id):
    coin = Coin.query.get_or_404(coin_id)
    if coin.user_id != current_user.id:
        return 'forbidden', 403
    # placeholder analysis heuristics
    analysis = {
        'flags': [],
        'grade': None,
        'suggested_price': None,
    }
    # simple rules: missing year or uncommon mint mark -> needs review
    if not coin.year:
        analysis['flags'].append('year_missing')
    if coin.mint and coin.mint.upper() in ('CC', 'W'):
        analysis['flags'].append('rare_mint')
    # double-die detection placeholder: we would run a trained classifier here
    # for now mark coins older than 1900 for review
    try:
        y = int(coin.year) if coin.year else None
        if y and y < 1900:
            analysis['flags'].append('old_coin')
    except Exception:
        pass
    # grading placeholder (professional grading requires human ems)
    analysis['grade'] = 'Uncirculated' if coin.value and coin.value > 0.5 else 'Good'
    analysis['suggested_price'] = round((coin.value or 0) * 1.5, 2)
    coin.needs_review = len(analysis['flags']) > 0
    coin.analysis = json.dumps(analysis)
    db.session.add(coin)
    db.session.commit()
    return jsonify({'analysis': analysis})


@app.route('/annotate')
@login_required
def annotate_ui():
    return render_template('annotate.html')


@app.route('/api/images')
@login_required
def api_images():
    from models import ImageFile
    imgs = ImageFile.query.filter_by(user_id=current_user.id).all()
    out = [{'id': i.id, 'filename': i.filename} for i in imgs]
    return jsonify({'images': out})


@app.route('/api/images/<int:image_id>')
@login_required
def api_image(image_id):
    from models import ImageFile
    img = ImageFile.query.get_or_404(image_id)
    if img.user_id != current_user.id:
        return 'forbidden', 403
    url = url_for('uploaded_file', filename=img.filename)
    return jsonify({'id': img.id, 'filename': img.filename, 'url': url})


@app.route('/api/annotations', methods=['POST'])
@login_required
def api_annotations():
    data = request.get_json()
    image_id = data.get('image_id')
    labels = data.get('labels')
    from models import Annotation
    ann = Annotation(user_id=current_user.id, image_id=image_id, labels=json.dumps(labels))
    db.session.add(ann)
    db.session.commit()
    return jsonify({'status': 'ok'})


@app.route('/api/export_dataset')
@login_required
def api_export_dataset():
    # export YOLO-style labels and images for the current user's annotations
    import io, zipfile
    from models import Annotation, ImageFile
    anns = Annotation.query.filter_by(user_id=current_user.id).all()
    buf = io.BytesIO()
    z = zipfile.ZipFile(buf, 'w')
    for a in anns:
        img = ImageFile.query.get(a.image_id)
        if not img: continue
        img_path = os.path.join(app.config['UPLOAD_FOLDER'], img.filename)
        # save image file into zip under images/
        z.write(img_path, arcname=f'images/{img.filename}')
        # convert labels into YOLO format (simple single-class named 0)
        labels = json.loads(a.labels)
        w,h = Image.open(img_path).size
        yolo_lines = []
        for b in labels['labels'] if isinstance(labels, dict) and 'labels' in labels else (labels if isinstance(labels, list) else []):
            x = b['x']; y = b['y']; bw = b['w']; bh = b['h']
            # normalize center x,y and width/height
            cx = (x + bw/2)/w
            cy = (y + bh/2)/h
            nw = abs(bw)/w
            nh = abs(bh)/h
            yolo_lines.append(f"0 {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}\n")
        label_name = os.path.splitext(img.filename)[0] + '.txt'
        z.writestr(f'labels/{label_name}', ''.join(yolo_lines))
    z.close()
    buf.seek(0)
    return (buf.read(), 200, {
        'Content-Type': 'application/zip',
        'Content-Disposition': 'attachment; filename="dataset.zip"'
    })


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
