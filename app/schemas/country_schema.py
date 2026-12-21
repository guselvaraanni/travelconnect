"""Schemas for countries.dev responses and our normalized country info."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CountriesDevCurrency(BaseModel):
    model_config = ConfigDict(extra="ignore")

    code: str
    name: str | None = None
    symbol: str | None = None


class CountriesDevLanguage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    iso639_1: str | None = None


class CountriesDevCountry(BaseModel):
    """Raw country payload from countries.dev /alpha/{code}."""

    model_config = ConfigDict(extra="ignore")

    name: str
    alpha2Code: str
    capital: str | None = None
    region: str | None = None
    currencies: list[CountriesDevCurrency] = Field(default_factory=list)
    languages: list[CountriesDevLanguage] = Field(default_factory=list)

    @field_validator("capital", mode="before")
    @classmethod
    def _normalize_capital(cls, value: object) -> str | None:
        # Some country APIs return capital as a list. Accept both shapes.
        if value is None:
            return None
        if isinstance(value, list):
            return str(value[0]) if value else None
        return str(value)


class CurrencyInfo(BaseModel):
    code: str
    name: str | None = None
    symbol: str | None = None


class CountryInfo(BaseModel):
    """Normalized country information returned by TravelConnect."""

    name: str
    country_code: str
    capital: str | None = None
    region: str | None = None
    currencies: list[CurrencyInfo] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    source: str = "countries.dev"
