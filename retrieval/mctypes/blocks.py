from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional, Union, Literal, Annotated

from pydantic import (
    BaseModel,
    RootModel,
    Field,
    ConfigDict,
    field_validator,
    model_validator,
    StringConstraints,
)

from .meta import Platform
from utils.paths import open_attr_file

# ---------- Enums ----------

BoundingBox = Literal["block", "empty"]


class StatePropType(str, Enum):
    enum = "enum"
    bool = "bool"
    int = "int"
    direction = "direction"


# ---------- Drops ----------

class DropIdMeta(BaseModel):
    """Represents a concrete 'drop' with id and metadata."""
    model_config = ConfigDict(extra="forbid")

    id: int = Field(ge=0)
    metadata: int = Field(ge=0)


class DropSpec(BaseModel):
    """
    Drop specification with optional count range.
    - minCount default: 1
    - maxCount default: minCount (if not provided)
    - drop: either an integer id or an {id, metadata} object
    """
    model_config = ConfigDict(extra="forbid")

    minCount: float = Field(default=1, ge=0, description="minimum number or chance, default: 1")
    maxCount: Optional[float] = Field(default=None, ge=0, description="maximum number or chance, default: minCount")
    drop: Union[int, DropIdMeta]

    @model_validator(mode="after")
    def set_default_max(self) -> "DropSpec":
        if self.maxCount is None:
            self.maxCount = self.minCount
        return self


# ---------- Variations ----------

class Variation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metadata: int = Field(ge=0)
    displayName: str
    description: Optional[str] = None


# ---------- States ----------

class StateProp(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(description="The name of the property")
    type: StatePropType = Field(description="The type of the property")
    values: Optional[List[Any]] = Field(default=None, description="The possible values of the property")
    num_values: int = Field(ge=1, description="The number of possible values")

    @model_validator(mode="after")
    def check_values_count_matches(self) -> "StateProp":
        # If a values list is provided, ensure its length matches num_values.
        if self.values is not None and len(self.values) != self.num_values:
            raise ValueError(f"'values' length ({len(self.values)}) must equal 'num_values' ({self.num_values}).")
        return self


# ---------- Block ----------

NonEmptyNoSpace = Annotated[str, StringConstraints(pattern=r"\S+")]

class Block(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int = Field(ge=0, description="The unique identifier for a block")
    displayName: str = Field(description="The display name of a block")
    name: NonEmptyNoSpace = Field(description="The name of a block (no whitespace)")
    hardness: Optional[float] = Field(ge=-1, description="Hardness of a block (null allowed)")
    stackSize: int = Field(ge=0, description="Stack size for a block")
    diggable: bool = Field(description="true if a block is diggable")
    boundingBox: BoundingBox = Field(description="BoundingBox of a block")
    material: Optional[str] = Field(default=None, description="Material of a block")

    # patternProperties: "^[0-9]+$": boolean
    # We accept numeric-string keys; keys are coerced to int and must be >= 0.
    harvestTools: Optional[Dict[int, bool]] = Field(
        default=None,
        description="Tools required to harvest; keys are numeric tool IDs"
    )

    variations: Optional[List[Variation]] = None
    states: Optional[List[StateProp]] = None

    # Drops: each item is either an integer or a DropSpec object
    drops: List[Union[int, DropSpec]]

    transparent: bool = Field(description="true if a block is transparent")
    emitLight: int = Field(ge=0, le=15, description="Light emitted by that block (0..15)")
    filterLight: int = Field(ge=0, le=15, description="Light filtered by that block (0..15)")

    minStateId: Optional[int] = Field(default=None, ge=0, description="Minimum state id")
    maxStateId: Optional[int] = Field(default=None, ge=0, description="Maximum state id")
    defaultState: Optional[int] = Field(default=None, ge=0, description="Default state id")

    resistance: Optional[float] = Field(default=None, ge=-1, description="Blast resistance (null allowed)")

    @field_validator("harvestTools", mode="before")
    @classmethod
    def validate_harvest_tool_keys(cls, v):
        """
        Accepts raw dict with string keys; ensures they are numeric and >= 0,
        then converts keys to int.
        """
        if v is None:
            return v
        if not isinstance(v, dict):
            raise TypeError("harvestTools must be an object/map")
        out: Dict[int, bool] = {}
        for k, val in v.items():
            # Accept int keys directly; otherwise, ensure numeric-string.
            if isinstance(k, int):
                key_int = k
            else:
                if not isinstance(k, str) or not k.isdigit():
                    raise ValueError(f"harvestTools key '{k}' must match ^[0-9]+$")
                key_int = int(k)
            if key_int < 0:
                raise ValueError("harvestTools keys must be >= 0")
            if not isinstance(val, bool):
                # Pydantic may coerce, but ensure boolean-ish
                if isinstance(val, str) and val.lower() in {"true", "false"}:
                    val = val.lower() == "true"
                else:
                    raise TypeError(f"harvestTools[{key_int}] must be a boolean")
            out[key_int] = val
        return out

# ---------- Top-level 'blocks' (array with unique items) ----------

class Blocks(RootModel[List[Block]]):
    """
    Represents the top-level schema titled 'blocks' (array).
    Enforces unique block IDs (since 'id' is the block's unique identifier).
    """
    @model_validator(mode="after")
    def ensure_unique_ids(self) -> "Blocks":
        ids = [b.id for b in self.root]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate block ids found in 'blocks'.")
        return self
    
    @staticmethod
    def init_from_version(platform: Platform, version: str) -> Blocks:
        """Returns a list of all blocks."""
        return Blocks(open_attr_file(platform, version, "blocks"))
    
    def get_block_by_name(self, name: str) -> Block:
        """Returns a block by its name."""
        for block in self.root:
            if block.name == name:
                return block
        raise ValueError(f"Block with name: {name} not found")
    
    def get_block_by_id(self, id: int) -> Block:
        """Returns a block by its numerical ID."""
        for block in self.root:
            if block.id == id:
                return block
        raise ValueError(f"Block with id: {id} not found")