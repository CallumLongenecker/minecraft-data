from __future__ import annotations

from typing import List, Optional, Annotated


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

NonEmptyNoSpace = Annotated[str, StringConstraints(pattern=r"\S+")]


# ---------- Variation ----------

class ItemVariation(BaseModel):
    """
    Variation schema:
      - required: metadata, displayName
      - optional: id, name, stackSize, enchantCategories (unique)
    """
    model_config = ConfigDict(extra="forbid")

    metadata: int = Field(ge=0)
    displayName: str

    id: Optional[int] = Field(default=None, ge=0, description="Unique id for a variation (when applicable)")
    name: Optional[NonEmptyNoSpace] = Field(default=None, description="Name of a variation (when applicable)")
    stackSize: Optional[int] = Field(default=None, ge=0, description="Stack size for a variation (when applicable)")
    enchantCategories: Optional[List[str]] = Field(
        default=None,
        description="Categories of enchants this variation can use (unique items)"
    )

    @field_validator("enchantCategories")
    @classmethod
    def ensure_unique_enchant_variation(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v is None:
            return v
        if len(v) != len(set(v)):
            raise ValueError("variation.enchantCategories must contain unique items")
        return v


# ---------- Item ----------

class Item(BaseModel):
    """
    Item schema matching the provided JSON Schema.
    additionalProperties: false is enforced via extra='forbid'.
    """
    model_config = ConfigDict(extra="forbid")

    id: int = Field(ge=0, description="The unique identifier for an item")
    displayName: str = Field(description="The display name of an item")
    stackSize: int = Field(ge=0, description="Stack size for an item")

    enchantCategories: Optional[List[str]] = Field(
        default=None,
        description="Categories of enchants this item can use (unique items)"
    )
    repairWith: Optional[List[str]] = Field(
        default=None,
        description="Items that can repair this item in an anvil (unique items)"
    )

    maxDurability: Optional[int] = Field(default=None, ge=0, description="Total durability before breaking")
    durability: Optional[int] = Field(default=None, ge=0, description="Current durability value (when specified)")
    metadata: Optional[int] = Field(default=None, ge=0, description="Legacy data value at the item level")
    name: NonEmptyNoSpace = Field(description="The name of an item (no whitespace)")
    blockStateId: Optional[int] = Field(default=None, ge=0, description="Associated block state id (some editions)")

    variations: Optional[List[ItemVariation]] = None

    @field_validator("enchantCategories", "repairWith")
    @classmethod
    def ensure_unique_string_arrays(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v is None:
            return v
        if len(v) != len(set(v)):
            raise ValueError("Array must contain unique items")
        return v


# ---------- Top-level 'items' array (uniqueItems: true) ----------

class Items(RootModel[List[Item]]):
    """
    Represents the top-level schema titled 'items' (array).
    Enforces uniqueness by item.id (practical interpretation of uniqueItems).
    """
    @model_validator(mode="after")
    def ensure_unique_ids(self) -> "Items":
        ids = [it.id for it in self.root]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate item ids found in 'items'.")
        return self
    @staticmethod
    def init_from_version(platform: Platform, version: str) -> "Items":
        """Returns a list of all items."""
        return Items(open_attr_file(platform, version, "items"))

    def get_item_by_name(self, name: str) -> Item:
        """Returns a item by its name."""
        for item in self.root:
            if item.name == name:
                return item
        raise ValueError(f"item with name: {name} not found")

    def get_item_by_id(self, id: int) -> Item:
        """Returns a item by its numerical ID."""
        for item in self.root:
            if item.id == id:
                return item
        raise ValueError(f"item with id: {id} not found")

    def get_item_name_by_id(self, id: int) -> str:
        """Returns a item name by its numerical ID."""
        for item in self.root:
            if item.id == id:
                return item.name
        raise ValueError(f"item with id: {id} not found")