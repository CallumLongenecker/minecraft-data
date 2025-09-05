import pytest
from retrieval.utils.paths import *

def test_get_version_folder_paths_valid():
    paths = get_version_folder_paths(Platform.JAVA, "1.16")
    assert isinstance(paths, dict)
    assert "blocks" in paths
    assert "items" in paths
    
def test_get_version_folder_paths_invalid_version():
    with pytest.raises(ValueError) as excinfo:
        get_version_folder_paths(Platform.JAVA, "0.0")
    assert "Version: 0.0 not found for platform: JAVA" in str(excinfo.value)
    
def test_get_attr_path_valid():
    path = get_attr_path(Platform.JAVA, "1.16", "blocks")
    assert isinstance(path, str)
    assert "data" in path
    assert "blocks" in path
    
def test_get_attr_path_invalid_attr():
    with pytest.raises(ValueError) as excinfo:
        get_attr_path(Platform.JAVA, "1.16", "nonexistent")
    assert "attribute: nonexistent not found for version: 1.16 on platform: JAVA" in str(excinfo.value)

def test_get_attr_path_invalid_version():
    with pytest.raises(ValueError) as excinfo:
        get_attr_path(Platform.JAVA, "0.0", "blocks")
    assert "Version: 0.0 not found for platform: JAVA" in str(excinfo.value)
    
    