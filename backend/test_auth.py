#!/usr/bin/env python3

import asyncio
import prisma
from prisma import Prisma
from passlib.context import CryptContext
import jwt
from datetime import datetime, timedelta

# Initialize
prisma_client = Prisma()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

SECRET_KEY = "your-secret-key-here"
ALGORITHM = "HS256"

async def create_test_user():
    """Create a test user for login testing"""
    try:
        # Check if user already exists
        existing_user = await prisma_client.user.find_unique(where={"email": "test@example.com"})
        if existing_user:
            print("Test user already exists!")
            return existing_user
        
        # Create new user
        hashed_password = pwd_context.hash("test123")
        new_user = await prisma_client.user.create(
            data={
                "name": "Test User",
                "email": "test@example.com",
                "password_hash": hashed_password,
            }
        )
        
        print(f"Created test user: {new_user.name} ({new_user.email})")
        return new_user
        
    except Exception as e:
        print(f"Error creating user: {e}")
        return None

async def test_login():
    """Test login functionality"""
    try:
        # Find user
        db_user = await prisma_client.user.find_unique(where={"email": "test@example.com"})
        if not db_user:
            print("User not found!")
            return False
        
        # Verify password
        password_valid = pwd_context.verify("test123", db_user.password_hash)
        if not password_valid:
            print("Invalid password!")
            return False
        
        # Create access token
        to_encode = {"sub": db_user.id}
        expire = datetime.utcnow() + timedelta(hours=24)
        to_encode.update({"exp": expire})
        access_token = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        
        print(f"Login successful! Token: {access_token[:50]}...")
        return True
        
    except Exception as e:
        print(f"Error during login test: {e}")
        return False

async def main():
    await prisma_client.connect()
    
    print("Creating test user...")
    user = await create_test_user()
    
    if user:
        print("Testing login...")
        success = await test_login()
        if success:
            print("✅ Authentication system is working!")
        else:
            print("❌ Authentication system has issues")
    
    await prisma_client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
