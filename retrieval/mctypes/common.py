# common_types.py
from __future__ import annotations
from typing import List, Optional, Annotated, Iterable, TypeVar, Protocol
from pydantic import BaseModel, Field, ConfigDict, StringConstraints, model_validator

# Reusable constrained scalars
NonNegativeInt = Annotated[int, Field(ge=0)]
NonNegativeFloat = Annotated[float, Field(ge=0)]
NonEmptyNoSpace = Annotated[str, StringConstraints(pattern=r"\S+")]

# Light level shows up only in blocks, but it’s a nice generic type if needed elsewhere
LightLevel = Annotated[int, Field(ge=0, le=15)]

# Base "variation" shared by items and blocks
class BaseVariation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    metadata: NonNegativeInt
    displayName: str

# Unique string list helper (validator class) — use as a field type and get de-dupe checks
class UniqueStrList(BaseModel):
    __root__: List[str]

    @model_validator(mode="after")
    def _uniq(self):
        if len(self.__root__) != len(set(self.__root__)):
            raise ValueError("List must contain unique strings")
        return self

    def __iter__(self):
        return iter(self.__root__)  # convenient iteration
