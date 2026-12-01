from collections.abc import Iterable, Mapping
from numbers import Integral, Real
import math

import pandas as pd

from models.data_manager import DataManager


class CustomerValidator:
    """Validates customer payloads and lookup queries before they reach the model."""

    REQUIRED_CREATE_FIELDS: tuple[str, ...] = (
        "name",
        "surname",
        "city",
        "email",
        "phone",
        "password",
    )
    OPTIONAL_CREATE_FIELDS: tuple[str, ...] = ("customer_id", "user_id")
    EDITABLE_FIELDS: tuple[str, ...] = (
        "user_id",
        "name",
        "surname",
        "city",
        "email",
        "phone",
        "password",
    )
    ALLOWED_CREATE_FIELDS: frozenset[str] = frozenset(
        REQUIRED_CREATE_FIELDS + OPTIONAL_CREATE_FIELDS
    )
    ALLOWED_EDIT_FIELDS: frozenset[str] = frozenset(EDITABLE_FIELDS)

    def validate_id(self, value: object, field_name: str = "customer_id") -> int:
        """Validate a positive integer ID (supports Python int and NumPy integers)."""
        if isinstance(value, bool) or not isinstance(value, Integral):
            raise TypeError(f"{field_name} must be an integer.")
        int_value = int(value)
        if int_value <= 0:
            raise ValueError(f"{field_name} must be a positive integer.")
        return int_value

    def validate_non_empty_str(
        self,
        value: object,
        field_name: str,
        *,
        strip_value: bool = True,
    ) -> str:
        """Validate that value is a non-empty string."""
        if not isinstance(value, str):
            raise TypeError(f"{field_name} must be a string.")
        if not value.strip():
            raise ValueError(f"{field_name} must be a non-empty string.")
        return value.strip() if strip_value else value

    def validate_email(self, value: object) -> str:
        """Validate a basic email address format."""
        email = self.validate_non_empty_str(value, "email")
        if any(ch.isspace() for ch in email) or email.count("@") != 1:
            raise ValueError("email must be a valid email address.")
        local, domain = email.split("@")
        domain_parts = domain.split(".")
        if not local or len(domain_parts) < 2 or not all(domain_parts):
            raise ValueError("email must be a valid email address.")
        return email

    def validate_phone(self, value: object) -> str:
        """Validate an 11-digit phone number stored as a string (preserves leading zeros)."""
        if not isinstance(value, str):
            raise TypeError("phone must be a string (e.g. '07123456789').")
        cleaned = value.strip().replace(" ", "").replace("-", "")
        if not cleaned.isdigit() or len(cleaned) != 11:
            raise ValueError("phone must contain exactly 11 digits.")
        return cleaned

    def validate_card_id(self, value: object) -> int | str:
        """Validate a card_id accepted by DataManager (positive int or non-empty string)."""
        if isinstance(value, bool):
            raise TypeError("card_id must be a positive integer or non-empty string.")
        if isinstance(value, Integral):
            return self.validate_id(value, "card_id")
        if isinstance(value, str):
            return self.validate_non_empty_str(value, "card_id")
        raise TypeError("card_id must be a positive integer or non-empty string.")

    def _validate_field(self, field_name: str, value: object) -> object:
        if field_name in ("customer_id", "user_id"):
            return self.validate_id(value, field_name)
        if field_name in ("name", "surname", "city"):
            return self.validate_non_empty_str(value, field_name)
        if field_name == "email":
            return self.validate_email(value)
        if field_name == "phone":
            return self.validate_phone(value)
        if field_name == "password":
            return self.validate_non_empty_str(value, "password", strip_value=False)
        if field_name == "card_id":
            return self.validate_card_id(value)
        raise ValueError(f"Unsupported field: {field_name!r}")

    def validate_create(self, customer_data: Mapping[str, object]) -> dict[str, object]:
        """Validate and normalize data for creating a new customer."""
        if not isinstance(customer_data, Mapping):
            raise TypeError("customer_data must be a dictionary.")

        unknown_keys = set(customer_data.keys()) - self.ALLOWED_CREATE_FIELDS
        if unknown_keys:
            raise ValueError(f"Unexpected key(s): {', '.join(sorted(unknown_keys))}")

        for key in self.REQUIRED_CREATE_FIELDS:
            if key not in customer_data:
                raise KeyError(f"Missing required key: {key}")

        cleaned: dict[str, object] = {}
        for key in self.REQUIRED_CREATE_FIELDS:
            cleaned[key] = self._validate_field(key, customer_data[key])

        for optional_key in self.OPTIONAL_CREATE_FIELDS:
            value = customer_data.get(optional_key)
            cleaned[optional_key] = (
                None if value is None else self._validate_field(optional_key, value)
            )

        return cleaned

    def validate_update(self, updates: Mapping[str, object]) -> dict[str, object]:
        """Validate partial customer updates; customer_id cannot be modified."""
        if not isinstance(updates, Mapping):
            raise TypeError("updates must be a dictionary.")
        if "customer_id" in updates:
            raise ValueError("customer_id cannot be changed.")
        if not updates:
            raise ValueError("At least one field must be provided for update.")

        unknown_keys = set(updates.keys()) - self.ALLOWED_EDIT_FIELDS
        if unknown_keys:
            raise ValueError(f"Invalid update field(s): {', '.join(sorted(unknown_keys))}")

        cleaned: dict[str, object] = {}
        for key, value in updates.items():
            cleaned[key] = self._validate_field(key, value)
        return cleaned

    def validate_lookup(self, value: object, lookup_type: str) -> object:
        """Validate a single lookup value received from the View."""
        if lookup_type not in ("customer_id", "user_id", "city", "email", "card_id"):
            raise ValueError(
                "Invalid lookup_type. Expected one of: "
                "'customer_id', 'user_id', 'city', 'email', 'card_id'."
            )
        return self._validate_field(lookup_type, value)


class CustomerController:
    """Controller managing customer validation, RBAC permissions, and DataManager access."""

    PUBLIC_COLUMNS: list[str] = [
        "customer_id",
        "user_id",
        "name",
        "surname",
        "city",
        "email",
        "phone",
    ]

    def __init__(
        self,
        data_manager: DataManager | None = None,
        current_user: object | None = None,
    ) -> None:
        self.data_manager = (
            data_manager if data_manager is not None else DataManager(auto_save=True)
        )
        self.validator = CustomerValidator()
        self.current_user = current_user

    def set_current_user(self, user: object | None) -> None:
        """Update the authenticated user context used for role-based access control."""
        self.current_user = user

    def reload(self) -> None:
        """Reload model tables from SQLite via DataManager."""
        self.data_manager.load()

    def save(self) -> bool:
        """Persist current model tables to SQLite via DataManager."""
        return self.data_manager.save()

    # ------------------------------------------------------------------
    # Role-based access control helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _is_missing(value: object) -> bool:
        if value is None:
            return True
        if isinstance(value, float) and math.isnan(value):
            return True
        if isinstance(value, (list, tuple, set, dict, pd.Series, pd.DataFrame)):
            return False
        try:
            return bool(pd.isna(value))
        except (TypeError, ValueError):
            return False

    @classmethod
    def _get_user_attr(cls, user: object, attr: str, default: object = None) -> object:
        if isinstance(user, Mapping):
            val = user.get(attr, default)
        elif hasattr(user, "get") and callable(user.get):
            val = user.get(attr, default)
        else:
            val = getattr(user, attr, default)
        return default if cls._is_missing(val) else val

    @classmethod
    def _normalize_role(cls, user: object) -> str:
        raw_role = cls._get_user_attr(user, "role")
        if not isinstance(raw_role, str) or not raw_role.strip():
            raise PermissionError("Current user does not have a valid role.")
        normalized = raw_role.strip().lower().replace(" ", "").replace("_", "")
        if normalized not in ("admin", "citydirector", "manager", "customer"):
            raise PermissionError(f"Unknown user role: {raw_role!r}")
        return normalized

    @classmethod
    def _same_id(cls, left: object, right: object) -> bool:
        if cls._is_missing(left) or cls._is_missing(right):
            return False
        if isinstance(left, Real) and not isinstance(left, bool) and float(left).is_integer():
            left = int(left)
        if isinstance(right, Real) and not isinstance(right, bool) and float(right).is_integer():
            right = int(right)
        return str(left).strip() == str(right).strip()

    def _filter_visible_customers(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.current_user is None or df.empty:
            return df.reset_index(drop=True)

        role = self._normalize_role(self.current_user)
        if role in ("admin", "manager"):
            return df.reset_index(drop=True)

        if role == "citydirector":
            user_city = self._get_user_attr(self.current_user, "city")
            if not isinstance(user_city, str) or not user_city.strip():
                return df.iloc[0:0].reset_index(drop=True)
            mask = df["city"].astype(str).str.strip().str.casefold() == user_city.strip().casefold()
            return df[mask].reset_index(drop=True)

        # Customer: read-only access to their own record only
        own_customer_id = self._get_user_attr(self.current_user, "customer_id")
        if own_customer_id is not None:
            mask = df["customer_id"].apply(lambda cid: self._same_id(cid, own_customer_id))
            return df[mask].reset_index(drop=True)

        own_user_id = self._get_user_attr(self.current_user, "user_id")
        if own_user_id is not None:
            mask = df["user_id"].apply(lambda uid: self._same_id(uid, own_user_id))
            return df[mask].reset_index(drop=True)

        own_email = self._get_user_attr(self.current_user, "email") or self._get_user_attr(
            self.current_user, "username"
        )
        if isinstance(own_email, str) and own_email.strip():
            mask = df["email"].astype(str).str.strip().str.casefold() == own_email.strip().casefold()
            return df[mask].reset_index(drop=True)

        return df.iloc[0:0].reset_index(drop=True)

    def _require_create_permission(self, cleaned_data: dict[str, object]) -> None:
        if self.current_user is None:
            return
        role = self._normalize_role(self.current_user)
        if role == "admin":
            return
        if role == "citydirector":
            user_city = self._get_user_attr(self.current_user, "city")
            target_city = str(cleaned_data["city"])
            if isinstance(user_city, str) and user_city.strip().casefold() == target_city.casefold():
                return
            raise PermissionError("City Directors can only create customers in their assigned city.")
        raise PermissionError("You do not have permission to create customers.")

    def _require_edit_permission(
        self,
        existing_row: pd.Series,
        updates: dict[str, object] | None = None,
    ) -> None:
        if self.current_user is None:
            return
        role = self._normalize_role(self.current_user)
        if role == "admin":
            return
        if role == "citydirector":
            user_city = self._get_user_attr(self.current_user, "city")
            if not isinstance(user_city, str) or not user_city.strip():
                raise PermissionError("City Director does not have an assigned city.")
            target_city = str(existing_row["city"]).strip().casefold()
            if target_city != user_city.strip().casefold():
                raise PermissionError("City Directors can only edit customers in their assigned city.")
            if updates and "city" in updates:
                new_city = str(updates["city"]).strip().casefold()
                if new_city != user_city.strip().casefold():
                    raise PermissionError("City Directors cannot move customers to another city.")
            return
        if role == "manager":
            assigned = self._get_user_attr(self.current_user, "assigned_customer_ids")
            if isinstance(assigned, Iterable) and not isinstance(assigned, (str, bytes)):
                if any(self._same_id(existing_row["customer_id"], cid) for cid in assigned):
                    return
            manager_user_id = self._get_user_attr(self.current_user, "user_id")
            if manager_user_id is not None and self._same_id(existing_row["user_id"], manager_user_id):
                return
            raise PermissionError("Managers can only edit customers assigned to them.")
        raise PermissionError("Customers cannot edit records.")

    def _require_delete_permission(self, existing_row: pd.Series) -> None:
        if self.current_user is None:
            return
        role = self._normalize_role(self.current_user)
        if role == "admin":
            return
        if role == "citydirector":
            user_city = self._get_user_attr(self.current_user, "city")
            if (
                isinstance(user_city, str)
                and user_city.strip().casefold() == str(existing_row["city"]).strip().casefold()
            ):
                return
            raise PermissionError("City Directors can only delete customers in their assigned city.")
        raise PermissionError("You do not have permission to delete customers.")

    def _format_output(self, df: pd.DataFrame, *, include_password: bool) -> pd.DataFrame:
        if include_password:
            return df.reset_index(drop=True)
        cols = [col for col in self.PUBLIC_COLUMNS if col in df.columns]
        return df[cols].reset_index(drop=True)

    # ------------------------------------------------------------------
    # Customer CRUD & queries
    # ------------------------------------------------------------------

    def create_customer(self, customer_data: Mapping[str, object]) -> pd.Series:
        """Validate and add a new customer via DataManager, returning the created row."""
        cleaned = self.validator.validate_create(customer_data)
        self._require_create_permission(cleaned)
        return self.data_manager.add_customer(
            name=str(cleaned["name"]),
            surname=str(cleaned["surname"]),
            city=str(cleaned["city"]),
            email=str(cleaned["email"]),
            phone=str(cleaned["phone"]),
            password=str(cleaned["password"]),
            customer_id=cleaned["customer_id"],  # type: ignore[arg-type]
            user_id=cleaned["user_id"],  # type: ignore[arg-type]
        )

    def get_all_customers(
        self,
        *,
        city: str | None = None,
        user_id: int | None = None,
        email: str | None = None,
        include_password: bool = False,
    ) -> pd.DataFrame:
        """Return customers matching optional filters, scoped by current_user permissions."""
        clean_city = (
            self.validator.validate_non_empty_str(city, "city") if city is not None else None
        )
        clean_user_id = (
            self.validator.validate_id(user_id, "user_id") if user_id is not None else None
        )
        clean_email = (
            self.validator.validate_email(email) if email is not None else None
        )
        df = self.data_manager.get_customers(
            city=clean_city,
            user_id=clean_user_id,
            email=clean_email,
        )
        visible = self._filter_visible_customers(df)
        return self._format_output(visible, include_password=include_password)

    def get_customer_by_id(
        self,
        customer_id: int,
        *,
        include_password: bool = False,
    ) -> pd.DataFrame:
        """Return a DataFrame containing the customer matching customer_id (if visible)."""
        clean_id = self.validator.validate_id(customer_id, "customer_id")
        df = self.data_manager.get_customer_by_id(clean_id)
        visible = self._filter_visible_customers(df)
        return self._format_output(visible, include_password=include_password)

    def get_customer_by_card(
        self,
        card_id: int | str,
        *,
        include_password: bool = False,
    ) -> pd.DataFrame:
        """Return the customer owning card_id (if visible to current_user)."""
        clean_card_id = self.validator.validate_card_id(card_id)
        df = self.data_manager.get_customer_by_card(clean_card_id)
        visible = self._filter_visible_customers(df)
        return self._format_output(visible, include_password=include_password)

    def search_customers_by_name(
        self,
        query: str,
        *,
        include_password: bool = False,
    ) -> pd.DataFrame:
        """Case-insensitive substring search across customer name and surname."""
        clean_query = self.validator.validate_non_empty_str(query, "query").casefold()
        visible = self._filter_visible_customers(self.data_manager.get_customers())
        if visible.empty:
            return self._format_output(visible, include_password=include_password)
        full_name = (
            visible["name"].astype(str).str.strip()
            + " "
            + visible["surname"].astype(str).str.strip()
        ).str.casefold()
        matches = visible[full_name.str.contains(clean_query, regex=False)]
        return self._format_output(matches, include_password=include_password)

    def return_customer_data(
        self,
        data: object,
        lookup_type: str,
        *,
        include_password: bool = False,
    ) -> pd.DataFrame:
        """Validate a lookup query and return matching customer rows as a DataFrame."""
        validated = self.validator.validate_lookup(data, lookup_type)
        if lookup_type == "customer_id":
            return self.get_customer_by_id(validated, include_password=include_password)  # type: ignore[arg-type]
        if lookup_type == "card_id":
            return self.get_customer_by_card(validated, include_password=include_password)  # type: ignore[arg-type]
        if lookup_type == "user_id":
            return self.get_all_customers(user_id=validated, include_password=include_password)  # type: ignore[arg-type]
        if lookup_type == "city":
            return self.get_all_customers(city=validated, include_password=include_password)  # type: ignore[arg-type]
        return self.get_all_customers(email=validated, include_password=include_password)  # type: ignore[arg-type]

    def update_customer(
        self,
        customer_id: int,
        updates: Mapping[str, object],
    ) -> bool:
        """Validate and update mutable fields for customer_id (customer_id cannot change)."""
        clean_id = self.validator.validate_id(customer_id, "customer_id")
        cleaned_updates = self.validator.validate_update(updates)

        if self.current_user is not None and self._normalize_role(self.current_user) == "customer":
            raise PermissionError("Customers cannot edit records.")

        existing = self.data_manager.get_customer_by_id(clean_id)
        if existing.empty:
            return False

        self._require_edit_permission(existing.iloc[0], cleaned_updates)
        return self.data_manager.update_customer(clean_id, **cleaned_updates)  # type: ignore[arg-type]

    def delete_customer(self, customer_id: int) -> bool:
        """Delete the customer matching customer_id if permitted."""
        clean_id = self.validator.validate_id(customer_id, "customer_id")

        if self.current_user is not None:
            role = self._normalize_role(self.current_user)
            if role in ("customer", "manager"):
                raise PermissionError("You do not have permission to delete customers.")

        existing = self.data_manager.get_customer_by_id(clean_id)
        if existing.empty:
            return False

        self._require_delete_permission(existing.iloc[0])
        return self.data_manager.delete_customer(clean_id)

    # ------------------------------------------------------------------
    # Related customer records & balance
    # ------------------------------------------------------------------

    def _ensure_customer_visible(self, customer_id: int) -> pd.DataFrame:
        clean_id = self.validator.validate_id(customer_id, "customer_id")
        raw = self.data_manager.get_customer_by_id(clean_id)
        if raw.empty:
            return raw
        visible = self._filter_visible_customers(raw)
        if visible.empty:
            raise PermissionError("You do not have permission to view this customer's data.")
        return visible

    def get_customer_cards(self, customer_id: int) -> pd.DataFrame:
        """Return all cards belonging to customer_id (subject to view permissions)."""
        clean_id = self.validator.validate_id(customer_id, "customer_id")
        visible = self._ensure_customer_visible(clean_id)
        if visible.empty:
            return self.data_manager.cards.iloc[0:0].reset_index(drop=True)
        return self.data_manager.get_cards(customer_id=clean_id)

    def get_customer_invoices(self, customer_id: int) -> pd.DataFrame:
        """Return all invoices across cards belonging to customer_id (subject to permissions)."""
        clean_id = self.validator.validate_id(customer_id, "customer_id")
        visible = self._ensure_customer_visible(clean_id)
        if visible.empty:
            return self.data_manager.invoices.iloc[0:0].reset_index(drop=True)
        return self.data_manager.get_invoices_by_customer(clean_id)

    def get_customer_balance(self, customer_id: int) -> float:
        """Calculate customer balance as sum(amount_paid - amount) across their invoices."""
        clean_id = self.validator.validate_id(customer_id, "customer_id")
        visible = self._ensure_customer_visible(clean_id)
        if visible.empty:
            raise KeyError(f"Customer with id {clean_id} not found.")
        invoices = self.data_manager.get_invoices_by_customer(clean_id)
        if invoices.empty:
            return 0.0
        amount_paid = pd.to_numeric(invoices["amount_paid"], errors="coerce").fillna(0.0)
        amount = pd.to_numeric(invoices["amount"], errors="coerce").fillna(0.0)
        return float((amount_paid - amount).sum())
