Request ID: 0958eab2-e5f3-4620-96e6-988254f5c359
ConnectError: [aborted] read ECONNRESET
    at iol.$endAiConnectTransportReportError (vscode-file://vscode-app/c:/Users/USER/AppData/Local/Programs/cursor/resources/app/out/vs/workbench/workbench.desktop.main.js:4814:319459)
    at Zhr._doInvokeHandler (vscode-file://vscode-app/c:/Users/USER/AppData/Local/Programs/cursor/resources/app/out/vs/workbench/workbench.desktop.main.js:488:212075)
    at Zhr._invokeHandler (vscode-file://vscode-app/c:/Users/USER/AppData/Local/Programs/cursor/resources/app/out/vs/workbench/workbench.desktop.main.js:488:211817)
    at Zhr._receiveRequest (vscode-file://vscode-app/c:/Users/USER/AppData/Local/Programs/cursor/resources/app/out/vs/workbench/workbench.desktop.main.js:488:210582)
    at Zhr._receiveOneMessage (vscode-file://vscode-app/c:/Users/USER/AppData/Local/Programs/cursor/resources/app/out/vs/workbench/workbench.desktop.main.js:488:209404)
    at O_t.value (vscode-file://vscode-app/c:/Users/USER/AppData/Local/Programs/cursor/resources/app/out/vs/workbench/workbench.desktop.main.js:488:207498)
    at ye._deliver (vscode-file://vscode-app/c:/Users/USER/AppData/Local/Programs/cursor/resources/app/out/vs/workbench/workbench.desktop.main.js:49:2962)
    at ye.fire (vscode-file://vscode-app/c:/Users/USER/AppData/Local/Programs/cursor/resources/app/out/vs/workbench/workbench.desktop.main.js:49:3283)
    at Prt.fire (vscode-file://vscode-app/c:/Users/USER/AppData/Local/Programs/cursor/resources/app/out/vs/workbench/workbench.desktop.main.js:4801:12154)
    at MessagePort.<anonymous> (vscode-file://vscode-app/c:/Users/USER/AppData/Local/Programs/cursor/resources/app/out/vs/workbench/workbench.desktop.main.js:6983:18168)# EXPENSO - AI Powered Personal Expense Tracker

A comprehensive full-stack web application for intelligent expense tracking with AI-powered features including automatic categorization, expense prediction, OCR receipt processing, and an AI chatbot assistant.

## 🚀 Features

### Core Features
- **User Authentication**: JWT-based authentication with Google OAuth2 support
- **Expense Management**: Add, edit, delete, and categorize expenses
- **Income Tracking**: Track multiple income sources
- **Budget Management**: Set monthly budget limits and track progress
- **Interactive Dashboard**: Beautiful charts and financial overview

### AI-Powered Features
- **Smart Categorization**: ML model automatically categorizes expenses
- **Expense Prediction**: Predict future spending using regression models
- **Receipt OCR**: Extract data from receipt images using Tesseract
- **AI Chatbot**: Natural language queries about your financial data
- **Smart Insights**: Personalized recommendations and spending analysis

### UI/UX Features
- **Modern Design**: Clean, professional interface with orange theme
- **Responsive Layout**: Works perfectly on desktop and mobile
- **Dark Mode**: Built-in dark/light mode support
- **Interactive Charts**: Beautiful visualizations using Recharts
- **Real-time Updates**: Live data updates and notifications

## 🛠️ Tech Stack

### Frontend
- **Next.js 15** - React framework with App Router
- **TailwindCSS** - Utility-first CSS framework
- **shadcn/ui** - Modern UI component library
- **Recharts** - Chart library for data visualization
- **Lucide React** - Beautiful icon library
- **TypeScript** - Type-safe JavaScript

### Backend
- **FastAPI** - Modern Python web framework
- **PostgreSQL** - Robust relational database
- **Prisma** - Type-safe database ORM
- **JWT** - Secure authentication tokens
- **Python** - Core backend language

### AI/ML
- **scikit-learn** - Machine learning library
- **TensorFlow** - Deep learning framework
- **pytesseract** - OCR text extraction
- **LangChain** - LLM application framework
- **OpenAI API** - AI chatbot integration

## 📦 Installation & Setup

### Prerequisites
- Node.js 18+ and npm
- Python 3.9+
- PostgreSQL database
- OpenAI API key (for chatbot features)

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Create environment file:
```bash
cp .env.example .env.local
```

4. Update environment variables:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXTAUTH_SECRET=your-nextauth-secret
NEXTAUTH_URL=http://localhost:3000
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
```

5. Start the development server:
```bash
npm run dev
```

The frontend will be available at `http://localhost:3000`

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.example .env
```

5. Update environment variables:
```env
DATABASE_URL=postgresql://username:password@localhost:5432/expenso
SECRET_KEY=your-jwt-secret-key
OPENAI_API_KEY=your-openai-api-key
```

6. Set up the database:
```bash
# Generate Prisma client
prisma generate

# Run database migrations
prisma db push
```

7. Start the FastAPI server:
```bash
python main.py
```

The backend API will be available at `http://localhost:8000`

### Database Setup

1. Install PostgreSQL and create a database:
```sql
CREATE DATABASE expenso;
```

2. Update the DATABASE_URL in your backend .env file with your database credentials.

3. Run Prisma migrations:
```bash
cd backend
prisma db push
```

## 🎯 Usage

### Getting Started

1. **Sign Up**: Create a new account or sign in with Google
2. **Add Expenses**: Start by adding your first expense manually or upload a receipt
3. **Set Budgets**: Create monthly budget limits for different categories
4. **Track Income**: Record your income sources
5. **Explore Dashboard**: View your financial overview and insights

### AI Features

#### Smart Categorization
- Add expense descriptions and let AI automatically categorize them
- The system learns from your patterns and improves over time

#### Receipt OCR
- Upload receipt images to automatically extract:
  - Amount
  - Date
  - Vendor name
  - Items purchased

#### AI Chatbot
Ask questions like:
- "How much did I spend on food this month?"
- "What are my biggest expense categories?"
- "Am I over my budget this month?"
- "Show me my spending trends"

#### Expense Prediction
- Get AI-powered predictions for next month's spending
- View confidence scores and trend analysis
- Plan your budget based on predictions

## 📊 API Endpoints

### Authentication
- `POST /auth/register` - User registration
- `POST /auth/login` - User login
- `GET /auth/me` - Get current user

### Expenses
- `POST /expenses` - Create expense
- `GET /expenses` - Get user expenses
- `PUT /expenses/{id}` - Update expense
- `DELETE /expenses/{id}` - Delete expense

### Income
- `POST /income` - Create income record
- `GET /income` - Get user income

### Budgets
- `POST /budgets` - Create budget
- `GET /budgets` - Get user budgets

### AI Features
- `POST /ai/categorize` - Categorize expense description
- `POST /ai/predict` - Predict next month's expenses
- `POST /ai/ocr` - Process receipt image
- `POST /ai/chat` - Chat with AI assistant
- `GET /ai/insights` - Get AI-generated insights

### Analytics
- `GET /dashboard/stats` - Get dashboard statistics

## 🚀 Deployment

### Frontend (Vercel)
1. Connect your GitHub repository to Vercel
2. Set environment variables in Vercel dashboard
3. Deploy automatically on push to main branch

### Backend (Render/Heroku)
1. Create a new web service
2. Connect your GitHub repository
3. Set environment variables
4. Deploy

### Database (Supabase)
1. Create a new Supabase project
2. Get the connection string
3. Update DATABASE_URL in backend environment

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- OpenAI for GPT API
- Prisma team for the excellent ORM
- Vercel for hosting platform
- All open-source contributors

## 📞 Support

If you have any questions or need help, please:
- Open an issue on GitHub
- Contact us at support@expenso.com
- Check our documentation at docs.expenso.com

---

**EXPENSO** - Your AI-powered expense management solution 🧡
