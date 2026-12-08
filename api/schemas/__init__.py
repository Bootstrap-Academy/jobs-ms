"""Shared validation defaults for the service's wire contracts."""

from pydantic import BaseModel as PydanticBaseModel
from pydantic import ConfigDict


class BaseModel(PydanticBaseModel):
    """Every wire model rejects unknown fields and accepts numbers for strings, as under Pydantic 1."""

    model_config = ConfigDict(extra="forbid", coerce_numbers_to_str=True)
