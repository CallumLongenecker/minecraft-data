from typing import List, Union
from .blocks import *
from .items import *
from .recipes import *
from .meta import Platform


class GameInstance:
    """represents a Minecraft game instance with blocks, items, and recipes.
    returns
    None if the block is not diggable.
    empty Items list if anything can mine the block (hand).
    otherwise, returns an Items list of items that can mine the block.
    """
    platform: Platform
    version: str
    blocks: Blocks
    items: Items
    recipes: Recipes
    def __init__(self, platform: Platform, version: str):
        self.platform = platform
        self.version = version
        self.blocks = Blocks.init_from_version(platform, version)
        self.items = Items.init_from_version(platform, version)
        self.recipes = Recipes.init_from_version(platform, version)
    
    def get_tools_to_mine_block(self, block_identifier: Union[int, str]) -> Items:
        """returns a list of items that can be used to mine the specified block."""
        if isinstance(block_identifier, int):
            block = self.blocks.get_block_by_id(block_identifier)
        elif isinstance(block_identifier, str):
            block = self.blocks.get_block_by_name(block_identifier)
        else:
            raise ValueError("block_identifier must be an int (id) or str (name)")
        
        if not block.diggable:
            return None
        if block.harvestTools is None:
            return Items([])
        tool_ids = [tool_id for tool_id, can_mine in block.harvestTools.items() if can_mine]
        tools = [self.items.get_item_by_id(tool_id) for tool_id in tool_ids]
        return Items(tools)
    
    def get_item_recipes(self, item_identifier: Union[int, str]) -> Recipe:
        """returns a list of recipes that produce the specified item."""
        if isinstance(item_identifier, int):
            item = self.items.get_item_by_id(item_identifier)
        elif isinstance(item_identifier, str):
            item = self.items.get_item_by_name(item_identifier)
        else:
            raise ValueError("item_identifier must be an int (id) or str (name)")
        
        try:
            recipes = self.recipes.get_recipe_by_id(item.id)
            return recipes
        except ValueError as e:
            return None
    
    
    
    def recipe_to_markdown(self, recipe: Union[ShapedRecipe, ShapelessRecipe]) -> str:
        """Converts a recipe to a markdown string representation."""
        if isinstance(recipe, ShapedRecipe):
            items = recipe.items_in_recipe()
            item_names = [self.items.get_item_name_by_id(item_id) for item_id in items]
            max_name_length = max(len(name) for name in item_names) if item_names else 0
            cell_width = max(7, max_name_length + 2)
            lines = []
            separator = "|" + ("-" * cell_width + "|") * 3
            lines.append(separator)
            for row in recipe.inShape.root:
                line = "|"
                i = 0
                while i < 3:
                    if i < len(row):
                        cell = row[i]
                        if cell is None:
                            cell_str = " " * cell_width
                        elif isinstance(cell, int):
                            item_name = self.items.get_item_name_by_id(cell)
                            cell_str = f" {item_name} ".ljust(cell_width)
                        elif isinstance(cell, tuple):
                            if cell[0] is None:
                                cell_str = " " * cell_width
                            else:
                                item_name = self.items.get_item_name_by_id(cell[0])
                                count_str = f"x{cell[1]}" if cell[1] > 1 else ""
                                cell_str = f" {item_name} {count_str}".ljust(cell_width)
                        elif isinstance(cell, IdMetadataCountObject):
                            if cell.id is None:
                                cell_str = " " * cell_width
                            else:
                                item_name = self.items.get_item_name_by_id(cell.id)
                                count_str = f"x{cell.count}" if cell.count > 1 else ""
                                meta_str = f"(meta:{cell.metadata})" if cell.metadata is not None else ""
                                cell_str = f" {item_name} {meta_str} {count_str}".ljust(cell_width)
                        else:
                            raise ValueError("Invalid cell type in recipe shape.")
                    else:
                        cell_str = " " * cell_width
                    line += cell_str + "|"
                    i += 1
                lines.append(line)
                lines.append(separator)
            for i in range(len(recipe.inShape.root), 3):
                # Add empty rows if less than 3 rows
                empty_line = "|" + (" " * cell_width + "|") * 3
                lines.append(empty_line)
                lines.append(separator)
            markdown = "\n".join(lines)
            result_item = recipe.result
            if isinstance(result_item, int):
                result_name = self.items.get_item_name_by_id(result_item)
                count_str = f"x1"
                markdown += f"\n\nResult: {result_name} {count_str}"
            elif isinstance(result_item, tuple):
                result_name = self.items.get_item_name_by_id(result_item[0])
                count_str = f"x{result_item[1]}"
                markdown += f"\n\nResult: {result_name} {count_str}"
            elif isinstance(result_item, IdMetadataCountObject):
                result_name = self.items.get_item_name_by_id(result_item.id)
                count_str = f"x{result_item.count}"
                meta_str = f"(additional_metadata:{result_item.metadata})" if result_item.metadata is not None else ""
                markdown += f"\n\nResult: {result_name} {count_str} {meta_str}"
            return markdown
        elif isinstance(recipe, ShapelessRecipe):
            pass

            
            
            
        """Things still to do for mvp:
        
        - items from block drops (ie stone comes from cobblestone) for example some method get_what_drops(item_identifier) that checks all blocks for drops containing the item
        
        - smelting recipes
        
        - inventory catalogue
        
        -consider all factors and create graph of actions with costs (how much is still needed, tools needed)
        
        - find shortest path to get item such as cobblestone (maybe build a graph of actions/items) actions could include mine, craft, smelt, etc.
           -maybe a find_all_sources for an item that considers inventory, options to mine, craft, smelt
           - graph of items/actions with cost
        
        """