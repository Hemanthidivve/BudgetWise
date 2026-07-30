import os
from datetime import datetime, date
from calendar import monthrange
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from sqlalchemy import func, extract
from models import db, User, Income, Expense

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'budgetwise_secret_key_2026_dev')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.login_message_category = 'warning'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Initialize database
with app.app_context():
    db.create_all()

# Helper function for currency formatting or calculations
def get_user_stats(user_id, target_date=None):
    if target_date is None:
        target_date = date.today()
    
    # Overall totals
    total_income = db.session.query(func.coalesce(func.sum(Income.amount), 0.0)).filter(Income.user_id == user_id).scalar()
    total_expenses = db.session.query(func.coalesce(func.sum(Expense.amount), 0.0)).filter(Expense.user_id == user_id).scalar()
    savings = total_income - total_expenses

    # Current month totals
    start_of_month = date(target_date.year, target_date.month, 1)
    _, last_day = monthrange(target_date.year, target_date.month)
    end_of_month = date(target_date.year, target_date.month, last_day)

    month_income = db.session.query(func.coalesce(func.sum(Income.amount), 0.0)).filter(
        Income.user_id == user_id,
        Income.date >= start_of_month,
        Income.date <= end_of_month
    ).scalar()

    month_expenses = db.session.query(func.coalesce(func.sum(Expense.amount), 0.0)).filter(
        Expense.user_id == user_id,
        Expense.date >= start_of_month,
        Expense.date <= end_of_month
    ).scalar()

    user = User.query.get(user_id)
    monthly_budget = user.monthly_budget if user else 0.0
    remaining_budget = monthly_budget - month_expenses
    budget_exceeded = (monthly_budget > 0) and (month_expenses > monthly_budget)

    return {
        'total_income': total_income,
        'total_expenses': total_expenses,
        'savings': savings,
        'month_income': month_income,
        'month_expenses': month_expenses,
        'monthly_budget': monthly_budget,
        'remaining_budget': remaining_budget,
        'budget_exceeded': budget_exceeded
    }

# --- AUTH ROUTES ---

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = True if request.form.get('remember') else False

        if not email or not password:
            flash('Please fill in all required fields.', 'danger')
            return render_template('login.html')

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash('Invalid email or password. Please try again.', 'danger')
            return render_template('login.html')

        login_user(user, remember=remember)
        flash(f'Welcome back, {user.name}!', 'success')
        next_page = request.args.get('next')
        return redirect(next_page or url_for('dashboard'))

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        monthly_budget = request.form.get('monthly_budget', 0.0)

        if not name or not email or not password:
            flash('Name, email, and password are required.', 'danger')
            return render_template('register.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('register.html')

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('An account with this email already exists.', 'warning')
            return render_template('register.html')

        try:
            budget_val = float(monthly_budget) if monthly_budget else 0.0
        except ValueError:
            budget_val = 0.0

        new_user = User(name=name, email=email, monthly_budget=budget_val)
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()

        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out safely.', 'info')
    return redirect(url_for('login'))

# --- DASHBOARD ROUTE ---

@app.route('/dashboard')
@login_required
def dashboard():
    stats = get_user_stats(current_user.id)

    # Get recent 5 expenses & incomes combined for activity stream
    expenses = Expense.query.filter_by(user_id=current_user.id).order_by(Expense.date.desc(), Expense.id.desc()).limit(5).all()
    incomes = Income.query.filter_by(user_id=current_user.id).order_by(Income.date.desc(), Income.id.desc()).limit(5).all()

    # Format list of recent transactions
    recent_transactions = []
    for inc in incomes:
        recent_transactions.append({
            'type': 'income',
            'title': inc.source,
            'category': 'Income',
            'amount': inc.amount,
            'date': inc.date
        })
    for exp in expenses:
        recent_transactions.append({
            'type': 'expense',
            'title': exp.description,
            'category': exp.category,
            'amount': exp.amount,
            'date': exp.date
        })
    
    recent_transactions.sort(key=lambda x: x['date'], reverse=True)
    recent_transactions = recent_transactions[:6]

    return render_template(
        'dashboard.html',
        stats=stats,
        recent_transactions=recent_transactions,
        categories=Expense.CATEGORIES
    )

# --- INCOME ROUTES ---

@app.route('/income')
@login_required
def income_list():
    incomes = Income.query.filter_by(user_id=current_user.id).order_by(Income.date.desc(), Income.id.desc()).all()
    total_income = sum(i.amount for i in incomes)
    today_str = date.today().strftime('%Y-%m-%d')
    return render_template('income.html', incomes=incomes, total_income=total_income, today_str=today_str)

@app.route('/income/add', methods=['POST'])
@login_required
def income_add():
    source = request.form.get('source', '').strip()
    amount = request.form.get('amount', type=float)
    income_date_str = request.form.get('date')

    if not source or amount is None or amount <= 0:
        flash('Valid source and positive amount are required.', 'danger')
        return redirect(url_for('income_list'))

    try:
        income_date = datetime.strptime(income_date_str, '%Y-%m-%d').date() if income_date_str else date.today()
    except ValueError:
        income_date = date.today()

    new_income = Income(user_id=current_user.id, source=source, amount=amount, date=income_date)
    db.session.add(new_income)
    db.session.commit()

    flash('Income record added successfully!', 'success')
    return redirect(url_for('income_list'))

@app.route('/income/edit/<int:income_id>', methods=['POST'])
@login_required
def income_edit(income_id):
    income = Income.query.filter_by(id=income_id, user_id=current_user.id).first_or_404()
    
    source = request.form.get('source', '').strip()
    amount = request.form.get('amount', type=float)
    income_date_str = request.form.get('date')

    if not source or amount is None or amount <= 0:
        flash('Valid source and positive amount are required.', 'danger')
        return redirect(url_for('income_list'))

    try:
        income_date = datetime.strptime(income_date_str, '%Y-%m-%d').date() if income_date_str else income.date
    except ValueError:
        income_date = income.date

    income.source = source
    income.amount = amount
    income.date = income_date

    db.session.commit()
    flash('Income record updated successfully!', 'success')
    return redirect(url_for('income_list'))

@app.route('/income/delete/<int:income_id>', methods=['POST'])
@login_required
def income_delete(income_id):
    income = Income.query.filter_by(id=income_id, user_id=current_user.id).first_or_404()
    db.session.delete(income)
    db.session.commit()
    flash('Income record deleted successfully.', 'success')
    return redirect(url_for('income_list'))

# --- EXPENSE ROUTES ---

@app.route('/expenses')
@login_required
def expense_list():
    search_query = request.args.get('q', '').strip()
    category_filter = request.args.get('category', '').strip()
    month_filter = request.args.get('month', '').strip() # YYYY-MM
    date_filter = request.args.get('date', '').strip() # YYYY-MM-DD

    query = Expense.query.filter_by(user_id=current_user.id)

    if search_query:
        query = query.filter(Expense.description.ilike(f'%{search_query}%'))
    
    if category_filter and category_filter in Expense.CATEGORIES:
        query = query.filter(Expense.category == category_filter)

    if date_filter:
        try:
            parsed_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
            query = query.filter(Expense.date == parsed_date)
        except ValueError:
            pass
    elif month_filter:
        try:
            year_val, month_val = map(int, month_filter.split('-'))
            query = query.filter(extract('year', Expense.date) == year_val, extract('month', Expense.date) == month_val)
        except ValueError:
            pass

    expenses = query.order_by(Expense.date.desc(), Expense.id.desc()).all()
    filtered_total = sum(e.amount for e in expenses)

    today_str = date.today().strftime('%Y-%m-%d')

    return render_template(
        'expenses.html',
        expenses=expenses,
        filtered_total=filtered_total,
        categories=Expense.CATEGORIES,
        search_query=search_query,
        category_filter=category_filter,
        month_filter=month_filter,
        date_filter=date_filter,
        today_str=today_str
    )

@app.route('/expenses/add', methods=['POST'])
@login_required
def expense_add():
    category = request.form.get('category', '').strip()
    description = request.form.get('description', '').strip()
    amount = request.form.get('amount', type=float)
    expense_date_str = request.form.get('date')
    redirect_target = request.form.get('redirect_target', 'expenses')

    if not category or category not in Expense.CATEGORIES:
        flash('Invalid expense category selection.', 'danger')
        return redirect(url_for('expense_list'))

    if not description or amount is None or amount <= 0:
        flash('Description and positive amount are required.', 'danger')
        return redirect(url_for('expense_list'))

    try:
        expense_date = datetime.strptime(expense_date_str, '%Y-%m-%d').date() if expense_date_str else date.today()
    except ValueError:
        expense_date = date.today()

    new_expense = Expense(
        user_id=current_user.id,
        category=category,
        description=description,
        amount=amount,
        date=expense_date
    )
    db.session.add(new_expense)
    db.session.commit()

    flash('Expense recorded successfully!', 'success')
    if redirect_target == 'dashboard':
        return redirect(url_for('dashboard'))
    return redirect(url_for('expense_list'))

@app.route('/expenses/edit/<int:expense_id>', methods=['POST'])
@login_required
def expense_edit(expense_id):
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first_or_404()

    category = request.form.get('category', '').strip()
    description = request.form.get('description', '').strip()
    amount = request.form.get('amount', type=float)
    expense_date_str = request.form.get('date')

    if not category or category not in Expense.CATEGORIES:
        flash('Invalid category selection.', 'danger')
        return redirect(url_for('expense_list'))

    if not description or amount is None or amount <= 0:
        flash('Valid description and positive amount are required.', 'danger')
        return redirect(url_for('expense_list'))

    try:
        expense_date = datetime.strptime(expense_date_str, '%Y-%m-%d').date() if expense_date_str else expense.date
    except ValueError:
        expense_date = expense.date

    expense.category = category
    expense.description = description
    expense.amount = amount
    expense.date = expense_date

    db.session.commit()
    flash('Expense updated successfully!', 'success')
    return redirect(url_for('expense_list'))

@app.route('/expenses/delete/<int:expense_id>', methods=['POST'])
@login_required
def expense_delete(expense_id):
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first_or_404()
    db.session.delete(expense)
    db.session.commit()
    flash('Expense record deleted successfully.', 'success')
    return redirect(url_for('expense_list'))

# --- REPORTS ROUTE ---

@app.route('/reports')
@login_required
def reports():
    month_param = request.args.get('month', '').strip() # e.g. "2026-07"
    
    if month_param:
        try:
            selected_year, selected_month = map(int, month_param.split('-'))
            target_date = date(selected_year, selected_month, 1)
        except ValueError:
            target_date = date.today()
            month_param = target_date.strftime('%Y-%m')
    else:
        target_date = date.today()
        month_param = target_date.strftime('%Y-%m')

    stats = get_user_stats(current_user.id, target_date=target_date)

    # Category breakdown for selected month
    start_of_month = date(target_date.year, target_date.month, 1)
    _, last_day = monthrange(target_date.year, target_date.month)
    end_of_month = date(target_date.year, target_date.month, last_day)

    category_summary_query = db.session.query(
        Expense.category,
        func.sum(Expense.amount).label('cat_total'),
        func.count(Expense.id).label('cat_count')
    ).filter(
        Expense.user_id == current_user.id,
        Expense.date >= start_of_month,
        Expense.date <= end_of_month
    ).group_by(Expense.category).all()

    month_total = stats['month_expenses']
    category_breakdown = []
    for cat, total, count in category_summary_query:
        pct = (total / month_total * 100) if month_total > 0 else 0
        category_breakdown.append({
            'category': cat,
            'total': total,
            'count': count,
            'percentage': round(pct, 1)
        })
    category_breakdown.sort(key=lambda x: x['total'], reverse=True)

    budget_percent = 0
    if stats['monthly_budget'] > 0:
        budget_percent = min(round((stats['month_expenses'] / stats['monthly_budget']) * 100, 1), 100)

    return render_template(
        'reports.html',
        stats=stats,
        month_param=month_param,
        category_breakdown=category_breakdown,
        budget_percent=budget_percent,
        target_month_name=target_date.strftime('%B %Y')
    )

# --- PROFILE ROUTE ---

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        monthly_budget = request.form.get('monthly_budget', type=float)
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not name or not email:
            flash('Name and email cannot be empty.', 'danger')
            return redirect(url_for('profile'))

        # Check unique email if changed
        if email != current_user.email:
            existing = User.query.filter_by(email=email).first()
            if existing:
                flash('Email is already taken by another account.', 'danger')
                return redirect(url_for('profile'))

        current_user.name = name
        current_user.email = email
        if monthly_budget is not None and monthly_budget >= 0:
            current_user.monthly_budget = monthly_budget

        if new_password:
            if new_password != confirm_password:
                flash('New passwords do not match.', 'danger')
                return redirect(url_for('profile'))
            if len(new_password) < 6:
                flash('Password must be at least 6 characters long.', 'danger')
                return redirect(url_for('profile'))
            current_user.set_password(new_password)

        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile'))

    stats = get_user_stats(current_user.id)
    return render_template('profile.html', user=current_user, stats=stats)

# --- API ENDPOINTS FOR CHART.JS ---

@app.route('/api/chart-data')
@login_required
def chart_data():
    month_param = request.args.get('month', '').strip() # YYYY-MM
    
    if month_param:
        try:
            year_val, month_val = map(int, month_param.split('-'))
            target_date = date(year_val, month_val, 1)
        except ValueError:
            target_date = date.today()
    else:
        target_date = date.today()

    start_of_month = date(target_date.year, target_date.month, 1)
    _, last_day = monthrange(target_date.year, target_date.month)
    end_of_month = date(target_date.year, target_date.month, last_day)

    # 1. Category Pie Chart Data (for target month)
    cat_rows = db.session.query(
        Expense.category,
        func.sum(Expense.amount)
    ).filter(
        Expense.user_id == current_user.id,
        Expense.date >= start_of_month,
        Expense.date <= end_of_month
    ).group_by(Expense.category).all()

    pie_labels = [r[0] for r in cat_rows]
    pie_values = [round(r[1], 2) for r in cat_rows]

    # 2. Monthly Expenses Bar Chart Data (last 6 months)
    bar_labels = []
    bar_values = []
    
    current_year = target_date.year
    current_month = target_date.month
    
    for i in range(5, -1, -1):
        m = current_month - i
        y = current_year
        while m <= 0:
            m += 12
            y -= 1
        
        m_start = date(y, m, 1)
        _, m_last = monthrange(y, m)
        m_end = date(y, m, m_last)
        
        m_sum = db.session.query(func.coalesce(func.sum(Expense.amount), 0.0)).filter(
            Expense.user_id == current_user.id,
            Expense.date >= m_start,
            Expense.date <= m_end
        ).scalar()
        
        bar_labels.append(m_start.strftime('%b %Y'))
        bar_values.append(round(m_sum, 2))

    # 3. Income vs Expense Line Chart Data (last 6 months timeline)
    line_labels = []
    line_income = []
    line_expense = []

    for i in range(5, -1, -1):
        m = current_month - i
        y = current_year
        while m <= 0:
            m += 12
            y -= 1

        m_start = date(y, m, 1)
        _, m_last = monthrange(y, m)
        m_end = date(y, m, m_last)

        inc_sum = db.session.query(func.coalesce(func.sum(Income.amount), 0.0)).filter(
            Income.user_id == current_user.id,
            Income.date >= m_start,
            Income.date <= m_end
        ).scalar()

        exp_sum = db.session.query(func.coalesce(func.sum(Expense.amount), 0.0)).filter(
            Expense.user_id == current_user.id,
            Expense.date >= m_start,
            Expense.date <= m_end
        ).scalar()

        line_labels.append(m_start.strftime('%b %Y'))
        line_income.append(round(inc_sum, 2))
        line_expense.append(round(exp_sum, 2))

    return jsonify({
        'pie': {
            'labels': pie_labels,
            'values': pie_values
        },
        'bar': {
            'labels': bar_labels,
            'values': bar_values
        },
        'line': {
            'labels': line_labels,
            'income': line_income,
            'expense': line_expense
        }
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
