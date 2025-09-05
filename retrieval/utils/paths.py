import json
from typing import Dict, List
from mctypes.meta import Platform
import os

DATA_PATH = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data"))
PATH_TO_DATA_PATHS = os.path.normpath(os.path.join(DATA_PATH, "dataPaths.json"))

def get_version_folder_paths(platform: Platform, version: str) -> Dict[str, Dict]:
    with open(PATH_TO_DATA_PATHS, "r", encoding="utf-8") as f:
        dataPathsMeta = json.load(f)
    versionRegistry = dataPathsMeta[platform.value]
    if version not in versionRegistry:
        raise ValueError(f"Version: {version} not found for platform: {platform.name}")
    return versionRegistry[version]

def get_attr_path(platform: Platform, version: str, attr: str) -> str:
    versionPaths = get_version_folder_paths(platform, version)
    if attr not in versionPaths:
        raise ValueError(f"attribute: {attr} not found for version: {version} on platform: {platform.name}")
    return os.path.normpath(os.path.join(DATA_PATH, versionPaths[attr], f"{attr}.json"))

def open_attr_file(platfom: Platform, version: str, attr: str) -> List[dict]: #for now only list json files
    path = get_attr_path(platfom, version, attr)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)