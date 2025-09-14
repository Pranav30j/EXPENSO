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
import prisma
from prisma import Prisma
from ai.expense_categorizer import ExpenseCategorizer
from ai.expense_predictor import ExpensePredictor
from ai.receipt_ocr import ReceiptOCR
from ai.chatbot import ExpenseChatbot
from contextlib import asynccontextmanager

# Database
prisma_client = Prisma()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await prisma_client.connect()
    yield
    # Shutdown
    await prisma_client.disconnect()

# Initialize FastAPI app
app = FastAPI(
    title="EXPENSO API",
    description="AI-powered personal expense tracker API",
    version="1.0.0",
    lifespan=lifespan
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

# Database
prisma_client = Prisma()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await prisma_client.connect()
    yield
    # Shutdown
    await prisma_client.disconnect()

# JWT settings
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
ALGORITHM = "HS256"

# AI Models
categorizer = ExpenseCategorizer()
predictor = ExpensePredictor()
ocr = ReceiptOCR()
chatbot = ExpenseChatbot()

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
    # Check if user already exists
    existing_user = await prisma_client.user.find_unique(where={"email": user.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create new user
    hashed_password = get_password_hash(user.password)
    new_user = await prisma_client.user.create(
        data={
            "name": user.name,
            "email": user.email,
            "password_hash": hashed_password,
        }
    )
    
    return UserResponse(
        id=new_user.id,
        name=new_user.name,
        email=new_user.email,
        created_at=new_user.created_at
    )

@app.post("/auth/login")
async def login(user: UserLogin):
    # Find user
    db_user = await prisma_client.user.find_unique(where={"email": user.email})
    if not db_user or not verify_password(user.password, db_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    # Create access token
    access_token = create_access_token(data={"sub": db_user.id})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": UserResponse(
            id=db_user.id,
            name=db_user.name,
            email=db_user.email,
            created_at=db_user.created_at
        )
    }

@app.get("/auth/me", response_model=UserResponse)
async def get_current_user(user_id: str = Depends(verify_token)):
    user = await prisma_client.user.find_unique(where={"id": user_id})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        created_at=user.created_at
    )

# Expense routes
@app.post("/expenses", response_model=ExpenseResponse)
async def create_expense(expense: ExpenseCreate, user_id: str = Depends(verify_token)):
    new_expense = await prisma_client.expense.create(
        data={
            "amount": expense.amount,
            "description": expense.description,
            "category": expense.category,
            "date": expense.date,
            "receipt_url": expense.receipt_url,
            "user_id": user_id,
        }
    )
    
    return ExpenseResponse(
        id=new_expense.id,
        amount=new_expense.amount,
        description=new_expense.description,
        category=new_expense.category,
        date=new_expense.date,
        receipt_url=new_expense.receipt_url,
        created_at=new_expense.created_at,
        user_id=new_expense.user_id
    )

@app.get("/expenses", response_model=List[ExpenseResponse])
async def get_expenses(
    skip: int = 0,
    limit: int = 100,
    user_id: str = Depends(verify_token)
):
    expenses = await prisma_client.expense.find_many(
        where={"user_id": user_id},
        skip=skip,
        take=limit,
        order_by={"created_at": "desc"}
    )
    
    return [
        ExpenseResponse(
            id=expense.id,
            amount=expense.amount,
            description=expense.description,
            category=expense.category,
            date=expense.date,
            receipt_url=expense.receipt_url,
            created_at=expense.created_at,
            user_id=expense.user_id
        )
        for expense in expenses
    ]

@app.put("/expenses/{expense_id}", response_model=ExpenseResponse)
async def update_expense(
    expense_id: str,
    expense: ExpenseUpdate,
    user_id: str = Depends(verify_token)
):
    # Check if expense exists and belongs to user
    existing_expense = await prisma_client.expense.find_first(
        where={"id": expense_id, "user_id": user_id}
    )
    if not existing_expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found"
        )
    
    # Update expense
    update_data = {k: v for k, v in expense.dict().items() if v is not None}
    updated_expense = await prisma_client.expense.update(
        where={"id": expense_id},
        data=update_data
    )
    
    return ExpenseResponse(
        id=updated_expense.id,
        amount=updated_expense.amount,
        description=updated_expense.description,
        category=updated_expense.category,
        date=updated_expense.date,
        receipt_url=updated_expense.receipt_url,
        created_at=updated_expense.created_at,
        user_id=updated_expense.user_id
    )

@app.delete("/expenses/{expense_id}")
async def delete_expense(expense_id: str, user_id: str = Depends(verify_token)):
    # Check if expense exists and belongs to user
    existing_expense = await prisma_client.expense.find_first(
        where={"id": expense_id, "user_id": user_id}
    )
    if not existing_expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found"
        )
    
    await prisma_client.expense.delete(where={"id": expense_id})
    return {"message": "Expense deleted successfully"}

# Income routes
@app.post("/income", response_model=IncomeResponse)
async def create_income(income: IncomeCreate, user_id: str = Depends(verify_token)):
    new_income = await prisma_client.income.create(
        data={
            "amount": income.amount,
            "source": income.source,
            "date": income.date,
            "user_id": user_id,
        }
    )
    
    return IncomeResponse(
        id=new_income.id,
        amount=new_income.amount,
        source=new_income.source,
        date=new_income.date,
        created_at=new_income.created_at,
        user_id=new_income.user_id
    )

@app.get("/income", response_model=List[IncomeResponse])
async def get_income(
    skip: int = 0,
    limit: int = 100,
    user_id: str = Depends(verify_token)
):
    income_records = await prisma_client.income.find_many(
        where={"user_id": user_id},
        skip=skip,
        take=limit,
        order_by={"created_at": "desc"}
    )
    
    return [
        IncomeResponse(
            id=income.id,
            amount=income.amount,
            source=income.source,
            date=income.date,
            created_at=income.created_at,
            user_id=income.user_id
        )
        for income in income_records
    ]

# Budget routes
@app.post("/budgets", response_model=BudgetResponse)
async def create_budget(budget: BudgetCreate, user_id: str = Depends(verify_token)):
    new_budget = await prisma_client.budget.create(
        data={
            "month": budget.month,
            "limit_amount": budget.limit_amount,
            "user_id": user_id,
        }
    )
    
    return BudgetResponse(
        id=new_budget.id,
        month=new_budget.month,
        limit_amount=new_budget.limit_amount,
        created_at=new_budget.created_at,
        user_id=new_budget.user_id
    )

@app.get("/budgets", response_model=List[BudgetResponse])
async def get_budgets(user_id: str = Depends(verify_token)):
    budgets = await prisma_client.budget.find_many(
        where={"user_id": user_id},
        order_by={"created_at": "desc"}
    )
    
    return [
        BudgetResponse(
            id=budget.id,
            month=budget.month,
            limit_amount=budget.limit_amount,
            created_at=budget.created_at,
            user_id=budget.user_id
        )
        for budget in budgets
    ]

# Dashboard analytics
@app.get("/dashboard/stats")
async def get_dashboard_stats(user_id: str = Depends(verify_token)):
    # Get current month's data
    current_month = datetime.now().strftime("%Y-%m")
    
    # Total expenses this month
    monthly_expenses = await prisma_client.expense.find_many(
        where={
            "user_id": user_id,
            "date": {
                "gte": f"{current_month}-01",
                "lt": f"{current_month}-32"
            }
        }
    )
    
    # Total income this month
    monthly_income = await prisma_client.income.find_many(
        where={
            "user_id": user_id,
            "date": {
                "gte": f"{current_month}-01",
                "lt": f"{current_month}-32"
            }
        }
    )
    
    # Calculate totals
    total_expenses = sum(expense.amount for expense in monthly_expenses)
    total_income = sum(income.amount for income in monthly_income)
    balance = total_income - total_expenses
    
    # Category breakdown
    category_totals = {}
    for expense in monthly_expenses:
        category_totals[expense.category] = category_totals.get(expense.category, 0) + expense.amount
    
    return {
        "total_income": total_income,
        "total_expenses": total_expenses,
        "balance": balance,
        "category_breakdown": category_totals,
        "expense_count": len(monthly_expenses),
        "income_count": len(monthly_income)
    }

# AI Endpoints
@app.post("/ai/categorize")
async def categorize_expense(description: str, user_id: str = Depends(verify_token)):
    """Categorize expense description using AI"""
    try:
        categories = categorizer.categorize_expense(description)
        top_category = categorizer.get_top_category(description)
        
        return {
            "description": description,
            "predicted_category": top_category,
            "all_categories": categories,
            "confidence": categories[top_category]
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error categorizing expense: {str(e)}"
        )

@app.post("/ai/predict")
async def predict_expenses(user_id: str = Depends(verify_token)):
    """Predict next month's expenses using AI"""
    try:
        # Get user's expense history
        expenses = await prisma_client.expense.find_many(
            where={"user_id": user_id},
            order_by={"date": "desc"}
        )
        
        # Convert to list of dicts
        expense_data = [
            {
                "amount": exp.amount,
                "date": exp.date.isoformat(),
                "description": exp.description,
                "category": exp.category
            }
            for exp in expenses
        ]
        
        # Make prediction
        prediction = predictor.predict_next_month(expense_data)
        
        return prediction
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error predicting expenses: {str(e)}"
        )

@app.post("/ai/ocr")
async def process_receipt(file: UploadFile = File(...), user_id: str = Depends(verify_token)):
    """Process receipt image using OCR"""
    try:
        # Save uploaded file temporarily
        temp_path = f"temp_{file.filename}"
        with open(temp_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Process receipt
        result = ocr.process_receipt(temp_path)
        
        # Clean up temp file
        os.remove(temp_path)
        
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing receipt: {str(e)}"
        )

@app.post("/ai/chat")
async def chat_with_ai(question: str, user_id: str = Depends(verify_token)):
    """Chat with AI assistant about financial data"""
    try:
        # Get user's financial data
        expenses = await prisma_client.expense.find_many(
            where={"user_id": user_id},
            order_by={"date": "desc"}
        )
        
        income = await prisma_client.income.find_many(
            where={"user_id": user_id},
            order_by={"date": "desc"}
        )
        
        budgets = await prisma_client.budget.find_many(
            where={"user_id": user_id},
            order_by={"created_at": "desc"}
        )
        
        # Convert to list of dicts
        expense_data = [
            {
                "amount": exp.amount,
                "date": exp.date.isoformat(),
                "description": exp.description,
                "category": exp.category
            }
            for exp in expenses
        ]
        
        income_data = [
            {
                "amount": inc.amount,
                "date": inc.date.isoformat(),
                "source": inc.source
            }
            for inc in income
        ]
        
        budget_data = [
            {
                "month": budget.month,
                "limit_amount": budget.limit_amount
            }
            for budget in budgets
        ]
        
        # Get AI response
        response = chatbot.answer_question(question, expense_data, income_data, budget_data)
        
        return {
            "question": question,
            "response": response,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing chat request: {str(e)}"
        )

@app.get("/ai/insights")
async def get_ai_insights(user_id: str = Depends(verify_token)):
    """Get AI-generated financial insights"""
    try:
        # Get user's financial data
        expenses = await prisma_client.expense.find_many(
            where={"user_id": user_id},
            order_by={"date": "desc"}
        )
        
        income = await prisma_client.income.find_many(
            where={"user_id": user_id},
            order_by={"date": "desc"}
        )
        
        budgets = await prisma_client.budget.find_many(
            where={"user_id": user_id},
            order_by={"created_at": "desc"}
        )
        
        # Convert to list of dicts
        expense_data = [
            {
                "amount": exp.amount,
                "date": exp.date.isoformat(),
                "description": exp.description,
                "category": exp.category
            }
            for exp in expenses
        ]
        
        income_data = [
            {
                "amount": inc.amount,
                "date": inc.date.isoformat(),
                "source": inc.source
            }
            for inc in income
        ]
        
        budget_data = [
            {
                "month": budget.month,
                "limit_amount": budget.limit_amount
            }
            for budget in budgets
        ]
        
        # Generate insights
        insights = chatbot.generate_insights(expense_data, income_data, budget_data)
        suggestions = chatbot.suggest_actions(expense_data, income_data, budget_data)
        stats = chatbot.get_quick_stats(expense_data, income_data, budget_data)
        
        return {
            "insights": insights,
            "suggestions": suggestions,
            "stats": stats,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating insights: {str(e)}"
        )

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
