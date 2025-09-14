import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
import joblib
import os
from typing import List, Dict
import re

class ExpenseCategorizer:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
        self.classifier = MultinomialNB()
        self.categories = [
            'Food & Dining',
            'Transportation',
            'Shopping',
            'Bills & Utilities',
            'Entertainment',
            'Healthcare',
            'Travel',
            'Education',
            'Groceries',
            'Other'
        ]
        self.model_path = 'models/expense_categorizer.pkl'
        self.vectorizer_path = 'models/vectorizer.pkl'
        
    def preprocess_text(self, text: str) -> str:
        """Clean and preprocess text for better categorization"""
        text = text.lower()
        # Remove special characters and numbers
        text = re.sub(r'[^a-zA-Z\s]', '', text)
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        return text
    
    def create_training_data(self) -> pd.DataFrame:
        """Create synthetic training data for expense categorization"""
        training_data = [
            # Food & Dining
            ("restaurant dinner", "Food & Dining"),
            ("coffee shop", "Food & Dining"),
            ("pizza delivery", "Food & Dining"),
            ("lunch with friends", "Food & Dining"),
            ("fast food", "Food & Dining"),
            ("cafe breakfast", "Food & Dining"),
            ("dinner at hotel", "Food & Dining"),
            ("food truck", "Food & Dining"),
            
            # Transportation
            ("uber ride", "Transportation"),
            ("gas station", "Transportation"),
            ("bus fare", "Transportation"),
            ("taxi", "Transportation"),
            ("metro card", "Transportation"),
            ("parking fee", "Transportation"),
            ("car maintenance", "Transportation"),
            ("flight ticket", "Transportation"),
            
            # Shopping
            ("clothing store", "Shopping"),
            ("electronics", "Shopping"),
            ("online purchase", "Shopping"),
            ("department store", "Shopping"),
            ("shoes", "Shopping"),
            ("accessories", "Shopping"),
            ("gift shop", "Shopping"),
            ("bookstore", "Shopping"),
            
            # Bills & Utilities
            ("electric bill", "Bills & Utilities"),
            ("water bill", "Bills & Utilities"),
            ("internet service", "Bills & Utilities"),
            ("phone bill", "Bills & Utilities"),
            ("rent payment", "Bills & Utilities"),
            ("insurance premium", "Bills & Utilities"),
            ("credit card payment", "Bills & Utilities"),
            ("loan payment", "Bills & Utilities"),
            
            # Entertainment
            ("movie theater", "Entertainment"),
            ("concert ticket", "Entertainment"),
            ("streaming service", "Entertainment"),
            ("gaming", "Entertainment"),
            ("sports event", "Entertainment"),
            ("theater show", "Entertainment"),
            ("amusement park", "Entertainment"),
            ("bowling", "Entertainment"),
            
            # Healthcare
            ("doctor visit", "Healthcare"),
            ("pharmacy", "Healthcare"),
            ("hospital bill", "Healthcare"),
            ("dental checkup", "Healthcare"),
            ("prescription", "Healthcare"),
            ("medical test", "Healthcare"),
            ("health insurance", "Healthcare"),
            ("therapy session", "Healthcare"),
            
            # Travel
            ("hotel booking", "Travel"),
            ("vacation rental", "Travel"),
            ("travel insurance", "Travel"),
            ("sightseeing", "Travel"),
            ("tour guide", "Travel"),
            ("travel agency", "Travel"),
            ("cruise", "Travel"),
            ("resort", "Travel"),
            
            # Education
            ("tuition fee", "Education"),
            ("textbook", "Education"),
            ("online course", "Education"),
            ("school supplies", "Education"),
            ("training workshop", "Education"),
            ("certification", "Education"),
            ("library fee", "Education"),
            ("exam fee", "Education"),
            
            # Groceries
            ("supermarket", "Groceries"),
            ("grocery store", "Groceries"),
            ("farmers market", "Groceries"),
            ("organic food", "Groceries"),
            ("food delivery", "Groceries"),
            ("wholesale store", "Groceries"),
            ("bakery", "Groceries"),
            ("butcher shop", "Groceries"),
            
            # Other
            ("atm withdrawal", "Other"),
            ("bank fee", "Other"),
            ("charity donation", "Other"),
            ("subscription", "Other"),
            ("membership fee", "Other"),
            ("service charge", "Other"),
            ("late fee", "Other"),
            ("miscellaneous", "Other"),
        ]
        
        df = pd.DataFrame(training_data, columns=['description', 'category'])
        df['description'] = df['description'].apply(self.preprocess_text)
        return df
    
    def train_model(self):
        """Train the expense categorization model"""
        # Create training data
        df = self.create_training_data()
        
        # Prepare features and labels
        X = df['description']
        y = df['category']
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Vectorize text
        X_train_vectorized = self.vectorizer.fit_transform(X_train)
        X_test_vectorized = self.vectorizer.transform(X_test)
        
        # Train classifier
        self.classifier.fit(X_train_vectorized, y_train)
        
        # Evaluate model
        y_pred = self.classifier.predict(X_test_vectorized)
        accuracy = accuracy_score(y_test, y_pred)
        
        print(f"Model accuracy: {accuracy:.2f}")
        print("\nClassification Report:")
        print(classification_report(y_test, y_pred))
        
        # Save model
        os.makedirs('models', exist_ok=True)
        joblib.dump(self.classifier, self.model_path)
        joblib.dump(self.vectorizer, self.vectorizer_path)
        
        return accuracy
    
    def load_model(self):
        """Load pre-trained model"""
        if os.path.exists(self.model_path) and os.path.exists(self.vectorizer_path):
            self.classifier = joblib.load(self.model_path)
            self.vectorizer = joblib.load(self.vectorizer_path)
            return True
        return False
    
    def categorize_expense(self, description: str) -> Dict[str, float]:
        """Categorize a single expense description"""
        if not self.load_model():
            # Train model if not exists
            self.train_model()
        
        # Preprocess description
        processed_desc = self.preprocess_text(description)
        
        # Vectorize
        X = self.vectorizer.transform([processed_desc])
        
        # Predict probabilities
        probabilities = self.classifier.predict_proba(X)[0]
        
        # Create result dictionary
        result = {}
        for i, category in enumerate(self.categories):
            result[category] = float(probabilities[i])
        
        return result
    
    def get_top_category(self, description: str) -> str:
        """Get the most likely category for an expense"""
        probabilities = self.categorize_expense(description)
        return max(probabilities, key=probabilities.get)
    
    def get_categories_with_confidence(self, description: str, threshold: float = 0.1) -> List[Dict]:
        """Get categories with confidence above threshold"""
        probabilities = self.categorize_expense(description)
        
        results = []
        for category, confidence in probabilities.items():
            if confidence >= threshold:
                results.append({
                    'category': category,
                    'confidence': confidence
                })
        
        # Sort by confidence
        results.sort(key=lambda x: x['confidence'], reverse=True)
        return results

# Example usage and testing
if __name__ == "__main__":
    categorizer = ExpenseCategorizer()
    
    # Train model
    print("Training expense categorization model...")
    accuracy = categorizer.train_model()
    
    # Test with sample descriptions
    test_descriptions = [
        "Starbucks coffee",
        "Uber ride to airport",
        "Amazon purchase",
        "Electric bill payment",
        "Movie tickets",
        "Doctor visit",
        "Hotel booking",
        "University tuition",
        "Whole Foods groceries",
        "ATM withdrawal"
    ]
    
    print("\nTesting categorization:")
    for desc in test_descriptions:
        top_category = categorizer.get_top_category(desc)
        probabilities = categorizer.categorize_expense(desc)
        print(f"'{desc}' -> {top_category} (confidence: {probabilities[top_category]:.2f})")

