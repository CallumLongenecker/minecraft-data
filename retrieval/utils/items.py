from mctypes.meta import Platform
from mctypes.items import *
from utils.paths import open_attr_file
    

def get_all_items(platform: Platform, version: str) -> Items:
    """Returns a list of all items."""
    return Items(open_attr_file(platform, version, "items"))

def get_item_by_name(name: str, platform: Platform, version: str) -> Item:
    """Returns a item by its name."""
    items: Items = get_all_items(platform, version)
    for item in items.root:
        if item.name == name:
            return item
    raise ValueError(f"item with name: {name} not found for version: {version} on platform: {platform.name}")

def get_item_by_id(id: int, platform: Platform, version: str) -> Item:
    """Returns a item by its numerical ID."""
    items = get_all_items(platform, version)
    for item in items.root:
        if item.id == id:
            return item
    raise ValueError(f"item with id: {id} not found for version: {version} on platform: {platform.name}")


