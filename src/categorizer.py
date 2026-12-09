"""Keyword-based transaction categorizer module using whole-word matching."""

import re

# Default mapping of category names to lowercase keywords for matching descriptions.
# More specific categories (like Refund, Salary, UPI Transfer) are placed first.
CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "Refund": ["refund", "cashback", "reversal"],
    "Salary": ["salary", "stipend", "payroll", "bonus"],
    "Freelance": ["freelance", "tutoring", "consulting", "bug fix"],
    "UPI Transfer": ["upi", "transfer"],
    "Rent": ["rent", "flat", "hostel", "pg", "paying guest", "maintenance"],
    "Bills": [
        "bescom",
        "electricity",
        "jio",
        "airtel",
        "broadband",
        "wifi",
        "recharge",
        "postpaid",
        "gas",
        "lpg",
        "indane",
        "bill",
    ],
    "Health": [
        "apollo",
        "pharmacy",
        "medicine",
        "1mg",
        "cultfit",
        "checkup",
        "hospital",
        "doctor",
        "clinic",
        "vitamins",
    ],
    "Entertainment": [
        "netflix",
        "spotify",
        "pvr",
        "bookmyshow",
        "movie",
        "cinema",
        "show",
        "hotstar",
        "prime",
    ],
    "Transport": [
        "uber",
        "ola",
        "metro",
        "cab",
        "auto",
        "bike",
        "rapido",
        "train",
        "bus",
        "petrol",
        "fuel",
    ],
    "Food": [
        "swiggy",
        "zomato",
        "bigbasket",
        "blinkit",
        "dmart",
        "dominos",
        "chai",
        "coffee",
        "pizza",
        "biryani",
        "dosa",
        "breakfast",
        "lunch",
        "dinner",
        "groceries",
        "snacks",
        "roll",
        "instamart",
    ],
    "Shopping": [
        "amazon",
        "flipkart",
        "myntra",
        "shoes",
        "shirt",
        "t-shirts",
        "kurta",
        "backpack",
        "mouse",
        "laptop stand",
        "lights",
        "decor",
    ],
}


# Checks if a keyword appears as a whole word (or whole phrase) inside the description text.
def _matches_whole_word(keyword: str, text: str) -> bool:
    """Return True if keyword matches as a complete word/phrase in lowercase text.

    Example:
        _matches_whole_word("ola", "coca cola") -> False
        _matches_whole_word("ola", "ola cab") -> True
    """
    # \b ensures word boundaries so 'ola' will not match 'cola' and 'pg' will not match 'lpg'.
    pattern = rf"\b{re.escape(keyword)}\b"
    return re.search(pattern, text) is not None


# Matches a transaction description against whole-word keywords (case-insensitive) and returns a category.
def categorize_transaction(
    description: str,
    keywords: dict[str, list[str]] | None = None,
) -> str:
    """Detect a category from a transaction description, or return 'Uncategorized'.

    Example:
        categorize_transaction("Swiggy Dinner Biryani") -> "Food"
    """
    if not isinstance(description, str) or not description.strip():
        return "Uncategorized"

    # Convert description to lowercase so matching ignores upper/lower case letters.
    clean_text = description.strip().lower()
    mapping = CATEGORY_KEYWORDS if keywords is None else keywords

    if not isinstance(mapping, dict):
        print("Invalid keyword mapping provided. Returning 'Uncategorized'.")
        return "Uncategorized"

    for category, word_list in mapping.items():
        if not isinstance(word_list, list):
            continue
        for keyword in word_list:
            if isinstance(keyword, str) and keyword.strip():
                clean_keyword = keyword.strip().lower()
                if _matches_whole_word(clean_keyword, clean_text):
                    return category

    return "Uncategorized"


# Adds a new keyword to a category so users can teach the categorizer new words.
def add_keyword(
    category: str,
    keyword: str,
    keywords: dict[str, list[str]] | None = None,
) -> bool:
    """Add a new lowercase keyword under a category. Returns True on success.

    Example:
        add_keyword("Food", "kfc") -> True
    """
    if not isinstance(category, str) or not category.strip():
        print("Category name cannot be empty.")
        return False

    if not isinstance(keyword, str) or not keyword.strip():
        print("Keyword cannot be empty.")
        return False

    mapping = CATEGORY_KEYWORDS if keywords is None else keywords
    if not isinstance(mapping, dict):
        print("Invalid keyword dictionary.")
        return False

    clean_category = category.strip()
    clean_keyword = keyword.strip().lower()

    # Create the category list if it does not exist yet.
    if clean_category not in mapping:
        mapping[clean_category] = []

    if clean_keyword not in mapping[clean_category]:
        mapping[clean_category].append(clean_keyword)

    return True


# Fills in missing or 'Uncategorized' categories for a list of transaction dictionaries.
def categorize_all(
    transactions: list[dict],
    overwrite: bool = False,
    keywords: dict[str, list[str]] | None = None,
) -> list[dict]:
    """Return a new list of transactions with auto-detected categories.

    Example:
        categorize_all([{"description": "Uber Auto", "category": "Uncategorized"}])
    """
    if not isinstance(transactions, list):
        print("Transactions must be a list.")
        return []

    updated_list: list[dict] = []
    for tx in transactions:
        if not isinstance(tx, dict):
            continue

        # Copy each dictionary so the original list is not modified unexpectedly.
        tx_copy = dict(tx)
        current_cat = str(tx_copy.get("category", "")).strip()

        # Only auto-categorize when overwrite is True or category is missing/Uncategorized.
        if overwrite or not current_cat or current_cat.lower() == "uncategorized":
            tx_copy["category"] = categorize_transaction(
                str(tx_copy.get("description", "")),
                keywords=keywords,
            )

        updated_list.append(tx_copy)

    return updated_list


# Returns the list of all category names available in the keyword dictionary.
def get_supported_categories(keywords: dict[str, list[str]] | None = None) -> list[str]:
    """Return all category names defined in the keyword dictionary.

    Example:
        get_supported_categories() -> ["Refund", "Salary", ...]
    """
    mapping = CATEGORY_KEYWORDS if keywords is None else keywords
    if not isinstance(mapping, dict):
        return []
    return list(mapping.keys())
