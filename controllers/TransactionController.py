
import math
import pandas as pd

from models.invoice import (
    get_invoice,
    get_all_invoices,
    get_invoice_by_card,
    get_invoice_by_type,
    get_invoice_by_card_and_type,
    setup_invoice,
    update_invoice,
    delete_invoice
)

from models.cards import (
    get_card,
    get_all_cards
)


class TransactionController:

    TRANSACTION_TYPES = [
        "Shopping",
        "Transfer",
        "Withdrawal",
        "Deposit"
    ]

    VIEW_COLUMNS = [
        "Card Number",
        "Transaction ID",
        "Amount",
        "Amount Paid",
        "Transaction Type",
        "Fraud Flag"
    ]


    def get_all_transactions(self):

        invoices = get_all_invoices()

        return self._format_transactions(invoices)


    def _format_transactions(self, invoices):

        if invoices is None or invoices.empty:
            return pd.DataFrame(columns=self.VIEW_COLUMNS)

        result = invoices.copy()

        result = result.rename(columns={
            "card_id": "Card Number",
            "transaction_id": "Transaction ID",
            "amount": "Amount",
            "amount_paid": "Amount Paid",
            "transaction_type": "Transaction Type",
            "fraud_flag": "Fraud Flag"
        })

        return result[self.VIEW_COLUMNS].reset_index(drop=True)


    def get_transaction_by_id(self, transaction_id):

        if transaction_id is None or not str(transaction_id).strip():
            return None, "Please enter a Transaction ID"

        transaction = get_invoice(str(transaction_id).strip())

        if transaction is None:
            return None, "Transaction not found"

        return transaction, "Transaction found"


    def get_transactions_by_card(self, card_id):

        if card_id is None or not str(card_id).strip():
            return pd.DataFrame(columns=self.VIEW_COLUMNS)

        invoices = get_invoice_by_card(str(card_id).strip())

        if invoices is None:
            return pd.DataFrame(columns=self.VIEW_COLUMNS)

        return self._format_transactions(invoices)


    def search_transactions(self, keyword):

        transactions = self.get_all_transactions()

        if keyword is None or not str(keyword).strip():
            return transactions

        keyword = str(keyword).strip().lower()

        mask = transactions.astype(str).apply(
            lambda column: column.str.lower().str.contains(
                keyword,
                regex=False,
                na=False
            )
        ).any(axis=1)

        return transactions[mask].reset_index(drop=True)


    def filter_by_type(self, transaction_type):

        if transaction_type == "All" or transaction_type is None:
            return self.get_all_transactions()

        if transaction_type not in self.TRANSACTION_TYPES:
            raise ValueError("Invalid transaction type")

        invoices = get_invoice_by_type(transaction_type)

        if invoices is None:
            return pd.DataFrame(columns=self.VIEW_COLUMNS)

        return self._format_transactions(invoices)


    def filter_transactions(
        self,
        keyword=None,
        transaction_type="All"
    ):

        transactions = self.get_all_transactions()

        if keyword is not None and str(keyword).strip():

            keyword = str(keyword).strip().lower()

            mask = transactions.astype(str).apply(
                lambda column: column.str.lower().str.contains(
                    keyword,
                    regex=False,
                    na=False
                )
            ).any(axis=1)

            transactions = transactions[mask]

        if transaction_type != "All":

            if transaction_type not in self.TRANSACTION_TYPES:
                raise ValueError("Invalid transaction type")

            transactions = transactions[
                transactions["Transaction Type"] == transaction_type
            ]

        return transactions.reset_index(drop=True)


    def sort_transactions(
        self,
        sort_by="Transaction ID",
        ascending=True
    ):

        transactions = self.get_all_transactions()

        if sort_by not in self.VIEW_COLUMNS:
            raise ValueError("Invalid sorting column")

        result = transactions.copy()

        if sort_by in [
            "Transaction ID",
            "Amount",
            "Amount Paid"
        ]:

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

    def validate_transaction(
        self,
        card_id,
        amount,
        amount_paid,
        transaction_type,
        fraud_flag
    ):

        if card_id is None or not str(card_id).strip():
            return False, "Card Number is required"


        card = get_card(str(card_id).strip())

        if card is None:
            return False, "Card does not exist"


        try:
            amount = float(amount)
            amount_paid = float(amount_paid)

        except (ValueError, TypeError):
            return False, "Amount must be numeric"

        if not math.isfinite(amount) or not math.isfinite(amount_paid):
            return False, "Amount must be finite"

        if amount < 0 or amount_paid < 0:
            return False, "Amount cannot be negative"


        if transaction_type not in self.TRANSACTION_TYPES:
            return False, "Invalid transaction type"


        if not isinstance(fraud_flag, bool):
            return False, "Fraud Flag must be True or False"

        return True, "Transaction is valid"


    def create_transaction(
        self,
        transaction_id,
        card_id,
        amount,
        amount_paid,
        transaction_type,
        fraud_flag
    ):

        if transaction_id is None or not str(transaction_id).strip():
            return False, "Transaction ID is required", None

        valid, message = self.validate_transaction(
            card_id,
            amount,
            amount_paid,
            transaction_type,
            fraud_flag
        )

        if not valid:
            return False, message, None

        try:

            transaction = setup_invoice(
                transaction_id=str(transaction_id).strip(),
                card_id=str(card_id).strip(),
                amount=float(amount),
                amount_paid=float(amount_paid),
                transaction_type=transaction_type,
                fraud_flag=fraud_flag
            )

            return True, "Transaction created successfully", transaction

        except ValueError as error:

            return False, str(error), None


    def edit_transaction(
        self,
        transaction_id,
        card_id,
        amount,
        amount_paid,
        transaction_type,
        fraud_flag
    ):

        existing = get_invoice(str(transaction_id))

        if existing is None:
            return False, "Transaction not found", None

        valid, message = self.validate_transaction(
            card_id,
            amount,
            amount_paid,
            transaction_type,
            fraud_flag
        )

        if not valid:
            return False, message, None

        try:

            transaction = update_invoice(
                transaction_id=str(transaction_id),
                card_id=str(card_id),
                amount=float(amount),
                amount_paid=float(amount_paid),
                transaction_type=transaction_type,
                fraud_flag=fraud_flag
            )

            return True, "Transaction updated successfully", transaction

        except ValueError as error:

            return False, str(error), None

    def remove_transaction(self, transaction_id):

        existing = get_invoice(str(transaction_id))

        if existing is None:
            return False, "Transaction not found"

        delete_invoice(str(transaction_id))

        return True, "Transaction deleted successfully"

    def connect_view(self, view):

        view.search_requested.connect(
            lambda key, keyword, filter_value:
            self.handle_search(
                view,
                key,
                keyword,
                filter_value
            )
        )

        view.page_requested.connect(
            lambda key:
            self.load_page(view, key)
        )


    def load_page(self, view, key):

        if key != "transactions":
            return

        transactions = self.get_all_transactions()

        view.set_rows(
            "transactions",
            transactions.values.tolist()
        )

    def handle_search(
        self,
        view,
        key,
        keyword,
        filter_value
    ):

        if key != "transactions":
            return

        transactions = self.filter_transactions(
            keyword=keyword,
            transaction_type=filter_value
        )

        view.set_rows(
            "transactions",
            transactions.values.tolist()
        )
