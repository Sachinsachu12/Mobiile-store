import os
import matplotlib
# Set matplotlib backend to Agg to avoid GUI thread errors in web applications
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from flask import Flask, request, jsonify, render_template, send_from_directory
from backend.database import db, init_db
from backend.models import Product, Review, SalesHistory
from backend.ml_engine import MLEngine

# Initialize Flask app pointing to the frontend folders
app = Flask(__name__, 
            static_folder='../frontend/static', 
            template_folder='../frontend/templates')

# Initialize DB
init_db(app)

# Initialize ML Engine
ml_engine = MLEngine()

# Ensure charts directory exists
charts_dir = os.path.join(app.static_folder, 'charts')
os.makedirs(charts_dir, exist_ok=True)

# Helper function to generate and save Matplotlib charts
def generate_matplotlib_charts():
    try:
        # Fetch data for aggregation
        products = Product.query.all()
        if not products:
            return
            
        categories = list(set(p.category for p in products))
        
        # 1. Category Price vs. Performance Chart
        plt.figure(figsize=(6, 4))
        colors = ['#6366f1', '#10b981', '#f59e0b', '#ef4444', '#a855f7']
        
        cat_performance = []
        cat_prices = []
        for cat in categories:
            cat_prods = [p for p in products if p.category == cat]
            avg_perf = sum(p.performance_score or 0 for p in cat_prods) / len(cat_prods) if cat_prods else 0
            avg_price = sum(p.price for p in cat_prods) / len(cat_prods) if cat_prods else 0
            cat_performance.append(avg_perf)
            cat_prices.append(avg_price)
            
        plt.bar(categories, cat_performance, color=colors[:len(categories)], alpha=0.8, edgecolor='black')
        plt.title('Average Performance Score by Category', fontsize=12, fontweight='bold', color='#1e293b')
        plt.xlabel('Category', fontsize=10)
        plt.ylabel('Performance Rating (1-100)', fontsize=10)
        plt.grid(axis='y', linestyle='--', alpha=0.5)
        plt.tight_layout()
        plt.savefig(os.path.join(charts_dir, 'cat_performance.png'), dpi=150, transparent=True)
        plt.close()

        # 2. Overall Category Sales Volumes over the last 6 months
        plt.figure(figsize=(7, 4.5))
        
        # Get active products sales history
        all_sales = SalesHistory.query.all()
        if all_sales:
            months = sorted(list(set(s.month for s in all_sales)))[-6:] # Last 6 months
            for i, cat in enumerate(categories):
                cat_prod_ids = [p.id for p in products if p.category == cat]
                cat_sales_by_month = []
                for m in months:
                    monthly_units = sum(s.units_sold for s in all_sales if s.product_id in cat_prod_ids and s.month == m)
                    cat_sales_by_month.append(monthly_units)
                plt.plot(months, cat_sales_by_month, marker='o', linewidth=2.5, color=colors[i % len(colors)], label=cat.capitalize())
                
            plt.title('Monthly Sales Trend by Category (Last 6 Mos)', fontsize=12, fontweight='bold', color='#1e293b')
            plt.xlabel('Month', fontsize=10)
            plt.ylabel('Units Sold', fontsize=10)
            plt.legend(frameon=True, facecolor='white', edgecolor='none')
            plt.grid(True, linestyle='--', alpha=0.3)
            plt.tight_layout()
            plt.savefig(os.path.join(charts_dir, 'sales_trends.png'), dpi=150, transparent=True)
            plt.close()
            
    except Exception as e:
        print(f"Error generating Matplotlib charts: {str(e)}")

@app.route('/')
def home():
    # Make sure charts are freshly generated on load
    generate_matplotlib_charts()
    return render_template('index.html')

@app.route('/api/products', methods=['GET'])
def get_products():
    category = request.args.get('category')
    search = request.args.get('search')
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    min_rating = request.args.get('min_rating', type=float)
    
    query = Product.query
    
    if category and category.lower() != 'all':
        query = query.filter(Product.category == category.lower())
        
    if search:
        query = query.filter((Product.name.ilike(f'%{search}%')) | (Product.brand.ilike(f'%{search}%')))
        
    if min_price is not None:
        query = query.filter(Product.price >= min_price)
        
    if max_price is not None:
        query = query.filter(Product.price <= max_price)
        
    if min_rating is not None:
        query = query.filter(Product.rating >= min_rating)
        
    products = query.all()
    return jsonify([p.to_dict() for p in products])

@app.route('/api/products/<int:product_id>', methods=['GET'])
def get_product_details(product_id):
    product = Product.query.get_or_404(product_id)
    reviews = Review.query.filter_by(product_id=product_id).order_by(Review.date.desc()).all()
    sales_history = SalesHistory.query.filter_by(product_id=product_id).all()
    
    # Calculate sentiment distribution
    total_reviews = len(reviews)
    positive_count = sum(1 for r in reviews if r.sentiment_label == 'positive')
    negative_count = sum(1 for r in reviews if r.sentiment_label == 'negative')
    neutral_count = sum(1 for r in reviews if r.sentiment_label == 'neutral')
    
    sentiment_summary = {
        'total': total_reviews,
        'positive_pct': round((positive_count / total_reviews * 100), 1) if total_reviews else 0,
        'negative_pct': round((negative_count / total_reviews * 100), 1) if total_reviews else 0,
        'neutral_pct': round((neutral_count / total_reviews * 100), 1) if total_reviews else 0,
        'average_score': round(sum(r.sentiment_score for r in reviews) / total_reviews, 2) if total_reviews else 0.0
    }
    
    # Sales forecasting via ML regression
    sales_data = [{'month': s.month, 'units_sold': s.units_sold} for s in sales_history]
    forecast = ml_engine.predict_sales_trend(sales_data, forecast_months=6)
    
    return jsonify({
        'product': product.to_dict(),
        'reviews': [r.to_dict() for r in reviews],
        'sentiment_summary': sentiment_summary,
        'sales_forecast': forecast
    })

@app.route('/api/compare', methods=['GET'])
def compare_products():
    ids_str = request.args.get('ids', '')
    if not ids_str:
        return jsonify([])
        
    try:
        product_ids = [int(i) for i in ids_str.split(',') if i.strip().isdigit()]
    except ValueError:
        return jsonify({'error': 'Invalid format for product IDs'}), 400
        
    products = Product.query.filter(Product.id.in_(product_ids)).all()
    return jsonify([p.to_dict() for p in products])

@app.route('/api/recommend', methods=['POST'])
def recommend_products():
    data = request.get_json() or {}
    
    category = data.get('category')
    max_price = data.get('max_price')
    priority = data.get('priority', 'balanced')
    brand_preference = data.get('brand_preference')
    
    if not category or max_price is None:
        return jsonify({'error': 'Category and max_price are required parameters'}), 400
        
    try:
        max_price = float(max_price)
    except ValueError:
        return jsonify({'error': 'max_price must be a valid number'}), 400
        
    all_products = Product.query.all()
    recommendations = ml_engine.recommend_devices(
        products=all_products,
        category=category,
        max_price=max_price,
        priority=priority,
        brand_preference=brand_preference
    )
    
    return jsonify(recommendations)

@app.route('/api/add-review', methods=['POST'])
def add_review():
    data = request.get_json() or {}
    
    product_id = data.get('product_id')
    reviewer_name = data.get('reviewer_name', 'Anonymous User')
    review_text = data.get('review_text')
    
    if not product_id or not review_text:
        return jsonify({'error': 'product_id and review_text are required fields'}), 400
        
    product = Product.query.get(product_id)
    if not product:
        return jsonify({'error': 'Product not found'}), 404
        
    # ML sentiment analysis
    score, label = ml_engine.analyze_sentiment(review_text)
    
    new_review = Review(
        product_id=product_id,
        reviewer_name=reviewer_name,
        review_text=review_text,
        sentiment_score=score,
        sentiment_label=label
    )
    db.session.add(new_review)
    
    # Dynamically update the product rating slightly based on review
    # Positive reviews boost, negative reviews decrease
    reviews = Review.query.filter_by(product_id=product_id).all()
    all_ratings = [
        5.0 if r.sentiment_label == 'positive' else 
        (3.0 if r.sentiment_label == 'neutral' else 2.0)
        for r in reviews
    ]
    # Include the new review
    all_ratings.append(5.0 if label == 'positive' else (3.0 if label == 'neutral' else 2.0))
    product.rating = round(sum(all_ratings) / len(all_ratings), 1)
    
    db.session.commit()
    
    # Refresh static Matplotlib charts based on new ratings/sentiments potential sales
    generate_matplotlib_charts()
    
    return jsonify({
        'message': 'Review added successfully',
        'review': new_review.to_dict(),
        'updated_rating': product.rating
    })

@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    # Make sure charts are freshly generated
    generate_matplotlib_charts()
    
    products = Product.query.all()
    reviews = Review.query.all()
    sales = SalesHistory.query.all()
    
    # 1. High level statistics
    total_sales_units = sum(s.units_sold for s in sales)
    total_revenue = sum(s.revenue for s in sales)
    total_reviews = len(reviews)
    positive_reviews = sum(1 for r in reviews if r.sentiment_label == 'positive')
    positive_pct = round((positive_reviews / total_reviews * 100), 1) if total_reviews else 0
    
    # 2. Category aggregates JSON (to render Chart.js graphs)
    categories = list(set(p.category for p in products))
    category_summary = []
    
    for cat in categories:
        cat_prods = [p for p in products if p.category == cat]
        cat_prod_ids = [p.id for p in cat_prods]
        
        avg_price = sum(p.price for p in cat_prods) / len(cat_prods) if cat_prods else 0
        avg_rating = sum(p.rating for p in cat_prods) / len(cat_prods) if cat_prods else 0
        avg_perf = sum(p.performance_score or 0 for p in cat_prods) / len(cat_prods) if cat_prods else 0
        
        cat_sales = sum(s.units_sold for s in sales if s.product_id in cat_prod_ids)
        cat_revenue = sum(s.revenue for s in sales if s.product_id in cat_prod_ids)
        
        category_summary.append({
            'category': cat,
            'average_price': round(avg_price, 2),
            'average_rating': round(avg_rating, 1),
            'average_performance': round(avg_perf, 1),
            'total_units_sold': cat_sales,
            'total_revenue': round(cat_revenue, 2),
            'product_count': len(cat_prods)
        })
        
    return jsonify({
        'total_sales_units': total_sales_units,
        'total_revenue': round(total_revenue, 2),
        'total_reviews': total_reviews,
        'overall_sentiment_positive_pct': positive_pct,
        'category_summary': category_summary,
        'matplotlib_charts': {
            'performance': '/static/charts/cat_performance.png',
            'sales_trends': '/static/charts/sales_trends.png'
        }
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
