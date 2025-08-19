import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
import io
import os

# Page configuration
st.set_page_config(
    page_title="💰 Expense Tracker",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'expenses' not in st.session_state:
    st.session_state.expenses = pd.DataFrame(columns=['Date', 'Category', 'Description', 'Amount'])

# Predefined categories
CATEGORIES = [
    "Food & Dining", "Transportation", "Shopping", "Entertainment", 
    "Bills & Utilities", "Healthcare", "Travel", "Education", 
    "Personal Care", "Other"
]

# Helper functions
def load_expenses_from_csv(file_path="expenses.csv"):
    """Load expenses from CSV file"""
    try:
        if os.path.exists(file_path):
            df = pd.read_csv(file_path)
            df['Date'] = pd.to_datetime(df['Date']).dt.date
            return df
        return pd.DataFrame(columns=['Date', 'Category', 'Description', 'Amount'])
    except Exception as e:
        st.error(f"Error loading expenses: {str(e)}")
        return pd.DataFrame(columns=['Date', 'Category', 'Description', 'Amount'])

def save_expenses_to_csv(df, file_path="expenses.csv"):
    """Save expenses to CSV file"""
    try:
        df.to_csv(file_path, index=False)
        return True
    except Exception as e:
        st.error(f"Error saving expenses: {str(e)}")
        return False

def add_expense(date, category, description, amount):
    """Add a new expense to the dataframe"""
    new_expense = pd.DataFrame({
        'Date': [date],
        'Category': [category],
        'Description': [description],
        'Amount': [amount]
    })
    st.session_state.expenses = pd.concat([st.session_state.expenses, new_expense], ignore_index=True)

def filter_expenses(df, categories=None, date_range=None, min_amount=None, max_amount=None):
    """Filter expenses based on criteria"""
    filtered_df = df.copy()
    
    if categories:
        filtered_df = filtered_df[filtered_df['Category'].isin(categories)]
    
    if date_range:
        start_date, end_date = date_range
        filtered_df = filtered_df[
            (pd.to_datetime(filtered_df['Date']).dt.date >= start_date) &
            (pd.to_datetime(filtered_df['Date']).dt.date <= end_date)
        ]
    
    if min_amount is not None:
        filtered_df = filtered_df[filtered_df['Amount'] >= min_amount]
    
    if max_amount is not None:
        filtered_df = filtered_df[filtered_df['Amount'] <= max_amount]
    
    return filtered_df

def get_summary_stats(df):
    """Calculate summary statistics"""
    if df.empty:
        return {
            'total': 0,
            'daily_avg': 0,
            'weekly_avg': 0,
            'monthly_avg': 0,
            'category_totals': pd.DataFrame()
        }
    
    total = df['Amount'].sum()
    
    # Convert dates for calculations
    df_calc = df.copy()
    df_calc['Date'] = pd.to_datetime(df_calc['Date'])
    
    # Calculate averages
    date_range = (df_calc['Date'].max() - df_calc['Date'].min()).days + 1
    daily_avg = total / max(date_range, 1)
    weekly_avg = daily_avg * 7
    monthly_avg = daily_avg * 30
    
    # Category totals
    category_totals = df.groupby('Category')['Amount'].sum().reset_index()
    category_totals = category_totals.sort_values('Amount', ascending=False)
    
    return {
        'total': total,
        'daily_avg': daily_avg,
        'weekly_avg': weekly_avg,
        'monthly_avg': monthly_avg,
        'category_totals': category_totals
    }

def delete_expense(index):
    """Delete an expense by index"""
    if index < len(st.session_state.expenses):
        st.session_state.expenses = st.session_state.expenses.drop(index).reset_index(drop=True)
        return True
    return False

# Main app
def main():
    st.title("💰 Personal Expense Tracker")
    st.markdown("---")
    
    # Load expenses on startup
    if st.session_state.expenses.empty:
        st.session_state.expenses = load_expenses_from_csv()
    
    # Sidebar
    with st.sidebar:
        st.header("🔧 Controls & Filters")
        
        # File operations
        st.subheader("📁 File Operations")
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("💾 Save to CSV", help="Save current expenses to CSV file"):
                if save_expenses_to_csv(st.session_state.expenses):
                    st.success("Saved!")
                else:
                    st.error("Save failed!")
        
        with col2:
            if st.button("📂 Load from CSV", help="Load expenses from CSV file"):
                loaded_df = load_expenses_from_csv()
                if not loaded_df.empty:
                    st.session_state.expenses = loaded_df
                    st.success("Loaded!")
                    st.rerun()
        
        # Upload CSV
        uploaded_file = st.file_uploader("📤 Upload CSV", type=['csv'], help="Upload a CSV file with past expenses")
        if uploaded_file is not None:
            try:
                uploaded_df = pd.read_csv(uploaded_file)
                uploaded_df['Date'] = pd.to_datetime(uploaded_df['Date']).dt.date
                st.session_state.expenses = pd.concat([st.session_state.expenses, uploaded_df], ignore_index=True)
                st.success(f"Uploaded {len(uploaded_df)} expenses!")
                st.rerun()
            except Exception as e:
                st.error(f"Error uploading file: {str(e)}")
        
        st.markdown("---")
        
        # Filters
        st.subheader("🔍 Filters")
        
        # Category filter
        selected_categories = st.multiselect(
            "Categories",
            options=CATEGORIES,
            default=CATEGORIES,
            help="Select categories to display"
        )
        
        # Date range filter
        if not st.session_state.expenses.empty:
            min_date = pd.to_datetime(st.session_state.expenses['Date']).dt.date.min()
            max_date = pd.to_datetime(st.session_state.expenses['Date']).dt.date.max()
        else:
            min_date = date.today() - timedelta(days=30)
            max_date = date.today()
        
        date_range = st.date_input(
            "Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
            help="Select date range to display"
        )
        
        # Amount filters
        col1, col2 = st.columns(2)
        with col1:
            min_amount = st.number_input("Min Amount", min_value=0.0, value=0.0, step=1.0)
        with col2:
            max_amount = st.number_input("Max Amount", min_value=0.0, value=10000.0, step=1.0)
        
        st.markdown("---")
        
        # Reset button
        if st.button("🗑️ Clear All Expenses", type="secondary", help="Clear all expense data"):
            if st.session_state.get('confirm_reset', False):
                st.session_state.expenses = pd.DataFrame(columns=['Date', 'Category', 'Description', 'Amount'])
                st.session_state.confirm_reset = False
                st.success("All expenses cleared!")
                st.rerun()
            else:
                st.session_state.confirm_reset = True
                st.warning("Click again to confirm!")
    
    # Main content area
    tab1, tab2, tab3, tab4 = st.tabs(["➕ Add Expense", "📊 Dashboard", "📋 Expense List", "✏️ Edit/Delete"])
    
    # Tab 1: Add Expense
    with tab1:
        st.header("Add New Expense")
        
        col1, col2 = st.columns(2)
        
        with col1:
            expense_date = st.date_input("Date", value=date.today(), max_value=date.today())
            expense_category = st.selectbox("Category", options=CATEGORIES)
        
        with col2:
            expense_amount = st.number_input("Amount ($)", min_value=0.01, step=0.01, format="%.2f")
            expense_description = st.text_input("Description", placeholder="Enter expense description...")
        
        if st.button("💰 Add Expense", type="primary"):
            # Validation
            if not expense_description.strip():
                st.error("Description cannot be empty!")
            elif expense_amount <= 0:
                st.error("Amount must be greater than zero!")
            else:
                add_expense(expense_date, expense_category, expense_description.strip(), expense_amount)
                st.success(f"Added expense: ₹{expense_amount:.2f} for {expense_description}")
                st.rerun()
    
    # Tab 2: Dashboard
    with tab2:
        st.header("📊 Expense Dashboard")
        
        # Apply filters
        if len(date_range) == 2:
            filtered_df = filter_expenses(
                st.session_state.expenses,
                categories=selected_categories,
                date_range=date_range,
                min_amount=min_amount if min_amount > 0 else None,
                max_amount=max_amount if max_amount < 10000 else None
            )
        else:
            filtered_df = st.session_state.expenses
        
        if filtered_df.empty:
            st.info("No expenses to display. Add some expenses or adjust your filters.")
        else:
            # Summary statistics
            stats = get_summary_stats(filtered_df)
            
            # Display summary cards
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("💰 Total Expenses", f"₹{stats['total']:.2f}")
            with col2:
                st.metric("📅 Daily Average", f"₹{stats['daily_avg']:.2f}")
            with col3:
                st.metric("📊 Weekly Average", f"₹{stats['weekly_avg']:.2f}")
            with col4:
                st.metric("📈 Monthly Average", f"₹{stats['monthly_avg']:.2f}")
            
            st.markdown("---")
            
            # Charts
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("💳 Expenses by Category")
                if not stats['category_totals'].empty:
                    fig_pie = px.pie(
                        stats['category_totals'],
                        values='Amount',
                        names='Category',
                        title="Category Distribution"
                    )
                    fig_pie.update_traces(textposition='inside', textinfo='percent+label')
                    st.plotly_chart(fig_pie, use_container_width=True)
            
            with col2:
                st.subheader("📊 Category Totals")
                if not stats['category_totals'].empty:
                    fig_bar = px.bar(
                        stats['category_totals'],
                        x='Category',
                        y='Amount',
                        title="Spending by Category"
                    )
                    fig_bar.update_xaxes(tickangle=45)
                    st.plotly_chart(fig_bar, use_container_width=True)
            
            # Daily spending trend
            if len(filtered_df) > 1:
                st.subheader("📈 Daily Spending Trend")
                daily_spending = filtered_df.groupby('Date')['Amount'].sum().reset_index()
                daily_spending['Date'] = pd.to_datetime(daily_spending['Date'])
                
                fig_line = px.line(
                    daily_spending,
                    x='Date',
                    y='Amount',
                    title="Daily Spending Over Time",
                    markers=True
                )
                st.plotly_chart(fig_line, use_container_width=True)
    
    # Tab 3: Expense List
    with tab3:
        st.header("📋 Expense List")
        
        # Apply filters
        if len(date_range) == 2:
            filtered_df = filter_expenses(
                st.session_state.expenses,
                categories=selected_categories,
                date_range=date_range,
                min_amount=min_amount if min_amount > 0 else None,
                max_amount=max_amount if max_amount < 10000 else None
            )
        else:
            filtered_df = st.session_state.expenses
        
        if filtered_df.empty:
            st.info("No expenses to display. Add some expenses or adjust your filters.")
        else:
            # Export button
            col1, col2, col3 = st.columns([1, 1, 2])
            
            with col1:
                if st.button("📥 Export Filtered Data"):
                    csv_buffer = io.StringIO()
                    filtered_df.to_csv(csv_buffer, index=False)
                    csv_data = csv_buffer.getvalue()
                    
                    st.download_button(
                        label="⬇️ Download CSV",
                        data=csv_data,
                        file_name=f"expenses_filtered_{date.today().strftime('%Y%m%d')}.csv",
                        mime="text/csv"
                    )
            
            with col2:
                st.metric("📊 Filtered Total", f"₹{filtered_df['Amount'].sum():.2f}")
            
            # Display table
            st.subheader(f"Showing {len(filtered_df)} expenses")
            
            # Sort options
            sort_col1, sort_col2 = st.columns(2)
            with sort_col1:
                sort_by = st.selectbox("Sort by", options=['Date', 'Category', 'Amount', 'Description'])
            with sort_col2:
                sort_order = st.selectbox("Order", options=['Descending', 'Ascending'])
            
            # Sort dataframe
            ascending = sort_order == 'Ascending'
            sorted_df = filtered_df.sort_values(by=sort_by, ascending=ascending)
            
            # Format the dataframe for display
            display_df = sorted_df.copy()
            display_df['Amount'] = display_df['Amount'].apply(lambda x: f"₹{x:.2f}")
            
            # Display with pagination
            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Date": st.column_config.DateColumn("Date"),
                    "Category": st.column_config.TextColumn("Category"),
                    "Description": st.column_config.TextColumn("Description"),
                    "Amount": st.column_config.TextColumn("Amount")
                }
            )

    # Tab 4: Edit/Delete Expenses
    with tab4:
        st.header("✏️ Edit & Delete Expenses")
        
        if st.session_state.expenses.empty:
            st.info("No expenses to edit or delete. Add some expenses first.")
        else:
            st.subheader("Select an expense to edit or delete:")
            
            # Create a display dataframe with index for selection
            display_df = st.session_state.expenses.copy()
            display_df['Amount_Display'] = display_df['Amount'].apply(lambda x: f"₹{x:.2f}")
            display_df['Summary'] = (
                display_df['Date'].astype(str) + " | " + 
                display_df['Category'] + " | " + 
                display_df['Description'] + " | " + 
                display_df['Amount_Display']
            )
            
            # Expense selection
            selected_expense_idx = st.selectbox(
                "Choose expense:",
                options=range(len(display_df)),
                format_func=lambda x: f"{x+1}. {display_df.loc[x, 'Summary']}",
                key="expense_selector"
            )
            
            if selected_expense_idx is not None:
                selected_expense = st.session_state.expenses.iloc[selected_expense_idx]
                
                st.markdown("---")
                
                # Edit or Delete options
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("✏️ Edit Expense")
                    
                    # Edit form
                    with st.form("edit_expense_form"):
                        edit_date = st.date_input(
                            "Date", 
                            value=pd.to_datetime(selected_expense['Date']).date(),
                            max_value=date.today()
                        )
                        edit_category = st.selectbox(
                            "Category", 
                            options=CATEGORIES,
                            index=CATEGORIES.index(selected_expense['Category'])
                        )
                        edit_description = st.text_input(
                            "Description", 
                            value=selected_expense['Description']
                        )
                        edit_amount = st.number_input(
                            "Amount ($)", 
                            min_value=0.01, 
                            value=float(selected_expense['Amount']),
                            step=0.01, 
                            format="%.2f"
                        )
                        
                        if st.form_submit_button("💾 Update Expense", type="primary"):
                            # Validation
                            if not edit_description.strip():
                                st.error("Description cannot be empty!")
                            elif edit_amount <= 0:
                                st.error("Amount must be greater than zero!")
                            else:
                                # Update the expense
                                st.session_state.expenses.loc[selected_expense_idx, 'Date'] = edit_date
                                st.session_state.expenses.loc[selected_expense_idx, 'Category'] = edit_category
                                st.session_state.expenses.loc[selected_expense_idx, 'Description'] = edit_description.strip()
                                st.session_state.expenses.loc[selected_expense_idx, 'Amount'] = edit_amount
                                
                                st.success("✅ Expense updated successfully!")
                                st.rerun()
                
                with col2:
                    st.subheader("🗑️ Delete Expense")
                    
                    # Show expense details
                    st.info(f"""
                    **Date:** {selected_expense['Date']}  
                    **Category:** {selected_expense['Category']}  
                    **Description:** {selected_expense['Description']}  
                    **Amount:** ₹{selected_expense['Amount']:.2f}
                    """)
                    
                    # Delete button with confirmation
                    if st.button("🗑️ Delete This Expense", type="secondary", key="delete_btn"):
                        if st.session_state.get('confirm_delete', False):
                            if delete_expense(selected_expense_idx):
                                st.success("✅ Expense deleted successfully!")
                                st.session_state.confirm_delete = False
                                st.rerun()
                            else:
                                st.error("❌ Error deleting expense!")
                        else:
                            st.session_state.confirm_delete = True
                            st.warning("⚠️ Click again to confirm deletion!")
                    
                    # Reset confirmation if different expense is selected
                    if st.session_state.get('last_selected_idx') != selected_expense_idx:
                        st.session_state.confirm_delete = False
                        st.session_state.last_selected_idx = selected_expense_idx
                
                # Bulk delete option
                st.markdown("---")
                st.subheader("🗑️ Bulk Delete")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    if st.button("🗑️ Delete All Filtered Expenses", type="secondary"):
                        if st.session_state.get('confirm_bulk_delete', False):
                            # Apply current filters to get expenses to delete
                            if len(date_range) == 2:
                                filtered_df = filter_expenses(
                                    st.session_state.expenses,
                                    categories=selected_categories,
                                    date_range=date_range,
                                    min_amount=min_amount if min_amount > 0 else None,
                                    max_amount=max_amount if max_amount < 10000 else None
                                )
                            else:
                                filtered_df = st.session_state.expenses
                            
                            # Delete filtered expenses
                            if not filtered_df.empty:
                                # Get indices of filtered expenses
                                indices_to_delete = filtered_df.index.tolist()
                                st.session_state.expenses = st.session_state.expenses.drop(indices_to_delete).reset_index(drop=True)
                                st.success(f"✅ Deleted {len(indices_to_delete)} expenses!")
                            else:
                                st.info("No expenses match current filters.")
                            
                            st.session_state.confirm_bulk_delete = False
                            st.rerun()
                        else:
                            st.session_state.confirm_bulk_delete = True
                            st.warning("⚠️ This will delete all expenses matching current filters. Click again to confirm!")
                
                with col2:
                    # Show count of expenses that would be deleted
                    if len(date_range) == 2:
                        filtered_df = filter_expenses(
                            st.session_state.expenses,
                            categories=selected_categories,
                            date_range=date_range,
                            min_amount=min_amount if min_amount > 0 else None,
                            max_amount=max_amount if max_amount < 10000 else None
                        )
                    else:
                        filtered_df = st.session_state.expenses
                    
                    st.info(f"📊 {len(filtered_df)} expenses match current filters")

if __name__ == "__main__":
    main()