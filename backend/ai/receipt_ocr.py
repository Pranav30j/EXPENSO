import pytesseract
from PIL import Image
import cv2
import numpy as np
import re
from typing import Dict, List, Optional, Tuple
import os
from datetime import datetime
import json

class ReceiptOCR:
    def __init__(self):
        # Configure tesseract path (adjust based on your system)
        # For Windows: pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
        # For Linux/Mac: usually works without configuration
        pass
    
    def preprocess_image(self, image_path: str) -> np.ndarray:
        """Preprocess image for better OCR results"""
        # Read image
        image = cv2.imread(image_path)
        
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Apply Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Apply threshold to get binary image
        _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Morphological operations to clean up the image
        kernel = np.ones((1, 1), np.uint8)
        cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        
        return cleaned
    
    def extract_text(self, image_path: str) -> str:
        """Extract text from receipt image"""
        try:
            # Preprocess image
            processed_image = self.preprocess_image(image_path)
            
            # Use pytesseract to extract text
            text = pytesseract.image_to_string(processed_image, config='--psm 6')
            
            return text.strip()
        except Exception as e:
            print(f"Error extracting text: {e}")
            return ""
    
    def extract_amounts(self, text: str) -> List[float]:
        """Extract monetary amounts from text"""
        # Pattern to match various currency formats
        amount_patterns = [
            r'\$(\d+\.?\d*)',  # $123.45
            r'(\d+\.?\d*)\s*\$',  # 123.45 $
            r'(\d+\.?\d*)\s*USD',  # 123.45 USD
            r'Total[:\s]*\$?(\d+\.?\d*)',  # Total: $123.45
            r'Amount[:\s]*\$?(\d+\.?\d*)',  # Amount: $123.45
            r'(\d+\.?\d*)\s*dollars?',  # 123.45 dollars
        ]
        
        amounts = []
        for pattern in amount_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    amount = float(match)
                    if 0.01 <= amount <= 10000:  # Reasonable range for expenses
                        amounts.append(amount)
                except ValueError:
                    continue
        
        return amounts
    
    def extract_date(self, text: str) -> Optional[str]:
        """Extract date from receipt text"""
        date_patterns = [
            r'(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})',  # MM/DD/YYYY or DD/MM/YYYY
            r'(\d{4})[/-](\d{1,2})[/-](\d{1,2})',  # YYYY/MM/DD
            r'(\d{1,2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{2,4})',  # DD Mon YYYY
            r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2}),?\s+(\d{2,4})',  # Mon DD, YYYY
        ]
        
        month_names = {
            'jan': '01', 'feb': '02', 'mar': '03', 'apr': '04',
            'may': '05', 'jun': '06', 'jul': '07', 'aug': '08',
            'sep': '09', 'oct': '10', 'nov': '11', 'dec': '12'
        }
        
        for pattern in date_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    if len(match) == 3:
                        if match[0].isalpha():  # Month name first
                            month = month_names.get(match[0].lower(), '01')
                            day = match[1].zfill(2)
                            year = match[2]
                        elif match[1].isalpha():  # Month name in middle
                            day = match[0].zfill(2)
                            month = month_names.get(match[1].lower(), '01')
                            year = match[2]
                        else:  # Numeric date
                            if len(match[0]) == 4:  # YYYY/MM/DD
                                year = match[0]
                                month = match[1].zfill(2)
                                day = match[2].zfill(2)
                            else:  # MM/DD/YYYY or DD/MM/YYYY
                                # Assume MM/DD/YYYY format
                                month = match[0].zfill(2)
                                day = match[1].zfill(2)
                                year = match[2]
                        
                        # Validate date
                        if len(year) == 2:
                            year = '20' + year if int(year) < 50 else '19' + year
                        
                        date_str = f"{year}-{month}-{day}"
                        datetime.strptime(date_str, '%Y-%m-%d')  # Validate
                        return date_str
                except ValueError:
                    continue
        
        return None
    
    def extract_vendor(self, text: str) -> Optional[str]:
        """Extract vendor/merchant name from receipt"""
        lines = text.split('\n')
        
        # Common patterns for vendor names
        vendor_patterns = [
            r'^([A-Z][A-Z\s&]+)$',  # All caps lines
            r'^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)$',  # Title case lines
            r'^([A-Z][A-Z\s]+(?:STORE|SHOP|MARKET|RESTAURANT|CAFE))$',  # Business type indicators
        ]
        
        for line in lines[:10]:  # Check first 10 lines
            line = line.strip()
            if len(line) > 3 and len(line) < 50:  # Reasonable length
                for pattern in vendor_patterns:
                    match = re.match(pattern, line)
                    if match:
                        vendor = match.group(1).strip()
                        # Filter out common non-vendor words
                        if not any(word in vendor.lower() for word in ['receipt', 'invoice', 'total', 'date', 'time', 'thank', 'you']):
                            return vendor
        
        return None
    
    def extract_items(self, text: str) -> List[Dict]:
        """Extract individual items from receipt"""
        lines = text.split('\n')
        items = []
        
        # Pattern to match item lines with prices
        item_pattern = r'^(.+?)\s+(\$?\d+\.?\d*)$'
        
        for line in lines:
            line = line.strip()
            match = re.match(item_pattern, line)
            if match:
                item_name = match.group(1).strip()
                price_str = match.group(2).replace('$', '')
                
                try:
                    price = float(price_str)
                    if 0.01 <= price <= 1000:  # Reasonable item price range
                        items.append({
                            'name': item_name,
                            'price': price
                        })
                except ValueError:
                    continue
        
        return items
    
    def categorize_receipt(self, vendor: str, items: List[Dict]) -> str:
        """Categorize receipt based on vendor and items"""
        vendor_lower = vendor.lower() if vendor else ""
        
        # Vendor-based categorization
        if any(word in vendor_lower for word in ['restaurant', 'cafe', 'coffee', 'pizza', 'burger', 'food', 'dining']):
            return 'Food & Dining'
        elif any(word in vendor_lower for word in ['gas', 'fuel', 'station', 'uber', 'taxi', 'metro', 'bus']):
            return 'Transportation'
        elif any(word in vendor_lower for word in ['store', 'shop', 'market', 'mall', 'retail']):
            return 'Shopping'
        elif any(word in vendor_lower for word in ['pharmacy', 'drug', 'medical', 'hospital', 'clinic']):
            return 'Healthcare'
        elif any(word in vendor_lower for word in ['hotel', 'travel', 'airline', 'booking']):
            return 'Travel'
        elif any(word in vendor_lower for word in ['grocery', 'supermarket', 'food', 'fresh']):
            return 'Groceries'
        elif any(word in vendor_lower for word in ['movie', 'cinema', 'theater', 'entertainment']):
            return 'Entertainment'
        else:
            # Item-based categorization
            item_names = ' '.join([item['name'].lower() for item in items])
            if any(word in item_names for word in ['food', 'meal', 'drink', 'coffee', 'sandwich']):
                return 'Food & Dining'
            elif any(word in item_names for word in ['gas', 'fuel', 'ticket', 'fare']):
                return 'Transportation'
            elif any(word in item_names for word in ['clothing', 'shirt', 'pants', 'shoes']):
                return 'Shopping'
            else:
                return 'Other'
    
    def process_receipt(self, image_path: str) -> Dict:
        """Process receipt image and extract all relevant information"""
        try:
            # Extract text
            text = self.extract_text(image_path)
            
            if not text:
                return {
                    'success': False,
                    'error': 'No text could be extracted from the image'
                }
            
            # Extract information
            amounts = self.extract_amounts(text)
            date = self.extract_date(text)
            vendor = self.extract_vendor(text)
            items = self.extract_items(text)
            
            # Determine total amount (usually the largest amount)
            total_amount = max(amounts) if amounts else 0
            
            # Categorize receipt
            category = self.categorize_receipt(vendor, items)
            
            # Generate description
            description = f"{vendor} - Receipt" if vendor else "Receipt"
            
            return {
                'success': True,
                'amount': total_amount,
                'description': description,
                'category': category,
                'date': date or datetime.now().strftime('%Y-%m-%d'),
                'vendor': vendor,
                'items': items,
                'raw_text': text,
                'confidence': self.calculate_confidence(amounts, vendor, date)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error processing receipt: {str(e)}'
            }
    
    def calculate_confidence(self, amounts: List[float], vendor: Optional[str], date: Optional[str]) -> float:
        """Calculate confidence score for the extracted data"""
        confidence = 0.0
        
        # Amount confidence
        if amounts:
            confidence += 0.4
        
        # Vendor confidence
        if vendor:
            confidence += 0.3
        
        # Date confidence
        if date:
            confidence += 0.3
        
        return min(confidence, 1.0)
    
    def batch_process(self, image_paths: List[str]) -> List[Dict]:
        """Process multiple receipt images"""
        results = []
        for image_path in image_paths:
            result = self.process_receipt(image_path)
            results.append(result)
        return results
    
    def save_results(self, results: List[Dict], output_path: str):
        """Save processing results to JSON file"""
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)

# Example usage
if __name__ == "__main__":
    ocr = ReceiptOCR()
    
    # Process a single receipt
    result = ocr.process_receipt("sample_receipt.jpg")
    print("Processing result:", result)
    
    # Process multiple receipts
    image_paths = ["receipt1.jpg", "receipt2.jpg", "receipt3.jpg"]
    results = ocr.batch_process(image_paths)
    
    # Save results
    ocr.save_results(results, "receipt_results.json")

