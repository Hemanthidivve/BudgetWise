# 💸 BudgetWise - Personal Finance & Expense Tracker Web Application

A full-stack, mobile-responsive, and portfolio-ready **Expense Tracker** application built using **Python (Flask)**, **SQLite**, **HTML5**, **CSS3**, **Bootstrap 5**, **JavaScript**, and **Chart.js**.

Designed with a modern dark glassmorphic design system, this project enables users to track personal income, expenditures, monthly budget targets, and savings through interactive data visualizations.

---

## 🌟 Key Features

### 🔐 Secure User Authentication
- User Registration & Login with session-based authentication (`Flask-Login`).
- Secure password hashing using **Werkzeug** security utilities.
- Access control preventing unauthorized users from accessing private financial data.

### 📊 Dynamic Financial Dashboard
- **Summary Cards**: Displays Total Income, Total Expenses, Net Savings, and Remaining Monthly Budget.
- **Budget Exceed Alert**: Automatic Bootstrap warning banner when current month spending surpasses the set budget limit.
- **Recent Transactions Stream**: Unified activity view showing recent income and expense transactions.
- **Quick Action Modals**: Fast expense entry without leaving the main dashboard.

### 💰 Income & Expense Management
- **Full CRUD Operations**: Add, Edit, Delete income and expense records.
- **Expense Categorization**: Categorize expenses into *Food, Travel, Shopping, Education, Entertainment, Bills, Healthcare, and Others*.
- **Search & Filtering**: Search expenses by description and filter by category, month (YYYY-MM), or specific date.

### 📈 Interactive Reports & Visualizations (Chart.js)
- **Expense Category Breakdown (Pie Chart)**: Visual percentage distribution of category spending.
- **Monthly Expense History (Bar Chart)**: 6-month comparative bar visualization.
- **Income vs Expenses Timeline (Line Chart)**: Smooth trendline tracking income against expenditures over time.
- **Progressive Budget Bar**: Visual indicator of budget utilization percentage.

### ⚙️ User Profile & Budget Configuration
- Update personal profile details (Name, Email).
- Set and adjust custom target Monthly Budget.
- Optional password change utility.

---

## 🛠️ Technology Stack

- **Backend**: Python 3.x, Flask 3.x, Flask-SQLAlchemy 3.x, Flask-Login, Werkzeug
- **Database**: SQLite3
- **Frontend**: HTML5, CSS3 (Custom Glassmorphism Design System), JavaScript (ES6+)
- **UI Framework**: Bootstrap 5.3, Font Awesome 6 icons
- **Data Visualizations**: Chart.js 4.4

---

## 📁 Project Structure

```
expense_tracker/
│
├── app.py                  # Main Flask application, routes, authentication & API endpoints
├── models.py               # SQLAlchemy ORM schemas (User, Income, Expense)
├── database.db             # SQLite Database (auto-initialized on start)
├── requirements.txt        # Python package dependencies
│
├── static/
│   ├── css/
│   │   └── style.css       # Design system tokens, glassmorphic card styling, animations
│   ├── js/
│   │   ├── main.js         # UI interactions, flash auto-dismiss, edit modal populator
│   │   └── charts.js       # Chart.js API fetcher & dynamic chart renderers
│   └── images/             # Static brand assets
│
├── templates/
│   ├── base.html           # Main template shell with navbar, flash alerts & footer
│   ├── login.html          # Authentication login page
│   ├── register.html       # Authentication registration page
│   ├── dashboard.html      # Financial summary dashboard & chart previews
│   ├── expenses.html       # Expense management table with live search & filters
│   ├── income.html         # Income management table & CRUD modals
│   ├── reports.html        # Comprehensive financial analytics & Chart.js charts
│   └── profile.html        # User settings & target budget configuration
│
└── README.md               # Application documentation
```

---

## 🚀 Installation & Local Setup

### 1. Prerequisites
Ensure you have **Python 3.8+** installed on your system.

### 2. Install Dependencies
Clone or navigate to the project directory and install the required dependencies:

```bash
pip install -r requirements.txt
```

### 3. Run the Application
Launch the Flask development server:

```bash
python app.py
```

### 4. Access in Browser
Open your browser and navigate to:
```text
http://127.0.0.1:5000/
```

---

## 📸 Screenshots Placeholder

| Page | Preview Description |
| :--- | :--- |
| **Dashboard** | Metric cards (Income, Expenses, Savings, Budget), warning alert, quick add expense modal. |
| **Expenses** | Live search by description, filter by category/month, interactive expense table. |
| **Income** | Clean income management table with source and amount tracking. |
| **Analytics** | Chart.js Pie, Bar, and Line charts alongside category percentage breakdown. |

---

## 🔮 Future Improvements

- **Export Reports to PDF/CSV**: Allow users to download transaction statements.
- **Recurring Transactions**: Auto-log monthly recurring bills or salary deposits.
- **Multi-currency Support**: Currency conversion for global usage.
- **Dark / Light Theme Toggle**: User-configurable UI color modes.

---

## 📄 License
Distributed under the MIT License. Free for educational, portfolio, and commercial demonstration use.
