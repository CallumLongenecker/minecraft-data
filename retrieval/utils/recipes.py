from mctypes.meta import Platform
from mctypes.recipes import *
from utils.paths import open_attr_file
    

def get_all_recipes(platform: Platform, version: str) -> Recipes:
    """Returns a list of all recipes."""
    return Recipes(open_attr_file(platform, version, "recipes"))



def get_recipe_by_id(id: int, platform: Platform, version: str) -> Recipe:
    """Returns a recipe by its numerical ID."""
    recipes = get_all_recipes(platform, version)
    result = recipes.root.get(id)
    if result:
        return result
    else:
        raise ValueError(f"recipe with id: {id} not found for version: {version} on platform: {platform.name}")


