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
