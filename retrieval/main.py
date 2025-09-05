from mctypes import *

PLATFORM = Platform.JAVA #only Java is supported for now
VERSION = "1.21.6"

gameInstance = GameInstance(PLATFORM, VERSION)
print(f"Game Instance: {PLATFORM} {VERSION}")
print(f"Total Blocks: {len(gameInstance.blocks.root)}")
print(f"Total Items: {len(gameInstance.items.root)}")
diamond_ore = gameInstance.blocks.get_block_by_name("diamond_ore")
tools = gameInstance.get_tools_to_mine_block(diamond_ore.name)
tool = tools.root[0] if len(tools.root) > 0 else None
if tool:
    tool_recipe = gameInstance.get_item_recipes(tool.id)
    print(f"Tool to mine diamond_ore: {tool.name} (id: {tool.id})")
    if tool_recipe:
        print(f"Recipe for {tool.name}: \n{gameInstance.recipe_to_markdown(tool_recipe[0])}")


for id, recipe in gameInstance.recipes.root.items():
    if len(recipe) > 1:
        print(f"Multiple recipes for item id {id}: {len(recipe)} recipes")
    elif isinstance(recipe[0], ShapedRecipe):
        print(f"Shaped Recipe for {recipe[0].result.id}: \n{gameInstance.recipe_to_markdown(recipe[0])}")
