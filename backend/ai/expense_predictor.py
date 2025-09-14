import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error
import joblib
import os
from typing import List, Dict, Tuple
from datetime import datetime, timedelta
import calendar

class ExpensePredictor:
    def __init__(self):
        self.model = LinearRegression()
        self.scaler = StandardScaler()
        self.model_path = 'models/expense_predictor.pkl'
        self.scaler_path = 'models/expense_scaler.pkl'
        
    def create_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create features for expense prediction"""
        df = df.copy()
        
        # Convert date to datetime
        df['date'] = pd.to_datetime(df['date'])
        
        # Extract time features
        df['year'] = df['date'].dt.year
        df['month'] = df['date'].dt.month
        df['day'] = df['date'].dt.day
        df['day_of_week'] = df['date'].dt.dayofweek
        df['day_of_month'] = df['date'].dt.day
        df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
        df['is_month_end'] = df['day_of_month'].apply(lambda x: 1 if x >= 25 else 0)
        
        # Create monthly aggregations
        monthly_data = df.groupby(['year', 'month']).agg({
            'amount': ['sum', 'mean', 'count', 'std'],
            'day': 'count'
        }).reset_index()
        
        monthly_data.columns = ['year', 'month', 'total_amount', 'avg_amount', 'expense_count', 'amount_std', 'days_in_month']
        monthly_data['amount_std'] = monthly_data['amount_std'].fillna(0)
        
        # Add previous month features
        monthly_data['prev_month_total'] = monthly_data['total_amount'].shift(1)
        monthly_data['prev_month_avg'] = monthly_data['avg_amount'].shift(1)
        monthly_data['prev_month_count'] = monthly_data['expense_count'].shift(1)
        
        # Add trend features
        monthly_data['amount_trend'] = monthly_data['total_amount'].pct_change()
        monthly_data['count_trend'] = monthly_data['expense_count'].pct_change()
        
        # Fill NaN values
        monthly_data = monthly_data.fillna(0)
        
        return monthly_data
    
    def prepare_training_data(self, expenses: List[Dict]) -> Tuple[np.ndarray, np.ndarray]:
        """Prepare training data from expense records"""
        if not expenses:
            # Return dummy data if no expenses
            return np.array([[0, 0, 0, 0, 0, 0, 0, 0, 0, 0]]), np.array([0])
        
        df = pd.DataFrame(expenses)
        monthly_data = self.create_features(df)
        
        if len(monthly_data) < 2:
            # Need at least 2 months of data
            return np.array([[0, 0, 0, 0, 0, 0, 0, 0, 0, 0]]), np.array([0])
        
        # Features for prediction
        feature_columns = [
            'month', 'total_amount', 'avg_amount', 'expense_count',
            'prev_month_total', 'prev_month_avg', 'prev_month_count',
            'amount_trend', 'count_trend', 'is_weekend'
        ]
        
        X = monthly_data[feature_columns].values
        y = monthly_data['total_amount'].values
        
        return X, y
    
    def train_model(self, expenses: List[Dict]):
        """Train the expense prediction model"""
        X, y = self.prepare_training_data(expenses)
        
        if len(X) < 2:
            print("Insufficient data for training. Need at least 2 months of expense data.")
            return False
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train model
        self.model.fit(X_scaled, y)
        
        # Evaluate model
        y_pred = self.model.predict(X_scaled)
        mae = mean_absolute_error(y, y_pred)
        mse = mean_squared_error(y, y_pred)
        
        print(f"Model trained successfully!")
        print(f"Mean Absolute Error: ${mae:.2f}")
        print(f"Mean Squared Error: ${mse:.2f}")
        print(f"Root Mean Squared Error: ${np.sqrt(mse):.2f}")
        
        # Save model
        os.makedirs('models', exist_ok=True)
        joblib.dump(self.model, self.model_path)
        joblib.dump(self.scaler, self.scaler_path)
        
        return True
    
    def load_model(self):
        """Load pre-trained model"""
        if os.path.exists(self.model_path) and os.path.exists(self.scaler_path):
            self.model = joblib.load(self.model_path)
            self.scaler = joblib.load(self.scaler_path)
            return True
        return False
    
    def predict_next_month(self, expenses: List[Dict]) -> Dict:
        """Predict next month's expenses"""
        if not self.load_model():
            # Train model if not exists
            if not self.train_model(expenses):
                return {
                    'predicted_amount': 0,
                    'confidence': 0,
                    'message': 'Insufficient data for prediction'
                }
        
        # Get current month data for prediction
        current_month = datetime.now().month
        current_year = datetime.now().year
        
        # Filter current month expenses
        current_month_expenses = [
            exp for exp in expenses 
            if datetime.fromisoformat(str(exp['date'])).month == current_month
            and datetime.fromisoformat(str(exp['date'])).year == current_year
        ]
        
        if not current_month_expenses:
            return {
                'predicted_amount': 0,
                'confidence': 0,
                'message': 'No expenses found for current month'
            }
        
        # Calculate current month features
        current_total = sum(exp['amount'] for exp in current_month_expenses)
        current_avg = current_total / len(current_month_expenses)
        current_count = len(current_month_expenses)
        
        # Get previous month data
        prev_month = current_month - 1 if current_month > 1 else 12
        prev_year = current_year if current_month > 1 else current_year - 1
        
        prev_month_expenses = [
            exp for exp in expenses 
            if datetime.fromisoformat(str(exp['date'])).month == prev_month
            and datetime.fromisoformat(str(exp['date'])).year == prev_year
        ]
        
        prev_total = sum(exp['amount'] for exp in prev_month_expenses) if prev_month_expenses else 0
        prev_avg = prev_total / len(prev_month_expenses) if prev_month_expenses else 0
        prev_count = len(prev_month_expenses)
        
        # Calculate trends
        amount_trend = (current_total - prev_total) / prev_total if prev_total > 0 else 0
        count_trend = (current_count - prev_count) / prev_count if prev_count > 0 else 0
        
        # Prepare features for prediction
        features = np.array([[
            current_month,
            current_total,
            current_avg,
            current_count,
            prev_total,
            prev_avg,
            prev_count,
            amount_trend,
            count_trend,
            0  # is_weekend (not applicable for monthly prediction)
        ]])
        
        # Scale features
        features_scaled = self.scaler.transform(features)
        
        # Make prediction
        predicted_amount = self.model.predict(features_scaled)[0]
        
        # Calculate confidence based on data quality
        confidence = min(0.9, max(0.3, len(expenses) / 100))  # More data = higher confidence
        
        return {
            'predicted_amount': float(predicted_amount),
            'confidence': float(confidence),
            'current_month_total': current_total,
            'previous_month_total': prev_total,
            'trend': 'increasing' if amount_trend > 0 else 'decreasing',
            'trend_percentage': float(amount_trend * 100)
        }
    
    def predict_multiple_months(self, expenses: List[Dict], months: int = 3) -> List[Dict]:
        """Predict expenses for multiple months ahead"""
        predictions = []
        
        for i in range(1, months + 1):
            # Simulate adding predicted expenses to the dataset
            simulated_expenses = expenses.copy()
            
            # Add predicted expenses for previous months
            for j in range(i):
                future_date = datetime.now() + timedelta(days=30 * (j + 1))
                predicted_amount = self.predict_next_month(simulated_expenses)['predicted_amount']
                
                # Add simulated expense
                simulated_expenses.append({
                    'amount': predicted_amount / 10,  # Distribute across days
                    'date': future_date,
                    'description': f'Predicted expense {j+1}',
                    'category': 'Other'
                })
            
            # Predict for this month
            prediction = self.predict_next_month(simulated_expenses)
            prediction['month'] = i
            predictions.append(prediction)
        
        return predictions
    
    def get_spending_insights(self, expenses: List[Dict]) -> Dict:
        """Generate spending insights and recommendations"""
        if not expenses:
            return {
                'message': 'No expense data available for insights',
                'recommendations': []
            }
        
        df = pd.DataFrame(expenses)
        df['date'] = pd.to_datetime(df['date'])
        
        # Monthly analysis
        monthly_totals = df.groupby(df['date'].dt.to_period('M'))['amount'].sum()
        
        # Category analysis
        category_totals = df.groupby('category')['amount'].sum().sort_values(ascending=False)
        
        # Trend analysis
        if len(monthly_totals) >= 2:
            recent_trend = (monthly_totals.iloc[-1] - monthly_totals.iloc[-2]) / monthly_totals.iloc[-2]
        else:
            recent_trend = 0
        
        # Generate recommendations
        recommendations = []
        
        if recent_trend > 0.2:  # 20% increase
            recommendations.append({
                'type': 'warning',
                'message': f'Your spending increased by {recent_trend*100:.1f}% this month. Consider reviewing your budget.',
                'action': 'Review recent expenses and identify areas to cut back'
            })
        
        # Top spending category recommendation
        if len(category_totals) > 0:
            top_category = category_totals.index[0]
            top_amount = category_totals.iloc[0]
            total_spending = category_totals.sum()
            percentage = (top_amount / total_spending) * 100
            
            if percentage > 40:
                recommendations.append({
                    'type': 'info',
                    'message': f'You spend {percentage:.1f}% of your budget on {top_category}. Consider if this aligns with your financial goals.',
                    'action': f'Review {top_category} expenses and set a monthly limit'
                })
        
        # Weekend spending analysis
        df['is_weekend'] = df['date'].dt.dayofweek.isin([5, 6])
        weekend_spending = df[df['is_weekend']]['amount'].sum()
        weekday_spending = df[~df['is_weekend']]['amount'].sum()
        
        if weekend_spending > weekday_spending * 1.5:
            recommendations.append({
                'type': 'tip',
                'message': 'You spend significantly more on weekends. Consider planning weekend activities with a budget.',
                'action': 'Set a weekend spending limit'
            })
        
        return {
            'total_expenses': float(df['amount'].sum()),
            'average_monthly': float(monthly_totals.mean()) if len(monthly_totals) > 0 else 0,
            'top_category': category_totals.index[0] if len(category_totals) > 0 else 'N/A',
            'recent_trend': float(recent_trend),
            'recommendations': recommendations,
            'monthly_breakdown': {
                month: float(amount) for month, amount in monthly_totals.items()
            }
        }

# Example usage
if __name__ == "__main__":
    predictor = ExpensePredictor()
    
    # Sample expense data
    sample_expenses = [
        {'amount': 50.0, 'date': '2024-01-15', 'description': 'Coffee', 'category': 'Food'},
        {'amount': 200.0, 'date': '2024-01-20', 'description': 'Groceries', 'category': 'Food'},
        {'amount': 100.0, 'date': '2024-02-10', 'description': 'Gas', 'category': 'Transportation'},
        {'amount': 300.0, 'date': '2024-02-15', 'description': 'Rent', 'category': 'Housing'},
    ]
    
    # Train model
    predictor.train_model(sample_expenses)
    
    # Make prediction
    prediction = predictor.predict_next_month(sample_expenses)
    print("Next month prediction:", prediction)
    
    # Get insights
    insights = predictor.get_spending_insights(sample_expenses)
    print("Spending insights:", insights)
