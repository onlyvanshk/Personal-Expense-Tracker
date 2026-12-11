import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from datetime import date

st.set_page_config(
    page_title="Personal Expense Tracker",
    page_icon="💰",
    layout="wide"
)

DATA_FOLDER = Path("data")
CSV_FILE = DATA_FOLDER / "transactions.csv"

COLUMNS = ["Date", "Type", "Category", "Description", "Amount"]

INCOME_CATEGORIES = ["Salary", "Business", "Freelance", "Other Income"]
EXPENSE_CATEGORIES = [
    "Food", "Shopping", "Travel", "Education",
    "Bills", "Entertainment", "Health", "Rent", "Other"
]

DATA_FOLDER.mkdir(exist_ok=True)

if not CSV_FILE.exists() or CSV_FILE.stat().st_size == 0:
    pd.DataFrame(columns=COLUMNS).to_csv(CSV_FILE, index=False)


def load_data():
    try:
        data = pd.read_csv(CSV_FILE)
    except (pd.errors.EmptyDataError, FileNotFoundError):
        data = pd.DataFrame(columns=COLUMNS)

    for column in COLUMNS:
        if column not in data.columns:
            data[column] = pd.Series(dtype="object")

    data = data[COLUMNS]

    if not data.empty:
        data["Date"] = pd.to_datetime(data["Date"], errors="coerce")
        data["Amount"] = pd.to_numeric(data["Amount"], errors="coerce")
        data = data.dropna(subset=["Date", "Amount"])
        data["Type"] = data["Type"].astype(str)
        data["Category"] = data["Category"].astype(str)
        data["Description"] = data["Description"].astype(str)

    return data


def save_data(data):
    data_to_save = data.copy()
    if not data_to_save.empty:
        data_to_save["Date"] = pd.to_datetime(
            data_to_save["Date"]
        ).dt.strftime("%Y-%m-%d")
    data_to_save.to_csv(CSV_FILE, index=False)


def format_rupees(amount):
    return f"₹{amount:,.2f}"


def get_totals(data):
    income = data.loc[data["Type"] == "Income", "Amount"].sum()
    expenses = data.loc[data["Type"] == "Expense", "Amount"].sum()
    savings = income - expenses
    return income, expenses, savings


df = load_data()

st.sidebar.title("💰 Expense Tracker")
st.sidebar.write("Manage your personal finances.")
page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Add Transaction", "Transaction History", "Expense Analysis"]
)

if page == "Dashboard":
    st.title("💰 Personal Expense Tracker")
    st.header("Dashboard")
    st.write("A simple place to record and understand your money.")

    if df.empty:
        st.info("No transactions have been added yet. Open **Add Transaction** to get started.")
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Income", "₹0.00")
        col2.metric("Total Expenses", "₹0.00")
        col3.metric("Savings", "₹0.00")
    else:
        available_months = sorted(
            df["Date"].dt.strftime("%Y-%m").unique(),
            reverse=True
        )
        selected_month = st.selectbox("Choose a month", available_months)
        month_data = df[df["Date"].dt.strftime("%Y-%m") == selected_month]

        income, expenses, savings = get_totals(month_data)

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Income", format_rupees(income))
        col2.metric("Total Expenses", format_rupees(expenses))
        col3.metric("Savings", format_rupees(savings))

        if income > 0:
            savings_rate = (savings / income) * 100
            st.caption(f"Savings rate: {savings_rate:.1f}% of income")
        else:
            st.caption("Savings rate is not available because there is no income recorded for this month.")

        st.subheader("Recent Transactions")
        recent = month_data.sort_values("Date", ascending=False).head(5)
        recent_display = recent.copy()
        recent_display["Date"] = recent_display["Date"].dt.strftime("%d-%m-%Y")
        st.dataframe(recent_display, use_container_width=True, hide_index=True)

elif page == "Add Transaction":
    st.title("➕ Add Transaction")
    st.header("Enter transaction details")
    st.write("Choose whether the record is income or an expense.")

    with st.form("add_transaction_form"):
        transaction_type = st.radio(
            "Transaction type",
            ["Income", "Expense"],
            horizontal=True
        )

        if transaction_type == "Income":
            categories = INCOME_CATEGORIES
        else:
            categories = EXPENSE_CATEGORIES

        category = st.selectbox("Category", categories)
        description = st.text_input(
            "Description",
            placeholder="Example: Monthly salary"
        )
        amount = st.number_input("Amount (₹)", min_value=0.0, step=100.0)
        transaction_date = st.date_input("Date", value=date.today())

        submitted = st.form_submit_button("Save Transaction")

        if submitted:
            if not description.strip():
                st.error("Please enter a description.")
            elif amount <= 0:
                st.error("Amount must be greater than zero.")
            else:
                new_record = pd.DataFrame([{
                    "Date": pd.to_datetime(transaction_date),
                    "Type": transaction_type,
                    "Category": category,
                    "Description": description.strip(),
                    "Amount": float(amount)
                }])

                updated_data = pd.concat([df, new_record], ignore_index=True)
                save_data(updated_data)
                st.success("Transaction saved successfully!")
                st.rerun()

elif page == "Transaction History":
    st.title("📋 Transaction History")
    st.header("View your records")

    if df.empty:
        st.info("There are no transactions to display. Add your first transaction.")
    else:
        col1, col2 = st.columns(2)
        with col1:
            type_filter = st.selectbox(
                "Filter by type",
                ["All", "Income", "Expense"]
            )
        with col2:
            category_options = ["All"] + sorted(
                df["Category"].dropna().unique().tolist()
            )
            category_filter = st.selectbox(
                "Filter by category",
                category_options
            )

        filtered = df.copy()

        if type_filter != "All":
            filtered = filtered[filtered["Type"] == type_filter]

        if category_filter != "All":
            filtered = filtered[filtered["Category"] == category_filter]

        search_text = st.text_input("Search description")
        if search_text:
            filtered = filtered[
                filtered["Description"].str.contains(
                    search_text, case=False, na=False
                )
            ]

        display_data = filtered.sort_values("Date", ascending=False).copy()
        display_data["Date"] = display_data["Date"].dt.strftime("%d-%m-%Y")
        st.dataframe(display_data, use_container_width=True, hide_index=True)
        st.write(f"Records displayed: **{len(filtered)}**")

        st.subheader("Delete a transaction")
        st.caption("Choose a record from the list below. Deletion cannot be undone.")

        delete_options = {
            (
                f"{row_number + 1}. "
                f"{row['Date'].strftime('%d-%m-%Y')} | "
                f"{row['Type']} | {row['Description']} | "
                f"{format_rupees(row['Amount'])}"
            ): row_number
            for row_number, row in df.iterrows()
        }

        selected_record = st.selectbox(
            "Select transaction to delete",
            list(delete_options.keys())
        )

        if st.button("Delete selected transaction", type="secondary"):
            row_index = delete_options[selected_record]
            updated_data = df.drop(index=row_index).reset_index(drop=True)
            save_data(updated_data)
            st.success("Transaction deleted.")
            st.rerun()

elif page == "Expense Analysis":
    st.title("📊 Expense Analysis")
    st.header("Understand your spending")
    st.write("Charts are created from the transactions you have entered.")

    if df.empty:
        st.info("Add some transactions first to see your charts.")
    else:
        expense_data = df[df["Type"] == "Expense"].copy()

        if expense_data.empty:
            st.info("There are no expense records yet. Add an expense to see expense charts.")
        else:
            st.subheader("1. Expense by category")
            category_totals = expense_data.groupby("Category")["Amount"].sum()

            fig, ax = plt.subplots(figsize=(4.5, 3.4))
            wedges, texts, autotexts = ax.pie(
                category_totals.values,
                labels=None,
                autopct="%1.1f%%",
                startangle=90,
                pctdistance=0.78,
                textprops={"fontsize": 8},
                wedgeprops={
                    "width": 0.42,
                    "edgecolor": "white"
                }
            )

            ax.set_title("Expense Distribution", fontsize=11, pad=10)
            ax.legend(
                wedges,
                category_totals.index,
                title="Categories",
                loc="center left",
                bbox_to_anchor=(1.0, 0.5),
                fontsize=8,
                title_fontsize=9,
                frameon=False
            )
            ax.set_aspect("equal")
            fig.tight_layout()
            st.pyplot(fig, use_container_width=False)
            plt.close(fig)

        st.subheader("2. Monthly income and expenses")
        df["Month"] = df["Date"].dt.to_period("M").astype(str)
        monthly_summary = df.pivot_table(
            index="Month",
            columns="Type",
            values="Amount",
            aggfunc="sum",
            fill_value=0
        )

        for column in ["Income", "Expense"]:
            if column not in monthly_summary.columns:
                monthly_summary[column] = 0

        monthly_summary = monthly_summary[["Income", "Expense"]].sort_index()
        st.bar_chart(monthly_summary)

        if not expense_data.empty:
            st.subheader("3. Monthly expense trend")
            expense_data["Month"] = expense_data["Date"].dt.to_period("M").astype(str)
            monthly_expenses = (
                expense_data.groupby("Month")["Amount"].sum().sort_index()
            )
            st.line_chart(monthly_expenses)

        total_income, total_expenses, total_savings = get_totals(df)
        st.subheader("Overall summary")
        col1, col2, col3 = st.columns(3)
        col1.metric("All-time Income", format_rupees(total_income))
        col2.metric("All-time Expenses", format_rupees(total_expenses))
        col3.metric("All-time Savings", format_rupees(total_savings))

st.sidebar.divider()
st.sidebar.caption("Created with Python, Pandas and Streamlit.")
