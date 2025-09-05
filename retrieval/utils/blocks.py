from mctypes.meta import Platform
from mctypes.blocks import *
from utils.paths import open_attr_file
    

def get_all_blocks(platform: Platform, version: str) -> Blocks:
    """Returns a list of all blocks."""
    return Blocks(open_attr_file(platform, version, "blocks"))

def get_block_by_name(name: str, platform: Platform, version: str) -> Block:
    """Returns a block by its name."""
    blocks: Blocks = get_all_blocks(platform, version)
    for block in blocks.root:
        if block.name == name:
            return block
    raise ValueError(f"Block with name: {name} not found for version: {version} on platform: {platform.name}")

def get_block_by_id(id: int, platform: Platform, version: str) -> Block:
    """Returns a block by its numerical ID."""
    blocks: Blocks = get_all_blocks(platform, version)
    for block in blocks.root:
        if block.id == id:
            return block
    raise ValueError(f"Block with id: {id} not found for version: {version} on platform: {platform.name}")


