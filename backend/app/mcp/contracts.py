"""JSON contracts for the official FastMCP outputs. Prices are wire values."""
from typing import Literal
from typing_extensions import TypedDict


class Food(TypedDict):
    dish_id: str
    price: float
    rating: float
    veg_type: str
    jain_friendly: bool
    spice_level: int
    prep_minutes: int
    eta_minutes: int
    is_open: bool
    safety_note: str | None


class Match(Food):
    dish_name: str
    restaurant_id: str
    restaurant_name: str
    restaurant_rating: float
    city: str
    cuisine: str
    safe_for_profile: bool
    allergens: list[str]


class SearchResult(TypedDict):
    results: list[Match]


class Venue(TypedDict):
    id: str
    name: str
    city: str
    cuisine: str
    rating: float
    is_open: bool
    open_hours: str


class MenuDish(Food):
    name: str
    available_for_profile: bool
    allergens: list[str] | None


class MenuResult(TypedDict):
    restaurant: Venue
    items: list[MenuDish]


class Line(TypedDict):
    dish_id: str
    name: str
    unit_price: float
    quantity: int


class CartLine(Line):
    restaurant_id: str
    line_total: float
    safe: bool
    warning: str | None


class WarningItem(TypedDict):
    dish_id: str
    reason: str


class Totals(TypedDict):
    subtotal: float
    delivery_fee: float
    total: float


class CartResult(Totals):
    cart_id: int
    version: int
    items: list[CartLine]
    restaurant_id: str | None
    restaurant_name: str | None
    remaining: float | None
    budget: int | None
    within_budget: bool
    warnings: list[WarningItem]


class PreviewResult(CartResult):
    confirmation_id: str
    expires_at: str
    eta_minutes: int
    requires_additional_confirmation: bool
    message: str


Status = Literal["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"]


class Event(TypedDict):
    status: Status
    created_at: str


class OrderResult(Totals):
    order_id: str
    restaurant_id: str
    restaurant_name: str
    status: Status
    eta_minutes: int
    created_at: str
    items: list[Line]
    events: list[Event]
