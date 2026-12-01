
import pandas as pd


class TransactionController:

    TRANSACTION_TYPES = [
        "Shopping",
        "Transfer",
        "Withdrawal",
        "Deposit"
    ]

    DISPLAY_COLUMNS = [
        "Card Number",
        "Transaction ID",
        "Amount",
        "Amount Paid",
        "Transaction Type",
        "Fraud Flag"
    ]

    # Map View column names to possible Model column names
    COLUMN_ALIASES = {
        "Card Number": ["card_number", "card_id"],
        "Transaction ID": ["transaction_id"],
        "Amount": ["amount"],
        "Amount Paid": ["amount_paid"],
        "Transaction Type": ["transaction_type"],
        "Fraud Flag": ["fraud_flag"]
    }

    def __init__(self):
        pass

    # =====================================
    # 1. Prepare transaction data
    # =====================================

    def prepare_transactions(self, df):

        if not isinstance(df, pd.DataFrame):
            raise TypeError("Transactions must be a pandas DataFrame")

        result = df.copy()

        # Find the actual column names in the Model DataFrame
        rename_columns = {}

        for display_name, aliases in self.COLUMN_ALIASES.items():

            if display_name in result.columns:
                continue

            for alias in aliases:

                if alias in result.columns:
                    rename_columns[alias] = display_name
                    break

        result = result.rename(columns=rename_columns)

        missing_columns = [
            col for col in self.DISPLAY_COLUMNS
            if col not in result.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Missing transaction columns: {missing_columns}"
            )

        return result[self.DISPLAY_COLUMNS].copy()

    # =====================================
    # 2. Get all transactions
    # =====================================

    def get_all_transactions(self, df):

        return self.prepare_transactions(df)

    # =====================================
    # 3. Search by Transaction ID
    # =====================================

    def get_transaction_by_id(self, df, transaction_id):

        if transaction_id is None or not str(transaction_id).strip():
            return pd.DataFrame(columns=self.DISPLAY_COLUMNS)

        transactions = self.prepare_transactions(df)

        result = transactions[
            transactions["Transaction ID"].astype(str)
            == str(transaction_id).strip()
        ]

        return result.reset_index(drop=True)

    # =====================================
    # 4. Search by Card Number
    # =====================================

    def get_transactions_by_card(self, df, card_number):

        if card_number is None or not str(card_number).strip():
            return pd.DataFrame(columns=self.DISPLAY_COLUMNS)

        transactions = self.prepare_transactions(df)

        result = transactions[
            transactions["Card Number"].astype(str)
            == str(card_number).strip()
        ]

        return result.reset_index(drop=True)

    # =====================================
    # 5. Search transactions
    # =====================================

    def search_transactions(self, df, keyword):

        transactions = self.prepare_transactions(df)

        if keyword is None or not str(keyword).strip():
            return transactions

        keyword = str(keyword).strip().lower()

        # Search across all displayed columns
        mask = transactions.astype(str).apply(
            lambda column: column.str.lower().str.contains(
                keyword,
                regex=False,
                na=False
            )
        ).any(axis=1)

        return transactions[mask].reset_index(drop=True)

    # =====================================
    # 6. Filter by transaction type
    # =====================================

    def filter_by_type(self, df, transaction_type):

        transactions = self.prepare_transactions(df)

        if transaction_type is None or transaction_type == "All":
            return transactions

        if transaction_type not in self.TRANSACTION_TYPES:
            raise ValueError("Invalid transaction type")

        result = transactions[
            transactions["Transaction Type"].astype(str).str.lower()
            == transaction_type.lower()
        ]

        return result.reset_index(drop=True)

    # =====================================
    # 7. Filter by fraud flag
    # =====================================

    def filter_by_fraud(self, df, fraud_flag):

        transactions = self.prepare_transactions(df)

        if fraud_flag is None:
            return transactions

        result = transactions[
            transactions["Fraud Flag"].astype(str).str.lower()
            == str(fraud_flag).lower()
        ]

        return result.reset_index(drop=True)

    # =====================================
    # 8. Combined search and filtering
    # =====================================

    def filter_transactions(
        self,
        df,
        keyword=None,
        transaction_type="All",
        fraud_flag=None
    ):

        transactions = self.prepare_transactions(df)

        if keyword is not None and str(keyword).strip():

            transactions = self.search_transactions(
                transactions,
                keyword
            )

        if transaction_type != "All":

            transactions = self.filter_by_type(
                transactions,
                transaction_type
            )

        if fraud_flag is not None:

            transactions = self.filter_by_fraud(
                transactions,
                fraud_flag
            )

        return transactions.reset_index(drop=True)

    # =====================================
    # 9. Sort transactions
    # =====================================

    def sort_transactions(
        self,
        df,
        sort_by="Transaction ID",
        ascending=True
    ):

        transactions = self.prepare_transactions(df)

        allowed_columns = self.DISPLAY_COLUMNS

        if sort_by not in allowed_columns:
            raise ValueError("Invalid sorting column")

        result = transactions.copy()

        # Convert numeric columns for correct numerical sorting
        if sort_by in ["Amount", "Amount Paid", "Transaction ID"]:
            result[sort_by] = pd.to_numeric(
                result[sort_by],
                errors="coerce"
            )

        result = result.sort_values(
            by=sort_by,
            ascending=ascending,
            na_position="last"
        )

        return result.reset_index(drop=True)

    # =====================================
    # 10. Validate transaction data
    # =====================================

    def validate_transaction(self, transaction):

        required_fields = [
            "Card Number",
            "Amount",
            "Amount Paid",
            "Transaction Type",
            "Fraud Flag"
        ]

        for field in required_fields:

            if field not in transaction:
                return False, f"Missing field: {field}"

        if not str(transaction["Card Number"]).strip():
            return False, "Card Number cannot be empty"

        try:
            amount = float(transaction["Amount"])
            amount_paid = float(transaction["Amount Paid"])

        except (ValueError, TypeError):
            return False, "Amount and Amount Paid must be numbers"

        if amount < 0 or amount_paid < 0:
            return False, "Amounts cannot be negative"

        if transaction["Transaction Type"] not in self.TRANSACTION_TYPES:
            return False, "Invalid transaction type"

        fraud_flag = str(transaction["Fraud Flag"]).lower()

        if fraud_flag not in ["true", "false", "1", "0"]:
            return False, "Fraud Flag must be True or False"

        return True, "Transaction data is valid"
