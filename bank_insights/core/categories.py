"""The single source of truth for the category taxonomy (CLAUDE.md: defined in one place).

Phase 1 only defines the enum; phase 2 (LLM categorization) will reference it in the
structured-output schema and the eval harness. Changing this list invalidates the eval
set, so treat additions as a reviewed change, not a quick edit.
"""

from enum import StrEnum


class Category(StrEnum):
    """Spending/income categories. StrEnum members serialize as plain strings,
    so they can be stored in SQLite and JSON without conversion glue.
    """

    GROCERIES = "groceries"
    RESTAURANTS = "restaurants"
    TRANSPORT = "transport"
    HOUSING = "housing"
    UTILITIES = "utilities"
    SUBSCRIPTIONS = "subscriptions"
    HEALTH = "health"
    SHOPPING = "shopping"
    TRAVEL = "travel"
    ENTERTAINMENT = "entertainment"
    EDUCATION = "education"
    LOAN_PAYMENT = "loan_payment"
    FEES = "fees"
    INCOME = "income"
    TRANSFER = "transfer"
    OTHER = "other"


# One-line definitions used verbatim in the categorization prompt and shown to
# human labelers — model and labelers must work from the same instructions,
# otherwise eval "accuracy" measures prompt/label disagreement, not model quality.
CATEGORY_DESCRIPTIONS: dict[Category, str] = {
    Category.GROCERIES: "Supermarkets and food stores for home cooking",
    Category.RESTAURANTS: "Eating and drinking out: restaurants, cafes, bars, delivery",
    Category.TRANSPORT: "Local transit, trains, taxis, fuel, car sharing",
    Category.HOUSING: "Rent, mortgage payments, home insurance",
    Category.UTILITIES: "Electricity, gas, water, internet, mobile plans",
    Category.SUBSCRIPTIONS: "Recurring digital services: streaming, software, memberships",
    Category.HEALTH: "Pharmacies, doctors, health insurance, fitness",
    Category.SHOPPING: "Retail goods: clothing, electronics, household items",
    Category.TRAVEL: "Flights, hotels, holiday bookings",
    Category.ENTERTAINMENT: "Cinema, concerts, games, events",
    Category.EDUCATION: "Courses, books, tuition, learning platforms",
    Category.LOAN_PAYMENT: "Loan installments and credit repayments",
    Category.FEES: "Bank fees, card fees, interest charges",
    Category.INCOME: "Salary, refunds, incoming payments for work",
    Category.TRANSFER: "Transfers between own accounts, ATM withdrawals",
    Category.OTHER: "Anything that clearly fits no other category",
}
