from mctypes import (
    Blocks, 
    Items, 
    Recipes, 
    Platform
)

PLATFORM = Platform.JAVA
VERSION = "1.21.6"

blocks: Blocks = Blocks.init_from_version(PLATFORM, VERSION)
items: Items = Items.init_from_version(PLATFORM, VERSION)
recipes: Recipes = Recipes.init_from_version(PLATFORM, VERSION)
print()
