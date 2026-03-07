import os
from dotenv import load_dotenv
load_dotenv()  # Load environment variables from .env file
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import cloudinary
import cloudinary.uploader

# Configure Cloudinary
cloudinary.config(
    cloud_name=os.environ.get('CLOUDINARY_CLOUD_NAME'),
    api_key=os.environ.get('CLOUDINARY_API_KEY'),
    api_secret=os.environ.get('CLOUDINARY_API_SECRET')
)

# Helper function to upload image to Cloudinary
def upload_to_cloudinary(file, folder="products"):
    """Upload file to Cloudinary and return the URL"""
    try:
        # Read file content for upload
        result = cloudinary.uploader.upload(
            file.read(),
            folder=folder,
            resource_type="image"
        )
        return result.get('secure_url')
    except Exception as e:
        print(f"Cloudinary upload error: {e}")
        return None

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'khisars-boutique-secret-key-2024')

# Database configuration - Use PostgreSQL in production, SQLite for local development
database_url = os.environ.get('DATABASE_URL')
if database_url:
    # Fix for Heroku/Render PostgreSQL URL format
    if database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql://', 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///boutique.db'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize extensions
db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'admin_login'

# ==================== MODELS ====================

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='admin')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_superadmin(self):
        return self.role == 'superadmin'


class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    price = db.Column(db.Float, nullable=False)
    mrp = db.Column(db.Float, nullable=True)
    description = db.Column(db.Text)
    sizes = db.Column(db.String(100))
    fabric_type = db.Column(db.String(100))
    image_path = db.Column(db.String(500), nullable=False)
    additional_images = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(50), default='collection')
    is_featured = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @property
    def discount_percentage(self):
        if self.mrp and self.mrp > self.price:
            return int(((self.mrp - self.price) / self.mrp) * 100)
        return 0
    
    def get_sizes_list(self):
        if self.sizes:
            return [s.strip() for s in self.sizes.split(',')]
        return []

    def get_all_images(self):
        images = [self.image_path]
        if self.additional_images:
            images.extend([img.strip() for img in self.additional_images.split(',') if img.strip()])
        return images


class SiteSettings(db.Model):
    __tablename__ = 'site_settings'
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text)
    
    @staticmethod
    def get_setting(key, default=''):
        setting = SiteSettings.query.filter_by(key=key).first()
        return setting.value if setting and setting.value else default
    
    @staticmethod
    def set_setting(key, value):
        setting = SiteSettings.query.filter_by(key=key).first()
        if setting:
            setting.value = value
        else:
            setting = SiteSettings(key=key, value=value)
            db.session.add(setting)
        db.session.commit()


# ==================== HELPERS ====================

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def superadmin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_superadmin():
            flash('Access denied. Super Admin privileges required.', 'error')
            return redirect(url_for('admin_dashboard'))
        return f(*args, **kwargs)
    return decorated_function


# Context processor for global template variables
@app.context_processor
def inject_settings():
    return {
        'site_motive': SiteSettings.get_setting('motive', 'Elegance Redefined - Where tradition meets contemporary fashion.'),
        'site_phone': SiteSettings.get_setting('phone', '+91 9159768476'),
        'site_email': SiteSettings.get_setting('email', 'contact@khisarsboutique.com'),
        'site_address': SiteSettings.get_setting('address', 'Our Store Location'),
        'site_whatsapp': SiteSettings.get_setting('whatsapp', '919159768476'),
        'proprietor_name': SiteSettings.get_setting('proprietor_name', 'Khisar'),
        'proprietor_designation': SiteSettings.get_setting('proprietor_designation', 'LLB'),
        'proprietor_position': SiteSettings.get_setting('proprietor_position', 'Proprietor of Omaan Enterprises and Khisar\'s Boutique'),
        'proprietor_image': SiteSettings.get_setting('proprietor_image', ''),
        'map_link': 'https://maps.app.goo.gl/X5A5xZAkSnm7oZGPA'
    }


# ==================== CUSTOMER ROUTES ====================

@app.route('/')
def index():
    featured_products = Product.query.filter_by(is_featured=True).limit(6).all()
    new_arrivals = Product.query.filter_by(category='new_arrival').order_by(Product.created_at.desc()).limit(4).all()
    return render_template('index.html', featured_products=featured_products, new_arrivals=new_arrivals, show_splash=True)


@app.route('/collections')
def collections():
    page = request.args.get('page', 1, type=int)
    sort = request.args.get('sort', 'newest')
    
    query = Product.query.filter_by(category='collection')
    if sort == 'price-low':
        query = query.order_by(Product.price.asc())
    elif sort == 'price-high':
        query = query.order_by(Product.price.desc())
    else:
        query = query.order_by(Product.created_at.desc())
    
    products = query.paginate(page=page, per_page=12, error_out=False)
    return render_template('collections.html', products=products, title='Collections', sort=sort, show_splash=(sort == 'newest' and page == 1 and 'sort' not in request.args))


@app.route('/new-arrivals')
def new_arrivals():
    page = request.args.get('page', 1, type=int)
    sort = request.args.get('sort', 'newest')
    
    query = Product.query.filter_by(category='new_arrival')
    if sort == 'price-low':
        query = query.order_by(Product.price.asc())
    elif sort == 'price-high':
        query = query.order_by(Product.price.desc())
    else:
        query = query.order_by(Product.created_at.desc())
    
    products = query.paginate(page=page, per_page=12, error_out=False)
    return render_template('collections.html', products=products, title='New Arrivals', sort=sort, show_splash=(sort == 'newest' and page == 1 and 'sort' not in request.args))


@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    related_products = Product.query.filter(
        Product.category == product.category,
        Product.id != product.id
    ).order_by(Product.created_at.desc()).limit(4).all()
    return render_template('product_detail.html', product=product, related_products=related_products)


# ==================== ADMIN ROUTES ====================

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if current_user.is_authenticated:
        return redirect(url_for('admin_dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user, remember=True)
            flash('Login successful!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('admin/login.html')


@app.route('/admin/logout')
@login_required
def admin_logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


@app.route('/admin')
@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    products = Product.query.order_by(Product.created_at.desc()).all()
    total_products = Product.query.count()
    new_arrivals_count = Product.query.filter_by(category='new_arrival').count()
    collections_count = Product.query.filter_by(category='collection').count()
    return render_template('admin/dashboard.html', 
                         products=products,
                         total_products=total_products,
                         new_arrivals_count=new_arrivals_count,
                         collections_count=collections_count)


@app.route('/admin/product/add', methods=['GET', 'POST'])
@login_required
def add_product():
    if request.method == 'POST':
        name = request.form.get('name')
        price = request.form.get('price')
        mrp = request.form.get('mrp')
        description = request.form.get('description', '')
        sizes = request.form.get('sizes', '')
        fabric_type = request.form.get('fabric_type', '')
        category = request.form.get('category', 'collection')
        is_featured = request.form.get('is_featured') == 'on'
        
        # Convert mrp to float if provided, else None
        mrp_val = float(mrp) if mrp else None
        
        # Process individual image slots (image1 to image5)
        uploaded_urls = []
        for i in range(1, 6):
            file = request.files.get(f'image{i}')
            if file and file.filename and allowed_file(file.filename):
                image_url = upload_to_cloudinary(file, folder="products")
                if image_url:
                    uploaded_urls.append(image_url)
        
        if not uploaded_urls:
            flash('Please upload at least one product image.', 'error')
            return redirect(request.url)
        
        primary_image = uploaded_urls[0]
        additional_images_str = ",".join(uploaded_urls[1:]) if len(uploaded_urls) > 1 else None
        
        product = Product(
            name=name,
            price=float(price),
            mrp=mrp_val,
            description=description,
            sizes=sizes,
            fabric_type=fabric_type,
            image_path=primary_image,
            additional_images=additional_images_str,
            category=category,
            is_featured=is_featured
        )
        db.session.add(product)
        db.session.commit()
            
        flash('Product added successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    
    return render_template('admin/add_product.html')


@app.route('/admin/product/edit/<int:product_id>', methods=['GET', 'POST'])
@login_required
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.price = float(request.form.get('price'))
        mrp = request.form.get('mrp')
        product.mrp = float(mrp) if mrp else None
        product.description = request.form.get('description', '')
        product.sizes = request.form.get('sizes', '')
        product.fabric_type = request.form.get('fabric_type', '')
        product.category = request.form.get('category', 'collection')
        product.is_featured = request.form.get('is_featured') == 'on'
        
        # Build current image list (up to 5 slots)
        current_images = product.get_all_images()  # [img0, img1, img2, ...]
        # Pad to 5 slots so we can index safely
        while len(current_images) < 5:
            current_images.append(None)
        
        # For each slot, upload new file if provided — else keep the existing URL
        any_changed = False
        for i in range(1, 6):
            file = request.files.get(f'image{i}')
            if file and file.filename and allowed_file(file.filename):
                image_url = upload_to_cloudinary(file, folder="products")
                if image_url:
                    current_images[i - 1] = image_url  # replace only this slot
                    any_changed = True
        
        # Remove trailing None slots
        filled = [url for url in current_images if url]
        
        if filled:
            product.image_path = filled[0]
            product.additional_images = ",".join(filled[1:]) if len(filled) > 1 else None
        
        db.session.commit()
        flash('Product updated successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    
    return render_template('admin/edit_product.html', product=product)


@app.route('/admin/product/delete/<int:product_id>', methods=['POST'])
@login_required
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    
    # Note: Cloudinary images are not deleted to preserve cloud storage
    # You can add cloudinary.uploader.destroy() here if needed
    
    db.session.delete(product)
    db.session.commit()
    
    return jsonify({'success': True})


@app.route('/admin/settings', methods=['GET', 'POST'])
@login_required
def admin_settings():
    if request.method == 'POST':
        SiteSettings.set_setting('motive', request.form.get('motive', ''))
        SiteSettings.set_setting('phone', request.form.get('phone', ''))
        SiteSettings.set_setting('email', request.form.get('email', ''))
        SiteSettings.set_setting('address', request.form.get('address', ''))
        SiteSettings.set_setting('whatsapp', request.form.get('whatsapp', ''))
        SiteSettings.set_setting('instagram', request.form.get('instagram', ''))
        SiteSettings.set_setting('facebook', request.form.get('facebook', ''))
        SiteSettings.set_setting('proprietor_name', request.form.get('proprietor_name', ''))
        SiteSettings.set_setting('proprietor_designation', request.form.get('proprietor_designation', ''))
        SiteSettings.set_setting('proprietor_position', request.form.get('proprietor_position', ''))
        
        if 'proprietor_image' in request.files:
            file = request.files['proprietor_image']
            if file.filename != '' and allowed_file(file.filename):
                # Upload to Cloudinary
                image_url = upload_to_cloudinary(file, folder="proprietor")
                if image_url:
                    SiteSettings.set_setting('proprietor_image', image_url)
        
        flash('Settings updated successfully!', 'success')
        return redirect(url_for('admin_settings'))
    
    settings = {
        'motive': SiteSettings.get_setting('motive', ''),
        'phone': SiteSettings.get_setting('phone', ''),
        'email': SiteSettings.get_setting('email', ''),
        'address': SiteSettings.get_setting('address', ''),
        'whatsapp': SiteSettings.get_setting('whatsapp', ''),
        'instagram': SiteSettings.get_setting('instagram', ''),
        'facebook': SiteSettings.get_setting('facebook', ''),
        'proprietor_name': SiteSettings.get_setting('proprietor_name', ''),
        'proprietor_designation': SiteSettings.get_setting('proprietor_designation', ''),
        'proprietor_position': SiteSettings.get_setting('proprietor_position', ''),
        'proprietor_image': SiteSettings.get_setting('proprietor_image', '')
    }
    
    return render_template('admin/settings.html', settings=settings)


# ==================== SUPER ADMIN ROUTES ====================

@app.route('/dev-tools')
@login_required
@superadmin_required
def dev_tools():
    users = User.query.all()
    return render_template('admin/dev_tools.html', users=users)


@app.route('/dev-tools/user/add', methods=['POST'])
@login_required
@superadmin_required
def add_user():
    username = request.form.get('username')
    email = request.form.get('email')
    password = request.form.get('password')
    role = request.form.get('role', 'admin')
    
    if User.query.filter_by(username=username).first():
        flash('Username already exists', 'error')
        return redirect(url_for('dev_tools'))
    
    user = User(username=username, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    
    flash('User created successfully!', 'success')
    return redirect(url_for('dev_tools'))


@app.route('/dev-tools/user/delete/<int:user_id>', methods=['POST'])
@login_required
@superadmin_required
def delete_user(user_id):
    if user_id == current_user.id:
        return jsonify({'success': False, 'message': 'Cannot delete yourself'})
    
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    
    return jsonify({'success': True})


@app.route('/dev-tools/layout/update', methods=['POST'])
@login_required
@superadmin_required
def update_layout():
    return jsonify({'success': True})


@app.route('/dev-tools/custom-css', methods=['POST'])
@login_required
@superadmin_required
def update_custom_css():
    custom_css = request.form.get('custom_css', '')
    SiteSettings.set_setting('custom_css', custom_css)
    flash('Custom CSS updated successfully!', 'success')
    return redirect(url_for('dev_tools'))


# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found_error(error):
    return render_template('errors/404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('errors/500.html'), 500


# ==================== INITIALIZE DATABASE ====================

def init_db():
    with app.app_context():
        db.create_all()
        
        # Create default superadmin
        if not User.query.filter_by(username='superadmin').first():
            superadmin = User(username='superadmin', email='admin@khisarsboutique.com', role='superadmin')
            superadmin.set_password('Khisar@2024')
            db.session.add(superadmin)
        
        # Create default admin
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', email='manager@khisarsboutique.com', role='admin')
            admin.set_password('Luqmaan@abcdOmaan')
            db.session.add(admin)
        
        db.session.commit()


if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)