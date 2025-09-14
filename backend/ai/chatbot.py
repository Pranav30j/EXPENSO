import os
from typing import List, Dict, Any
from datetime import datetime, timedelta
import json
import pandas as pd
from langchain.llms import OpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.memory import ConversationBufferMemory

class ExpenseChatbot:
    def __init__(self, openai_api_key: str = None):
        self.api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        self.llm = None
        self.chain = None
        self.memory = None
        
        if self.api_key and self.api_key != "your-openai-api-key-here":
            try:
                # Initialize OpenAI LLM
                self.llm = OpenAI(
                    openai_api_key=self.api_key,
                    temperature=0.7,
                    max_tokens=500
                )
                
                # Initialize memory for conversation
                self.memory = ConversationBufferMemory()
                
                # Create prompt template
                self.prompt_template = PromptTemplate(
                    input_variables=["user_question", "expense_data", "income_data", "budget_data"],
                    template="""
You are EXPENSO, an AI-powered personal expense tracker assistant. You help users understand their spending patterns, provide financial insights, and answer questions about their expenses.

User's financial data:
Expenses: {expense_data}
Income: {income_data}
Budgets: {budget_data}

User Question: {user_question}

Please provide a helpful, accurate response based on the user's financial data. If the data doesn't contain enough information to answer the question, let the user know what additional information would be helpful.

Keep your response concise, friendly, and actionable. Focus on providing insights that help the user make better financial decisions.
                    """
                )
                
                # Create LLM chain
                self.chain = LLMChain(
                    llm=self.llm,
                    prompt=self.prompt_template,
                    memory=self.memory
                )
            except Exception as e:
                print(f"Warning: Could not initialize OpenAI LLM: {e}")
                self.llm = None
                self.chain = None
                self.memory = None
    
    def format_financial_data(self, expenses: List[Dict], income: List[Dict], budgets: List[Dict]) -> str:
        """Format financial data for the LLM prompt"""
        data_summary = []
        
        # Format expenses
        if expenses:
            expense_df = pd.DataFrame(expenses)
            expense_summary = {
                'total_expenses': expense_df['amount'].sum(),
                'average_expense': expense_df['amount'].mean(),
                'expense_count': len(expenses),
                'top_categories': expense_df.groupby('category')['amount'].sum().to_dict(),
                'recent_expenses': expense_df.tail(5).to_dict('records')
            }
            data_summary.append(f"Expenses: {json.dumps(expense_summary, indent=2)}")
        
        # Format income
        if income:
            income_df = pd.DataFrame(income)
            income_summary = {
                'total_income': income_df['amount'].sum(),
                'average_income': income_df['amount'].mean(),
                'income_count': len(income),
                'income_sources': income_df.groupby('source')['amount'].sum().to_dict()
            }
            data_summary.append(f"Income: {json.dumps(income_summary, indent=2)}")
        
        # Format budgets
        if budgets:
            budget_summary = {
                'budgets': budgets,
                'total_budget_limits': sum(budget['limit_amount'] for budget in budgets)
            }
            data_summary.append(f"Budgets: {json.dumps(budget_summary, indent=2)}")
        
        return "\n".join(data_summary) if data_summary else "No financial data available"
    
    def analyze_spending_patterns(self, expenses: List[Dict]) -> Dict[str, Any]:
        """Analyze spending patterns for insights"""
        if not expenses:
            return {"message": "No expense data available for analysis"}
        
        df = pd.DataFrame(expenses)
        df['date'] = pd.to_datetime(df['date'])
        
        analysis = {
            'total_spending': float(df['amount'].sum()),
            'average_transaction': float(df['amount'].mean()),
            'transaction_count': len(expenses),
            'spending_by_category': df.groupby('category')['amount'].sum().to_dict(),
            'monthly_trends': {},
            'top_expenses': df.nlargest(5, 'amount').to_dict('records'),
            'spending_frequency': {}
        }
        
        # Monthly trends
        monthly_spending = df.groupby(df['date'].dt.to_period('M'))['amount'].sum()
        analysis['monthly_trends'] = {str(month): float(amount) for month, amount in monthly_spending.items()}
        
        # Spending frequency by day of week
        df['day_of_week'] = df['date'].dt.day_name()
        analysis['spending_frequency'] = df.groupby('day_of_week')['amount'].sum().to_dict()
        
        return analysis
    
    def generate_insights(self, expenses: List[Dict], income: List[Dict], budgets: List[Dict]) -> List[str]:
        """Generate automatic insights from financial data"""
        insights = []
        
        if not expenses:
            return ["No expense data available. Start tracking your expenses to get insights!"]
        
        df = pd.DataFrame(expenses)
        df['date'] = pd.to_datetime(df['date'])
        
        # Total spending insight
        total_spending = df['amount'].sum()
        insights.append(f"You've spent a total of ${total_spending:.2f} across {len(expenses)} transactions.")
        
        # Category insights
        category_spending = df.groupby('category')['amount'].sum().sort_values(ascending=False)
        if len(category_spending) > 0:
            top_category = category_spending.index[0]
            top_amount = category_spending.iloc[0]
            percentage = (top_amount / total_spending) * 100
            insights.append(f"Your biggest expense category is {top_category} at ${top_amount:.2f} ({percentage:.1f}% of total spending).")
        
        # Monthly trend insight
        monthly_spending = df.groupby(df['date'].dt.to_period('M'))['amount'].sum()
        if len(monthly_spending) >= 2:
            recent_month = monthly_spending.iloc[-1]
            previous_month = monthly_spending.iloc[-2]
            change = ((recent_month - previous_month) / previous_month) * 100
            if change > 10:
                insights.append(f"Your spending increased by {change:.1f}% this month compared to last month.")
            elif change < -10:
                insights.append(f"Great job! Your spending decreased by {abs(change):.1f}% this month.")
        
        # Budget insights
        if budgets:
            current_month = datetime.now().strftime('%Y-%m')
            current_month_expenses = df[df['date'].dt.to_period('M') == current_month]['amount'].sum()
            monthly_budget = next((b['limit_amount'] for b in budgets if b['month'] == current_month), None)
            
            if monthly_budget:
                if current_month_expenses > monthly_budget:
                    overspend = current_month_expenses - monthly_budget
                    insights.append(f"⚠️ You've exceeded your monthly budget by ${overspend:.2f}.")
                else:
                    remaining = monthly_budget - current_month_expenses
                    insights.append(f"✅ You have ${remaining:.2f} remaining in your monthly budget.")
        
        # Income vs expenses insight
        if income:
            total_income = sum(inc['amount'] for inc in income)
            if total_income > total_spending:
                savings = total_income - total_spending
                insights.append(f"💰 You saved ${savings:.2f} this period (${total_income:.2f} income - ${total_spending:.2f} expenses).")
            else:
                deficit = total_spending - total_income
                insights.append(f"⚠️ You spent ${deficit:.2f} more than you earned this period.")
        
        return insights
    
    def answer_question(self, question: str, expenses: List[Dict], income: List[Dict], budgets: List[Dict]) -> str:
        """Answer user questions about their financial data"""
        try:
            # If LLM is not available, provide basic analysis
            if not self.chain:
                return self._basic_question_answer(question, expenses, income, budgets)
            
            # Format financial data
            financial_data = self.format_financial_data(expenses, income, budgets)
            
            # Generate response using LLM
            response = self.chain.run(
                user_question=question,
                expense_data=financial_data,
                income_data="",  # Already included in financial_data
                budget_data=""   # Already included in financial_data
            )
            
            return response.strip()
            
        except Exception as e:
            return f"I apologize, but I encountered an error while processing your question: {str(e)}. Please try again."
    
    def _basic_question_answer(self, question: str, expenses: List[Dict], income: List[Dict], budgets: List[Dict]) -> str:
        """Provide basic answers when LLM is not available"""
        question_lower = question.lower()
        
        if not expenses:
            return "You haven't recorded any expenses yet. Start tracking your expenses to get insights!"
        
        df = pd.DataFrame(expenses)
        
        if "total" in question_lower or "spent" in question_lower:
            total = df['amount'].sum()
            return f"You have spent a total of ${total:.2f} across {len(expenses)} transactions."
        
        if "category" in question_lower or "categories" in question_lower:
            categories = df.groupby('category')['amount'].sum().sort_values(ascending=False)
            result = "Here are your spending categories:\n"
            for category, amount in categories.items():
                result += f"- {category}: ${amount:.2f}\n"
            return result.strip()
        
        if "month" in question_lower:
            df['date'] = pd.to_datetime(df['date'])
            current_month = df[df['date'].dt.to_period('M') == datetime.now().strftime('%Y-%m')]
            if len(current_month) > 0:
                monthly_total = current_month['amount'].sum()
                return f"This month you've spent ${monthly_total:.2f} across {len(current_month)} transactions."
            else:
                return "No expenses recorded for this month yet."
        
        return "I can help you analyze your expenses. Try asking about total spending, categories, or monthly expenses. For more advanced features, please configure your OpenAI API key."
    
    def get_quick_stats(self, expenses: List[Dict], income: List[Dict], budgets: List[Dict]) -> Dict[str, Any]:
        """Get quick financial statistics"""
        stats = {
            'total_expenses': 0,
            'total_income': 0,
            'net_balance': 0,
            'expense_count': 0,
            'income_count': 0,
            'top_category': 'N/A',
            'monthly_budget_status': 'No budget set'
        }
        
        if expenses:
            expense_df = pd.DataFrame(expenses)
            stats['total_expenses'] = float(expense_df['amount'].sum())
            stats['expense_count'] = len(expenses)
            
            # Top category
            category_totals = expense_df.groupby('category')['amount'].sum()
            if len(category_totals) > 0:
                stats['top_category'] = category_totals.idxmax()
        
        if income:
            income_df = pd.DataFrame(income)
            stats['total_income'] = float(income_df['amount'].sum())
            stats['income_count'] = len(income)
        
        stats['net_balance'] = stats['total_income'] - stats['total_expenses']
        
        # Budget status
        if budgets:
            current_month = datetime.now().strftime('%Y-%m')
            monthly_budget = next((b['limit_amount'] for b in budgets if b['month'] == current_month), None)
            if monthly_budget:
                if stats['total_expenses'] > monthly_budget:
                    stats['monthly_budget_status'] = f"Over budget by ${stats['total_expenses'] - monthly_budget:.2f}"
                else:
                    stats['monthly_budget_status'] = f"Under budget by ${monthly_budget - stats['total_expenses']:.2f}"
        
        return stats
    
    def suggest_actions(self, expenses: List[Dict], income: List[Dict], budgets: List[Dict]) -> List[Dict]:
        """Suggest actionable financial recommendations"""
        suggestions = []
        
        if not expenses:
            suggestions.append({
                'type': 'info',
                'title': 'Start Tracking',
                'description': 'Begin tracking your expenses to get personalized insights and recommendations.',
                'action': 'Add your first expense'
            })
            return suggestions
        
        df = pd.DataFrame(expenses)
        df['date'] = pd.to_datetime(df['date'])
        
        # High spending category suggestion
        category_spending = df.groupby('category')['amount'].sum().sort_values(ascending=False)
        if len(category_spending) > 0:
            top_category = category_spending.index[0]
            top_amount = category_spending.iloc[0]
            total_spending = df['amount'].sum()
            percentage = (top_amount / total_spending) * 100
            
            if percentage > 40:
                suggestions.append({
                    'type': 'warning',
                    'title': 'High Spending Category',
                    'description': f'You spend {percentage:.1f}% of your budget on {top_category}. Consider setting a monthly limit.',
                    'action': f'Set a monthly budget for {top_category}'
                })
        
        # Frequent small expenses suggestion
        small_expenses = df[df['amount'] < 20]
        if len(small_expenses) > len(df) * 0.6:  # More than 60% are small expenses
            small_total = small_expenses['amount'].sum()
            suggestions.append({
                'type': 'tip',
                'title': 'Small Expenses Add Up',
                'description': f'You have many small expenses totaling ${small_total:.2f}. Consider tracking them more carefully.',
                'action': 'Review small expenses and identify patterns'
            })
        
        # Monthly trend suggestion
        monthly_spending = df.groupby(df['date'].dt.to_period('M'))['amount'].sum()
        if len(monthly_spending) >= 2:
            recent_trend = monthly_spending.iloc[-1] - monthly_spending.iloc[-2]
            if recent_trend > monthly_spending.iloc[-2] * 0.2:  # 20% increase
                suggestions.append({
                    'type': 'warning',
                    'title': 'Spending Increase',
                    'description': f'Your spending increased by ${recent_trend:.2f} this month. Review recent expenses.',
                    'action': 'Analyze recent expenses and identify causes'
                })
        
        # Budget suggestion
        if not budgets:
            suggestions.append({
                'type': 'recommendation',
                'title': 'Set Up Budgets',
                'description': 'Create monthly budgets to better control your spending and achieve financial goals.',
                'action': 'Set up monthly budgets by category'
            })
        
        return suggestions

# Example usage
if __name__ == "__main__":
    # Initialize chatbot (requires OpenAI API key)
    chatbot = ExpenseChatbot()
    
    # Sample data
    sample_expenses = [
        {'amount': 50.0, 'date': '2024-01-15', 'description': 'Coffee', 'category': 'Food & Dining'},
        {'amount': 200.0, 'date': '2024-01-20', 'description': 'Groceries', 'category': 'Groceries'},
        {'amount': 100.0, 'date': '2024-02-10', 'description': 'Gas', 'category': 'Transportation'},
    ]
    
    sample_income = [
        {'amount': 3000.0, 'date': '2024-01-01', 'source': 'Salary'},
    ]
    
    # Test chatbot
    question = "How much did I spend on food this month?"
    response = chatbot.answer_question(question, sample_expenses, sample_income, [])
    print("Chatbot response:", response)
    
    # Get insights
    insights = chatbot.generate_insights(sample_expenses, sample_income, [])
    print("Insights:", insights)
    
    # Get suggestions
    suggestions = chatbot.suggest_actions(sample_expenses, sample_income, [])
    print("Suggestions:", suggestions)

