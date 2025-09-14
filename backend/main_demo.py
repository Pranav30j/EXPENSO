from fastapi import FastAPI, HTTPException, Depends, status, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from typing import Optional, List
import uvicorn
import os
from datetime import datetime, date, timedelta
import jwt
from passlib.context import CryptContext

# Initialize FastAPI app
app = FastAPI(
    title="EXPENSO API",
    description="AI-powered personal expense tracker API",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://expenso.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
ALGORITHM = "HS256"

# Pydantic models
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    created_at: datetime

class ExpenseCreate(BaseModel):
    amount: float
    description: str
    category: str
    date: date
    receipt_url: Optional[str] = None

class ExpenseUpdate(BaseModel):
    amount: Optional[float] = None
    description: Optional[str] = None
    category: Optional[str] = None
    date: Optional[date] = None
    receipt_url: Optional[str] = None

class ExpenseResponse(BaseModel):
    id: str
    amount: float
    description: str
    category: str
    date: date
    receipt_url: Optional[str]
    created_at: datetime
    user_id: str

class IncomeCreate(BaseModel):
    amount: float
    source: str
    date: date

class IncomeResponse(BaseModel):
    id: str
    amount: float
    source: str
    date: date
    created_at: datetime
    user_id: str

class BudgetCreate(BaseModel):
    month: str
    limit_amount: float

class BudgetResponse(BaseModel):
    id: str
    month: str
    limit_amount: float
    created_at: datetime
    user_id: str

# Utility functions
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(hours=24)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return user_id
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Routes
@app.get("/")
async def root():
    return {"message": "EXPENSO API - AI Powered Expense Tracker"}

@app.post("/auth/register", response_model=UserResponse)
async def register(user: UserCreate):
    # For demo purposes, we'll simulate user creation
    # In a real app, you'd save to database
    hashed_password = get_password_hash(user.password)
    
    # Simulate user creation
    new_user = {
        "id": "demo-user-123",
        "name": user.name,
        "email": user.email,
        "created_at": datetime.now()
    }
    
    return UserResponse(**new_user)

@app.post("/auth/login")
async def login(user: UserLogin):
    # For demo purposes, we'll simulate login
    # In a real app, you'd verify against database
    if user.email == "demo@expenso.com" and user.password == "password":
        access_token = create_access_token(data={"sub": "demo-user-123"})
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": "demo-user-123",
                "name": "Demo User",
                "email": user.email,
                "created_at": datetime.now()
            }
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )

@app.get("/auth/me", response_model=UserResponse)
async def get_current_user(user_id: str = Depends(verify_token)):
    # For demo purposes, return demo user
    return UserResponse(
        id="demo-user-123",
        name="Demo User",
        email="demo@expenso.com",
        created_at=datetime.now()
    )

# Demo data
demo_expenses = [
    {
        "id": "1",
        "amount": 50.0,
        "description": "Coffee",
        "category": "Food & Dining",
        "date": "2024-01-15",
        "receipt_url": None,
        "created_at": datetime.now(),
        "user_id": "demo-user-123"
    },
    {
        "id": "2",
        "amount": 200.0,
        "description": "Groceries",
        "category": "Groceries",
        "date": "2024-01-16",
        "receipt_url": None,
        "created_at": datetime.now(),
        "user_id": "demo-user-123"
    },
    {
        "id": "3",
        "amount": 100.0,
        "description": "Gas",
        "category": "Transportation",
        "date": "2024-01-17",
        "receipt_url": None,
        "created_at": datetime.now(),
        "user_id": "demo-user-123"
    }
]

demo_income = [
    {
        "id": "1",
        "amount": 3000.0,
        "source": "Salary",
        "date": "2024-01-01",
        "created_at": datetime.now(),
        "user_id": "demo-user-123"
    }
]

# Expense routes
@app.post("/expenses", response_model=ExpenseResponse)
async def create_expense(expense: ExpenseCreate, user_id: str = Depends(verify_token)):
    new_expense = {
        "id": str(len(demo_expenses) + 1),
        "amount": expense.amount,
        "description": expense.description,
        "category": expense.category,
        "date": expense.date,
        "receipt_url": expense.receipt_url,
        "created_at": datetime.now(),
        "user_id": user_id
    }
    demo_expenses.append(new_expense)
    return ExpenseResponse(**new_expense)

@app.get("/expenses", response_model=List[ExpenseResponse])
async def get_expenses(
    skip: int = 0,
    limit: int = 100,
    user_id: str = Depends(verify_token)
):
    return [ExpenseResponse(**expense) for expense in demo_expenses[skip:skip+limit]]

@app.put("/expenses/{expense_id}", response_model=ExpenseResponse)
async def update_expense(
    expense_id: str,
    expense: ExpenseUpdate,
    user_id: str = Depends(verify_token)
):
    for i, exp in enumerate(demo_expenses):
        if exp["id"] == expense_id:
            update_data = {k: v for k, v in expense.dict().items() if v is not None}
            demo_expenses[i].update(update_data)
            return ExpenseResponse(**demo_expenses[i])
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Expense not found"
    )

@app.delete("/expenses/{expense_id}")
async def delete_expense(expense_id: str, user_id: str = Depends(verify_token)):
    for i, exp in enumerate(demo_expenses):
        if exp["id"] == expense_id:
            del demo_expenses[i]
            return {"message": "Expense deleted successfully"}
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Expense not found"
    )

# Income routes
@app.post("/income", response_model=IncomeResponse)
async def create_income(income: IncomeCreate, user_id: str = Depends(verify_token)):
    new_income = {
        "id": str(len(demo_income) + 1),
        "amount": income.amount,
        "source": income.source,
        "date": income.date,
        "created_at": datetime.now(),
        "user_id": user_id
    }
    demo_income.append(new_income)
    return IncomeResponse(**new_income)

@app.get("/income", response_model=List[IncomeResponse])
async def get_income(
    skip: int = 0,
    limit: int = 100,
    user_id: str = Depends(verify_token)
):
    return [IncomeResponse(**income) for income in demo_income[skip:skip+limit]]

# Dashboard analytics
@app.get("/dashboard/stats")
async def get_dashboard_stats(user_id: str = Depends(verify_token)):
    total_expenses = sum(expense["amount"] for expense in demo_expenses)
    total_income = sum(income["amount"] for income in demo_income)
    balance = total_income - total_expenses
    
    # Category breakdown
    category_totals = {}
    for expense in demo_expenses:
        category_totals[expense["category"]] = category_totals.get(expense["category"], 0) + expense["amount"]
    
    return {
        "total_income": total_income,
        "total_expenses": total_expenses,
        "balance": balance,
        "category_breakdown": category_totals,
        "expense_count": len(demo_expenses),
        "income_count": len(demo_income)
    }

# AI Endpoints (simplified for demo)
@app.post("/ai/categorize")
async def categorize_expense(description: str, user_id: str = Depends(verify_token)):
    # Simple categorization logic for demo
    categories = {
        "coffee": "Food & Dining",
        "restaurant": "Food & Dining",
        "food": "Food & Dining",
        "gas": "Transportation",
        "uber": "Transportation",
        "taxi": "Transportation",
        "grocery": "Groceries",
        "supermarket": "Groceries",
        "rent": "Bills & Utilities",
        "electric": "Bills & Utilities",
        "movie": "Entertainment",
        "cinema": "Entertainment"
    }
    
    description_lower = description.lower()
    predicted_category = "Other"
    
    for keyword, category in categories.items():
        if keyword in description_lower:
            predicted_category = category
            break
    
    return {
        "description": description,
        "predicted_category": predicted_category,
        "confidence": 0.85
    }

@app.post("/ai/predict")
async def predict_expenses(user_id: str = Depends(verify_token)):
    total_expenses = sum(expense["amount"] for expense in demo_expenses)
    predicted_amount = total_expenses * 1.1  # Simple prediction
    
    return {
        "predicted_amount": predicted_amount,
        "confidence": 0.75,
        "current_month_total": total_expenses,
        "trend": "increasing",
        "trend_percentage": 10.0
    }

@app.post("/ai/chat")
async def chat_with_ai(question: str, user_id: str = Depends(verify_token)):
    # Simple demo response
    responses = {
        "how much": f"You've spent ${sum(exp['amount'] for exp in demo_expenses):.2f} total.",
        "food": f"You've spent ${sum(exp['amount'] for exp in demo_expenses if 'Food' in exp['category']):.2f} on food.",
        "category": "Your top spending category is Food & Dining.",
        "budget": "You're currently within your budget limits."
    }
    
    question_lower = question.lower()
    response = "I can help you analyze your expenses. Try asking about spending amounts, categories, or budgets."
    
    for keyword, resp in responses.items():
        if keyword in question_lower:
            response = resp
            break
    
    return {
        "question": question,
        "response": response,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/ai/insights")
async def get_ai_insights(user_id: str = Depends(verify_token)):
    total_expenses = sum(expense["amount"] for expense in demo_expenses)
    
    return {
        "insights": [
            f"You've spent a total of ${total_expenses:.2f} across {len(demo_expenses)} transactions.",
            "Your biggest expense category is Food & Dining.",
            "Great job! Your spending is well-controlled this month."
        ],
        "suggestions": [
            {
                "type": "tip",
                "title": "Track Small Expenses",
                "description": "Consider tracking small daily expenses to get a complete picture.",
                "action": "Add coffee and snack expenses"
            }
        ],
        "stats": {
            "total_expenses": total_expenses,
            "total_income": sum(income["amount"] for income in demo_income),
            "top_category": "Food & Dining",
            "recent_trend": 0.05
        },
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

