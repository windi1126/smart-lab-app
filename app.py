from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'super-secret-key-lab-app'
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'lab.db')
db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# --- MODELS ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(50), default='user')

class Alat(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(150), nullable=False)
    deskripsi = db.Column(db.String(500))
    stok = db.Column(db.Integer, nullable=False)
    kondisi = db.Column(db.String(50), default='Baik')

    # TAMBAHKAN FUNGSI INI DI DALAM CLASS ALAT
    @property
    def stok_percent(self):
        if self.stok >= 10:
            return 100  # Maksimal lebar bar adalah 100%
        return self.stok * 10  # Jika dibawah 10, dikali 10 persen

class Peminjaman(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    alat_id = db.Column(db.Integer, db.ForeignKey('alat.id'))
    jumlah = db.Column(db.Integer, nullable=False)
    tanggal_pinjam = db.Column(db.String(50))
    batas_kembali = db.Column(db.String(50)) # <--- TAMBAHKAN BARIS INI
    status = db.Column(db.String(50), default='Pending')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Decorator untuk Admin
def admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.role != 'admin':
            flash('Akses ditolak. Anda bukan Admin.', 'danger')
            return redirect(url_for('user_dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# --- ROUTES ---
@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('user_dashboard'))
    return redirect(url_for('login'))

# Autentikasi
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user:
            flash('Username sudah digunakan.', 'danger')
            return redirect(url_for('register'))
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, password=hashed_password, role='user')
        db.session.add(new_user)
        db.session.commit()
        flash('Registrasi berhasil! Silakan login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('user_dashboard'))
        flash('Login gagal. Cek username dan password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# --- ADMIN ROUTES ---
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    total_alat = Alat.query.count()
    total_user = User.query.filter_by(role='user').count()
    pending = Peminjaman.query.filter_by(status='Pending').count()
    return render_template('admin/dashboard.html', total_alat=total_alat, total_user=total_user, pending=pending)

@app.route('/admin/alat', methods=['GET', 'POST'])
@admin_required
def manage_alat():
    if request.method == 'POST':
        nama = request.form.get('nama')
        deskripsi = request.form.get('deskripsi')
        stok = int(request.form.get('stok'))
        kondisi = request.form.get('kondisi')
        if stok < 0:
            flash('Stok tidak boleh negatif.', 'danger')
            return redirect(url_for('manage_alat'))
        new_alat = Alat(nama=nama, deskripsi=deskripsi, stok=stok, kondisi=kondisi)
        db.session.add(new_alat)
        db.session.commit()
        flash('Alat berhasil ditambahkan.', 'success')
        return redirect(url_for('manage_alat'))
    alats = Alat.query.all()
    return render_template('admin/manage_alat.html', alats=alats)

@app.route('/admin/alat/delete/<int:id>', methods=['POST'])
@admin_required
def delete_alat(id):
    alat = Alat.query.get_or_404(id)
    db.session.delete(alat)
    db.session.commit()
    flash('Alat berhasil dihapus.', 'success')
    return redirect(url_for('manage_alat'))

@app.route('/admin/peminjaman')
@admin_required
def manage_peminjaman():
    peminjaman = Peminjaman.query.all()
    return render_template('admin/manage_peminjaman.html', peminjaman=peminjaman)

@app.route('/admin/peminjaman/approve/<int:id>', methods=['POST'])
@admin_required
def approve_peminjaman(id):
    peminjaman = Peminjaman.query.get_or_404(id)
    alat = Alat.query.get_or_404(peminjaman.alat_id)
    if alat.stok >= peminjaman.jumlah:
        alat.stok -= peminjaman.jumlah
        peminjaman.status = 'Approved'
        db.session.commit()
        flash('Peminjaman disetujui.', 'success')
    else:
        flash('Stok alat tidak mencukupi.', 'danger')
    return redirect(url_for('manage_peminjaman'))

@app.route('/admin/peminjaman/reject/<int:id>', methods=['POST'])
@admin_required
def reject_peminjaman(id):
    peminjaman = Peminjaman.query.get_or_404(id)
    peminjaman.status = 'Rejected'
    db.session.commit()
    flash('Peminjaman ditolak.', 'warning')
    return redirect(url_for('manage_peminjaman'))

# --- USER ROUTES ---
@app.route('/user/dashboard')
@login_required
def user_dashboard():
    peminjaman_aktif = Peminjaman.query.filter_by(user_id=current_user.id, status='Approved').count()
    return render_template('user/dashboard.html', peminjaman_aktif=peminjaman_aktif)

@app.route('/user/katalog', methods=['GET', 'POST'])
@login_required
def katalog_alat():
    if request.method == 'POST':
        alat_id = request.form.get('alat_id')
        jumlah = int(request.form.get('jumlah'))
        tgl_pinjam = request.form.get('tgl_pinjam')
        
        # 1. TAMBAHKAN BARIS INI untuk mengambil data batas_kembali dari form HTML
        batas_kembali = request.form.get('batas_kembali')
        
        alat = Alat.query.get_or_404(alat_id)
        if jumlah <= 0:
            flash('Jumlah peminjaman harus lebih dari 0.', 'danger')
        elif jumlah > alat.stok:
            flash(f'Stok tidak cukup. Tersedia: {alat.stok}', 'danger')
        else:
            # 2. MASUKKAN variabel batas_kembali ke dalam kurung Peminjaman di bawah ini
            pinjam = Peminjaman(
                user_id=current_user.id, 
                alat_id=alat_id, 
                jumlah=jumlah, 
                tanggal_pinjam=tgl_pinjam, 
                batas_kembali=batas_kembali, # <--- BARIS INI YANG DITAMBAHKAN
                status='Pending'
            )
            db.session.add(pinjam)
            db.session.commit()
            flash('Peminjaman diajukan, menunggu persetujuan admin.', 'success')
            return redirect(url_for('riwayat'))
            
    alats = Alat.query.all()
    return render_template('user/katalog_alat.html', alats=alats)
@app.route('/user/riwayat')
@login_required
def riwayat():
    peminjaman = Peminjaman.query.filter_by(user_id=current_user.id).all()
    return render_template('user/riwayat.html', peminjaman=peminjaman)

@app.route('/user/kembalikan/<int:id>', methods=['POST'])
@login_required
def kembalikan_alat(id):
    peminjaman = Peminjaman.query.get_or_404(id)
    alat = Alat.query.get_or_404(peminjaman.alat_id)
    alat.stok += peminjaman.jumlah
    peminjaman.status = 'Returned'
    db.session.commit()
    flash('Alat berhasil dikembalikan.', 'success')
    return redirect(url_for('riwayat'))

# Inisialisasi DB dan Admin Default
with app.app_context():
    db.create_all()
    if not User.query.filter_by(username='admin').first():
        hashed_password = generate_password_hash('admin123', method='pbkdf2:sha256')
        admin = User(username='admin', password=hashed_password, role='admin')
        db.session.add(admin)
        db.session.commit()

if __name__ == '__main__':
    app.run(debug=True)