import json
from datetime import datetime
from backend.database import db

class Product(db.Model):
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    brand = db.Column(db.String(50), nullable=False)
    category = db.Column(db.String(50), nullable=False) # smartphone, headphone, charger, smartwatch, accessory
    price = db.Column(db.Float, nullable=False)
    specs = db.Column(db.Text, nullable=False, default='{}') # JSON string for specifications
    battery_life_hours = db.Column(db.Float, nullable=True) # Hours of battery life
    performance_score = db.Column(db.Integer, nullable=True) # 1 to 100 score
    rating = db.Column(db.Float, nullable=False, default=4.0)
    image_url = db.Column(db.String(255), nullable=True)
    
    # Relationships
    reviews = db.relationship('Review', backref='product', lazy=True, cascade="all, delete-orphan")
    sales_history = db.relationship('SalesHistory', backref='product', lazy=True, cascade="all, delete-orphan")

    def get_specs(self):
        try:
            return json.loads(self.specs)
        except Exception:
            return {}

    def set_specs(self, specs_dict):
        self.specs = json.dumps(specs_dict)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'brand': self.brand,
            'category': self.category,
            'price': self.price,
            'specs': self.get_specs(),
            'battery_life_hours': self.battery_life_hours,
            'performance_score': self.performance_score,
            'rating': self.rating,
            'image_url': self.image_url
        }

class Review(db.Model):
    __tablename__ = 'reviews'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    reviewer_name = db.Column(db.String(100), nullable=False)
    review_text = db.Column(db.Text, nullable=False)
    sentiment_score = db.Column(db.Float, nullable=False) # -1.0 to 1.0
    sentiment_label = db.Column(db.String(20), nullable=False) # positive, negative, neutral
    date = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'product_id': self.product_id,
            'reviewer_name': self.reviewer_name,
            'review_text': self.review_text,
            'sentiment_score': self.sentiment_score,
            'sentiment_label': self.sentiment_label,
            'date': self.date.strftime('%Y-%m-%d')
        }

class SalesHistory(db.Model):
    __tablename__ = 'sales_history'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    month = db.Column(db.String(7), nullable=False) # YYYY-MM (e.g., '2024-01')
    units_sold = db.Column(db.Integer, nullable=False)
    revenue = db.Column(db.Float, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'product_id': self.product_id,
            'month': self.month,
            'units_sold': self.units_sold,
            'revenue': self.revenue
        }
