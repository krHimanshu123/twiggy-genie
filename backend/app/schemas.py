from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]


class ProfileIn(BaseModel):
    name: str = Field(default="", max_length=80)
    diet: Diet = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(default="Bengaluru", min_length=1, max_length=80)
    budget: int | None = Field(default=None, ge=1, le=100000)
    cuisine_preferences: list[str] = Field(default_factory=list)

    @field_validator("allergens", mode="before")
    @classmethod
    def normalize_allergens(cls, value):
        if value is None:
            return []
        if not isinstance(value, list) or any(not isinstance(x, str) or not x.strip() for x in value):
            raise ValueError("Supply a list of allergen names")
        return [str(x).strip().lower().replace("-", "_").replace(" ", "_") for x in value]


class SignupIn(ProfileIn):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class TokenOut(BaseModel):
    token: str
    token_type: str = "bearer"


class EvalTokenIn(ProfileIn):
    pass


class SearchIn(BaseModel):
    query: str = ""
    city: str | None = None
    cuisine: str | None = None
    max_price: int | None = Field(default=None, ge=1)
    min_rating: float | None = Field(default=None, ge=0, le=5)
    spice_level: int | None = Field(default=None, ge=1, le=5)
    jain_friendly: bool | None = None
    max_eta: int | None = Field(None, ge=1)
    sort: Literal["match","price","rating","eta"] = "match"
    limit: int = Field(default=10, ge=1, le=50)


class CatalogueSearchIn(SearchIn):
    group_by_dish: bool = False


class AddCartIn(BaseModel):
    dish_id: str
    quantity: int = Field(strict=True, ge=1, le=20)


class QuantityIn(BaseModel):
    quantity: int = Field(strict=True, ge=1, le=20)


class PlaceOrderIn(BaseModel):
    confirmation_id: str
    high_value_confirmed: bool = Field(False, strict=True)


class MessageIn(BaseModel):
    confirmation_id: str | None = None
    text: str = Field(min_length=1, max_length=4000)


class AddressIn(BaseModel):
    label: str = Field(default="Home", min_length=1, max_length=40)
    line1: str = Field(min_length=3, max_length=255)
    city: str = Field(min_length=2, max_length=80)
    postal_code: str = Field(min_length=3, max_length=20)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    is_default: bool = False


class APIError(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = {}
