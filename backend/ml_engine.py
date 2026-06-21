import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures

class MLEngine:
    def __init__(self):
        # Lexicon for keyword-based sentiment analysis
        self.positive_words = {
            'great', 'awesome', 'amazing', 'excellent', 'love', 'good', 'best', 'satisfied', 
            'fast', 'smooth', 'perfect', 'durable', 'premium', 'incredible', 'crisp', 'clear', 
            'solid', 'outstanding', 'fantastic', 'value', 'happy', 'superb', 'beautiful'
        }
        self.negative_words = {
            'poor', 'bad', 'worst', 'hate', 'disappointed', 'slow', 'waste', 'expensive', 
            'broken', 'drains', 'defective', 'terrible', 'horrible', 'cheap', 'fragile', 
            'useless', 'disappointing', 'laggy', 'faulty', 'annoying', 'return', 'fail'
        }

    def analyze_sentiment(self, text):
        """
        Analyzes the sentiment of a given text.
        Returns (sentiment_score, sentiment_label)
        where score is between -1.0 (negative) and 1.0 (positive).
        """
        if not text or not isinstance(text, str):
            return 0.0, 'neutral'
            
        words = text.lower().split()
        if not words:
            return 0.0, 'neutral'
            
        pos_count = sum(1 for w in words if any(p in w for p in self.positive_words))
        neg_count = sum(1 for w in words if any(n in w for n in self.negative_words))
        
        total_hits = pos_count + neg_count
        if total_hits == 0:
            return 0.0, 'neutral'
            
        # Compute normalized score
        score = (pos_count - neg_count) / total_hits
        
        # Scale score slightly based on review length fraction of keywords
        coverage = total_hits / len(words)
        score = score * min(1.0, coverage * 5) # Amplify coverage
        
        # Clip between -1.0 and 1.0
        score = float(np.clip(score, -1.0, 1.0))
        
        if score > 0.15:
            label = 'positive'
        elif score < -0.15:
            label = 'negative'
        else:
            label = 'neutral'
            
        return score, label

    def recommend_devices(self, products, category, max_price, priority, brand_preference=None):
        """
        Recommends best devices based on user preferences.
        Priority can be: 'budget' (value for money), 'battery' (battery life), 
                        'performance' (specs/speed), 'rating' (customer satisfaction).
        """
        if not products:
            return []
            
        # Filter products by category and price
        filtered_products = [p for p in products if p.category.lower() == category.lower() and p.price <= max_price]
        
        # If no products in category under budget, fall back to entire category to suggest closest budget
        if not filtered_products:
            filtered_products = [p for p in products if p.category.lower() == category.lower()]
            
        if not filtered_products:
            return []
            
        # Get maximums for normalization
        max_price_val = max(p.price for p in filtered_products) or 1
        max_battery = max(p.battery_life_hours or 1 for p in filtered_products) or 1
        max_performance = max(p.performance_score or 1 for p in filtered_products) or 1
        
        recommendations = []
        
        for p in filtered_products:
            # Normalize attributes between 0 and 1
            price_score = 1.0 - (p.price / max_price_val)  # Higher is cheaper
            battery_score = (p.battery_life_hours or 0) / max_battery
            perf_score = (p.performance_score or 0) / max_performance
            rating_score = p.rating / 5.0  # rating is out of 5
            
            # Value for Money Score = (Performance + Battery + Rating) / Price factor
            val_for_money = (perf_score * 0.4 + battery_score * 0.3 + rating_score * 0.3) * (0.5 + 0.5 * price_score)
            
            # Weighted utility function based on user priority
            if priority == 'budget':
                score = val_for_money * 0.7 + price_score * 0.3
            elif priority == 'battery':
                score = battery_score * 0.6 + perf_score * 0.2 + rating_score * 0.2
            elif priority == 'performance':
                score = perf_score * 0.6 + battery_score * 0.2 + rating_score * 0.2
            elif priority == 'rating':
                score = rating_score * 0.6 + perf_score * 0.2 + battery_score * 0.2
            else:
                score = (perf_score + battery_score + rating_score + price_score) / 4.0
                
            # Boost score if brand matches preference
            if brand_preference and brand_preference.lower() in p.brand.lower():
                score += 0.15
                
            # Format and save details
            recommendations.append({
                'product': p.to_dict(),
                'recommendation_score': round(float(score) * 100, 1),
                'value_for_money_score': round(float(val_for_money) * 100, 1),
                'match_reason': self._generate_reason(p, priority, val_for_money)
            })
            
        # Sort recommendations by recommendation score descending
        recommendations.sort(key=lambda x: x['recommendation_score'], reverse=True)
        return recommendations

    def _generate_reason(self, product, priority, val_for_money):
        """Generates a text description of why this product fits the user."""
        if priority == 'budget' or val_for_money > 0.75:
            return f"Excellent value-for-money at ${product.price:.2f} with strong performance metrics."
        elif priority == 'battery' and product.battery_life_hours and product.battery_life_hours > 15:
            return f"Top battery performer in its category with {product.battery_life_hours} hours of battery life."
        elif priority == 'performance' and product.performance_score and product.performance_score > 85:
            return f"High-tier performance (Score: {product.performance_score}/100) optimized for intensive tasks."
        elif priority == 'rating' and product.rating >= 4.5:
            return f"Highly rated by verified customers (Rating: {product.rating}/5.0) indicating exceptional satisfaction."
        else:
            return f"Reliable and balanced choice covering all standard device parameters."

    def predict_sales_trend(self, sales_history_list, forecast_months=6):
        """
        Applies linear regression to historical sales data to predict future units sold.
        sales_history_list: List of dicts/objects containing {'month': 'YYYY-MM', 'units_sold': int}
        """
        if not sales_history_list or len(sales_history_list) < 3:
            # Fallback if insufficient data
            return []
            
        # Sort by month chronologically
        sorted_history = sorted(sales_history_list, key=lambda x: x['month'])
        
        # Convert months to simple sequential integers for regression (1, 2, 3...)
        df = pd.DataFrame(sorted_history)
        df['time_index'] = np.arange(1, len(df) + 1)
        
        X = df[['time_index']].values
        y = df['units_sold'].values
        
        # Fit Linear Regression
        model = LinearRegression()
        model.fit(X, y)
        
        # R-squared value for fit quality
        r_squared = float(model.score(X, y))
        
        # Predict future months
        last_time_index = len(df)
        future_indices = np.arange(last_time_index + 1, last_time_index + forecast_months + 1)
        future_X = future_indices.reshape(-1, 1)
        predictions = model.predict(future_X)
        
        # Ensure non-negative predictions
        predictions = np.clip(predictions, 0, None)
        
        # Generate future month strings (assuming monthly step)
        last_month_str = sorted_history[-1]['month']
        year, month = map(int, last_month_str.split('-'))
        
        forecast_results = []
        for i, pred in enumerate(predictions):
            # Calculate next month year-month string
            month += 1
            if month > 12:
                month = 1
                year += 1
            next_month_str = f"{year}-{month:02d}"
            forecast_results.append({
                'month': next_month_str,
                'predicted_units': int(round(pred)),
                'is_forecast': True
            })
            
        # Return history + forecast details
        historical_results = [{
            'month': h['month'],
            'units_sold': h['units_sold'],
            'is_forecast': False
        } for h in sorted_history]
        
        return {
            'history': historical_results,
            'forecast': forecast_results,
            'r_squared': round(r_squared, 4),
            'trend_slope': float(model.coef_[0])
        }
