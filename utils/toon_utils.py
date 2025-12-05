"""
Toon Format Utilities for Token Optimization
Provides helper functions to integrate Toon format throughout the codebase
to reduce token usage when passing structured data to LLMs.
"""

from typing import Any, Dict, List, Union, Optional
from toon import encode, decode
import json


def to_toon(data: Any) -> str:
    """
    Convert any Python data structure to Toon format.
    This is more token-efficient than JSON for LLM interactions.
    
    Args:
        data: Any Python object (dict, list, str, int, etc.)
        
    Returns:
        str: Data serialized in Toon format
    """
    try:
        return encode(data)
    except Exception as e:
        # Fallback to JSON if Toon encoding fails
        return json.dumps(data)


def from_toon(toon_string: str) -> Any:
    """
    Decode Toon format string back to Python data structure.
    
    Args:
        toon_string: Data serialized in Toon format
        
    Returns:
        Any: Decoded Python object
    """
    try:
        return decode(toon_string)
    except Exception as e:
        # Try JSON fallback if Toon decoding fails
        try:
            return json.loads(toon_string)
        except:
            raise ValueError(f"Failed to decode Toon string: {e}")


def to_toon_safe(data: Any, fallback_json: bool = True) -> str:
    """
    Safely convert data to Toon format with JSON fallback.
    
    Args:
        data: Any Python object
        fallback_json: If True, fall back to JSON if Toon encoding fails
        
    Returns:
        str: Data serialized in Toon format (or JSON if fallback enabled)
    """
    try:
        return encode(data)
    except Exception as e:
        if fallback_json:
            return json.dumps(data)
        raise ValueError(f"Toon encoding failed: {e}")


def compare_token_usage(data: Any) -> Dict[str, Any]:
    """
    Compare token usage between JSON and Toon formats for the same data.
    Useful for demonstrating token savings.
    
    Args:
        data: Python data structure to compare
        
    Returns:
        dict: Comparison metrics including token counts and savings
    """
    json_str = json.dumps(data, indent=2)
    toon_str = to_toon(data)
    
    # Estimate token count (rough approximation: ~4 chars per token)
    json_tokens_est = len(json_str) / 4
    toon_tokens_est = len(toon_str) / 4
    
    # Character count
    json_chars = len(json_str)
    toon_chars = len(toon_str)
    
    # Calculate savings
    token_savings = json_tokens_est - toon_tokens_est
    token_savings_pct = (token_savings / json_tokens_est * 100) if json_tokens_est > 0 else 0
    
    char_savings = json_chars - toon_chars
    char_savings_pct = (char_savings / json_chars * 100) if json_chars > 0 else 0
    
    return {
        "json": {
            "characters": json_chars,
            "tokens_estimated": json_tokens_est,
            "preview": json_str[:200] + "..." if len(json_str) > 200 else json_str
        },
        "toon": {
            "characters": toon_chars,
            "tokens_estimated": toon_tokens_est,
            "preview": toon_str[:200] + "..." if len(toon_str) > 200 else toon_str
        },
        "savings": {
            "characters": char_savings,
            "characters_percent": round(char_savings_pct, 2),
            "tokens_estimated": token_savings,
            "tokens_percent": round(token_savings_pct, 2)
        }
    }


def format_for_llm(data: Any, format_type: str = "toon") -> str:
    """
    Format data for LLM consumption. Uses Toon by default for token efficiency.
    
    Args:
        data: Python data structure
        format_type: "toon" (default) or "json"
        
    Returns:
        str: Formatted data string
    """
    if format_type.lower() == "toon":
        return to_toon(data)
    else:
        return json.dumps(data, indent=2)


def merge_toon_strings(*toon_strings: str) -> str:
    """
    Merge multiple Toon-encoded objects into a single Toon string.
    Useful for combining multiple data structures.
    
    Args:
        *toon_strings: Variable number of Toon-encoded strings
        
    Returns:
        str: Merged data in Toon format
    """
    decoded_objects = [from_toon(ts) for ts in toon_strings]
    
    # If all are dicts, merge them
    if all(isinstance(obj, dict) for obj in decoded_objects):
        merged = {}
        for obj in decoded_objects:
            merged.update(obj)
        return to_toon(merged)
    
    # Otherwise, return as list
    return to_toon(decoded_objects)


def extract_from_toon(toon_string: str, key_path: Union[str, List[str]]) -> Any:
    """
    Extract a specific value from a Toon-encoded object using a key path.
    
    Args:
        toon_string: Toon-encoded data
        key_path: Dot-separated string or list of keys (e.g., "user.profile.name" or ["user", "profile", "name"])
        
    Returns:
        Any: Extracted value
    """
    data = from_toon(toon_string)
    
    if isinstance(key_path, str):
        key_path = key_path.split(".")
    
    current = data
    for key in key_path:
        if isinstance(current, dict):
            current = current.get(key)
        elif isinstance(current, list):
            try:
                current = current[int(key)]
            except (ValueError, IndexError):
                return None
        else:
            return None
        
        if current is None:
            return None
    
    return current


def validate_toon(toon_string: str) -> Dict[str, Any]:
    """
    Validate that a string is valid Toon format.
    
    Args:
        toon_string: String to validate
        
    Returns:
        dict: Validation result with status and details
    """
    try:
        decoded = decode(toon_string)
        return {
            "valid": True,
            "type": type(decoded).__name__,
            "preview": str(decoded)[:100] if not isinstance(decoded, (dict, list)) else f"{type(decoded).__name__} with {len(decoded)} items"
        }
    except Exception as e:
        return {
            "valid": False,
            "error": str(e)
        }
