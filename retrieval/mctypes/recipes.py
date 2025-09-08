from __future__ import annotations

import json
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple, Union, Annotated


from pydantic import (
    BaseModel,
    RootModel,
    Field,
    ConfigDict,
    field_validator,
    model_validator,
)

from utils.paths import open_attr_file
from .meta import Platform
# -------------------------------------------------------------------
# Primitive definitions
# -------------------------------------------------------------------

# id: integer | null
ItemId = Optional[int]

# metadata: integer
Metadata = int

# count: integer
Count = int

# [id, metadata] exact-length tuple (additionalItems: false)
IdMetadataArray = Tuple[ItemId, Metadata]


class IdMetadataCountObject(BaseModel):
    """{ id, metadata?, count? } with id required."""
    model_config = ConfigDict(extra="forbid")
    id: ItemId
    metadata: Optional[Metadata] = None
    count: Optional[Count] = None


# Union for recipe item: id | [id, metadata] | {id, metadata?, count?}
RecipeItem = Union[ItemId, IdMetadataArray, IdMetadataCountObject]


# -------------------------------------------------------------------
# Shapes & Ingredients
# -------------------------------------------------------------------

# shapeRow: array of RecipeItem, length 1..3
ShapeRow = Annotated[List[RecipeItem], Field(min_length=1, max_length=3)]

# shape: array of ShapeRow, length 1..3, all rows same length, at least one non-empty "real" item
class Shape(RootModel[List[ShapeRow]]):
    root: List[ShapeRow]

    @model_validator(mode="after")
    def validate_shape(self) -> "Shape":
        rows = self.root
        # All rows same length
        widths = {len(r) for r in rows}
        if len(widths) != 1:
            raise ValueError("All rows in 'shape' must have the same length.")

        # Ensure at least one cell is a 'real' item (not an empty slot)
        def is_empty(item: RecipeItem) -> bool:
            # Representations of "empty":
            # - None
            # - tuple (None, metadata)
            # - object with id=None
            if item is None:
                return True
            if isinstance(item, tuple):
                return item[0] is None
            if isinstance(item, IdMetadataCountObject):
                return item.id is None
            return False

        if all(is_empty(cell) for row in rows for cell in row):
            raise ValueError("Shape must contain at least one non-empty item.")

        return self


# ingredients: array of RecipeItem, minItems: 1
Ingredients = Annotated[List[RecipeItem], Field(min_length=1)]


# -------------------------------------------------------------------
# Recipes (classic shaped / shapeless)
# -------------------------------------------------------------------

class ShapedRecipe(BaseModel):
    """Shaped recipe: { result, inShape, outShape? }"""
    model_config = ConfigDict(extra="forbid")

    result: RecipeItem
    inShape: Shape
    outShape: Optional[Shape] = None
    
    def items_in_recipe(self) -> Set[ItemId]:
        """Returns a set of unique item ids used in the recipe (excluding None)."""
        ids = set()
        for row in self.inShape.root:
            for cell in row:
                if isinstance(cell, int):
                    if cell is not None:
                        ids.add(cell)
                elif isinstance(cell, tuple):
                    if cell[0] is not None:
                        ids.add(cell[0])
                elif isinstance(cell, IdMetadataCountObject):
                    if cell.id is not None:
                        ids.add(cell.id)
        return ids

    def is_craftable_in_inventory(self) -> bool:
        """Returns True if the recipe can be crafted in the 2x2 inventory grid."""
        if len(self.inShape.root) > 2:
            return False
        if any(len(row) > 2 for row in self.inShape.root):
            return False
        return True


class ShapelessRecipe(BaseModel):
    """Shapeless recipe: { result, ingredients }"""
    model_config = ConfigDict(extra="forbid")

    result: RecipeItem
    ingredients: Ingredients
    def items_in_recipe(self) -> Set[ItemId]:
        """Returns a set of unique item ids used in the recipe (excluding None)."""
        ids = set()
        for item in self.ingredients:
            if isinstance(item, int):
                if item is not None:
                    ids.add(item)
            elif isinstance(item, tuple):
                if item[0] is not None:
                    ids.add(item[0])
            elif isinstance(item, IdMetadataCountObject):
                if item.id is not None:
                    ids.add(item.id)
        return ids

Recipe = Union[ShapedRecipe, ShapelessRecipe]


# -------------------------------------------------------------------
# Bedrock ("new") recipe
# -------------------------------------------------------------------

class BedrockRecipeType(str, Enum):
    multi = "multi"
    cartography_table = "cartography_table"
    stonecutter = "stonecutter"
    crafting_table = "crafting_table"
    crafting_table_shapeless = "crafting_table_shapeless"
    shulker_box = "shulker_box"
    furnace = "furnace"
    blast_furnace = "blast_furnace"
    smoker = "smoker"
    soul_campfire = "soul_campfire"
    campfire = "campfire"
    smithing_table = "smithing_table"


class BedrockRecipe(BaseModel):
    """
    Bedrock ('new') recipe object.
    Required: name (can be null), type, ingredients (len>=1), output.
    """
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(description="A unique identifier for this item (nullable)")
    type: BedrockRecipeType = Field(description="Recipe type")
    ingredients: List[Any] = Field(min_length=1)
    input: Optional[List[Any]] = None
    output: List[Any]
    priority: Optional[float] = Field(default=None, description="Specific to bedrock edition")


# -------------------------------------------------------------------
# Top-level mapping: { "<numeric id>": [Recipe, ...] | BedrockRecipe }
# -------------------------------------------------------------------

ValueForItem = Union[List[Recipe], BedrockRecipe]


class Recipes(RootModel[Dict[int, ValueForItem]]):
    """
    Represents the top-level 'recipes' object.
    - Accepts numeric-string keys and coerces them to int ids.
    - Each value is either:
        * an array of 'classic' Recipe (shaped/shapeless) with unique items, or
        * a single BedrockRecipe object.
    """
    @model_validator(mode="before")
    @classmethod
    def coerce_numeric_string_keys(cls, data: Any) -> Dict[int, ValueForItem]:
        if not isinstance(data, dict):
            raise TypeError("recipes must be an object/dict")

        out: Dict[int, ValueForItem] = {}
        for k, v in data.items():
            # Only allow numeric-string keys per patternProperties "^[0-9]+$"
            if not isinstance(k, str) or not k.isdigit():
                raise ValueError(f"Invalid key '{k}': keys must be numeric strings (e.g., '123').")
            kid = int(k)
            out[kid] = v
        return out

    @model_validator(mode="after")
    def enforce_unique_recipes_in_arrays(self) -> "Recipes":
        """
        For entries where the value is a list[Recipe], enforce unique items.
        Dedup/equality check is done via normalized JSON of the dict form.
        """
        for item_id, val in self.root.items():
            if isinstance(val, list):
                seen: set[str] = set()
                for r in val:
                    # Normalize to JSON for a stable comparison (exclude None fields)
                    if isinstance(r, BaseModel):
                        payload = r.model_dump(mode="python", exclude_none=True)
                    else:
                        payload = r  # shouldn't happen; val is list[Recipe] -> BaseModel
                    key = json.dumps(payload, sort_keys=True, default=str)
                    if key in seen:
                        raise ValueError(f"Duplicate recipe detected for item id {item_id}.")
                    seen.add(key)
        return self
    
    @staticmethod
    def init_from_version(platform: Platform, version: str) -> "Recipes":
        """Returns a list of all recipes."""
        return Recipes(open_attr_file(platform, version, "recipes"))
    
    def get_recipe_by_id(self, id: int) -> Recipe:
        """Returns a recipe by its numerical ID."""
        result = self.root.get(id)
        if result:
            return result
        else:
            raise ValueError(f"recipe with id: {id} not found")