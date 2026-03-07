from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='admin')  # 'admin' or 'superadmin'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_superadmin(self):
        return self.role == 'superadmin'
    
    def __repr__(self):
        return f'<User {self.username}>'


class Product(db.Model):
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    price = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text)
    sizes = db.Column(db.String(100))  # Stored as comma-separated: "S,M,L,XL"
    fabric_type = db.Column(db.String(100))  # e.g., "Cotton", "Silk", "Georgette"
    image_path = db.Column(db.String(500), nullable=False)
    additional_images = db.Column(db.Text, nullable=True) # Stored as comma-separated: "url1,url2"
    mrp = db.Column(db.Float, nullable=True)
    category = db.Column(db.String(50), default='collection')  # 'new_arrival' or 'collection'
    is_featured = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def discount_percentage(self):
        if self.mrp and self.mrp > self.price:
            return int(((self.mrp - self.price) / self.mrp) * 100)
        return 0
    
    def get_sizes_list(self):
        return self.sizes.split(',') if self.sizes else []
    
    def get_all_images(self):
        images = [self.image_path]
        if self.additional_images:
            images.extend([img.strip() for img in self.additional_images.split(',') if img.strip()])
        return images
    
    def __repr__(self):
        return f'<Product {self.name}>'


class SiteSettings(db.Model):
    __tablename__ = 'site_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @staticmethod
    def get_setting(key, default=''):
        setting = SiteSettings.query.filter_by(key=key).first()
        return setting.value if setting else default
    
    @staticmethod
    def set_setting(key, value):
        setting = SiteSettings.query.filter_by(key=key).first()
        if setting:
            setting.value = value
        else:
            setting = SiteSettings(key=key, value=value)
            db.session.add(setting)
        db.session.commit()
        return setting


class LayoutSettings(db.Model):
    __tablename__ = 'layout_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    section_name = db.Column(db.String(100), nullable=False)
    is_visible = db.Column(db.Boolean, default=True)
    order_index = db.Column(db.Integer, default=0)
    custom_css = db.Column(db.Text)
    custom_settings = db.Column(db.Text)  # JSON string for additional settings
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


def init_db(app):
    with app.app_context():
        db.create_all()
        
        # Create default superadmin if not exists
        if not User.query.filter_by(username='superadmin').first():
            superadmin = User(
                username='superadmin',
                email='admin@khisarsboutique.com',
                role='superadmin'
            )
            superadmin.set_password('Khisar@2024')
            db.session.add(superadmin)
        
        # Create default admin if not exists
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                email='manager@khisarsboutique.com',
                role='admin'
            )
            admin.set_password('Luqmaan@abcdOmaan')
            db.session.add(admin)
        
        # Initialize default site settings
        default_settings = {
            'motive': 'Elegance Redefined - Where tradition meets contemporary fashion. Experience the finest collection of ethnic wear, carefully curated for the modern woman.',
            'phone': '+91 9159768476',
            'email': 'contact@khisarsboutique.com',
            'address': 'Omaan Enterprises, Main Street, Your City',
            'whatsapp': '+919159768476',
            'instagram': '',
            'facebook': '',
            'proprietor_name': 'Khisar',
            'proprietor_designation': 'LLB',
            'proprietor_position': 'Proprietor of Omaan Enterprises and Khisar\'s Boutique',
            'proprietor_image': 'default_proprietor.jpg'
        }
        
        for key, value in default_settings.items():
            if not SiteSettings.query.filter_by(key=key).first():
                setting = SiteSettings(key=key, value=value)
                db.session.add(setting)
        
        db.session.commit()