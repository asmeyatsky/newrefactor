"""
LLM Prompt Optimizer using Toon Format
Optimizes prompts sent to LLMs by using Toon format for structured data,
significantly reducing token usage.
"""

from typing import Any, Dict, List, Optional
from utils.toon_utils import format_for_llm, to_toon, from_toon


def create_optimized_prompt(
    instruction: str,
    structured_data: Optional[Dict[str, Any]] = None,
    code_block: Optional[str] = None,
    format_type: str = "toon"
) -> str:
    """
    Create an optimized prompt for LLM consumption using Toon format.
    
    Args:
        instruction: Main instruction text
        structured_data: Dictionary of structured data to include
        code_block: Optional code block to include
        format_type: "toon" (default) or "json"
        
    Returns:
        Optimized prompt string
    """
    prompt_parts = [instruction]
    
    if structured_data:
        formatted_data = format_for_llm(structured_data, format_type=format_type)
        prompt_parts.append(f"\nStructured Data ({format_type.upper()} format):")
        prompt_parts.append(f"```{format_type}")
        prompt_parts.append(formatted_data)
        prompt_parts.append("```")
    
    if code_block:
        prompt_parts.append("\nCode:")
        prompt_parts.append("```python")
        prompt_parts.append(code_block)
        prompt_parts.append("```")
    
    return "\n".join(prompt_parts)


def optimize_migration_plan_prompt(
    goal: str,
    migration_plan: Dict[str, Any],
    current_step: Optional[int] = None
) -> str:
    """
    Create an optimized prompt for migration plan management.
    
    Args:
        goal: High-level migration goal
        migration_plan: Migration plan dictionary
        current_step: Current step index (optional)
        
    Returns:
        Optimized prompt string
    """
    plan_toon = to_toon(migration_plan)
    
    prompt = f"""Manage the migration project with the following goal: {goal}

Current Migration Plan (TOON format):
```toon
{plan_toon}
```"""
    
    if current_step is not None:
        prompt += f"\n\nCurrent Step Index: {current_step}"
    
    prompt += "\n\nPlease review the plan and proceed with the next steps."
    
    return prompt


def optimize_refactoring_prompt(
    source_code: str,
    source_platform: str,
    target_platform: str,
    context: Optional[Dict[str, Any]] = None
) -> str:
    """
    Create an optimized prompt for code refactoring.
    
    Args:
        source_code: Source code to refactor
        source_platform: Source platform (e.g., "aws", "azure")
        target_platform: Target platform (e.g., "gcp")
        context: Optional context dictionary (dependencies, config, etc.)
        
    Returns:
        Optimized prompt string
    """
    prompt_parts = [
        f"You are a code refactoring expert. Refactor the following {source_platform.upper()} code to {target_platform.upper()} equivalent code.",
        "",
        "Source Code:",
        "```python",
        source_code,
        "```"
    ]
    
    if context:
        context_toon = to_toon(context)
        prompt_parts.extend([
            "",
            "Additional Context (TOON format):",
            "```toon",
            context_toon,
            "```"
        ])
    
    prompt_parts.extend([
        "",
        "Instructions:",
        "1. Identify all platform-specific services and SDK calls",
        "2. Translate each service to its target platform equivalent",
        "3. Update all imports and SDK calls",
        "4. Maintain the same functionality and logic flow",
        "5. Provide ONLY the refactored code in a Python code block",
        "",
        "Return the complete refactored code ready to use."
    ])
    
    return "\n".join(prompt_parts)


def optimize_validation_prompt(
    test_config: Dict[str, Any],
    endpoints: Dict[str, Any],
    expected_behavior: Optional[Dict[str, Any]] = None
) -> str:
    """
    Create an optimized prompt for validation tasks.
    
    Args:
        test_config: Test configuration dictionary
        endpoints: Endpoints dictionary
        expected_behavior: Optional expected behavior dictionary
        
    Returns:
        Optimized prompt string
    """
    test_config_toon = to_toon(test_config)
    endpoints_toon = to_toon(endpoints)
    
    prompt_parts = [
        "Execute validation tests with the following configuration:",
        "",
        "Test Configuration (TOON format):",
        "```toon",
        test_config_toon,
        "```",
        "",
        "Endpoints (TOON format):",
        "```toon",
        endpoints_toon,
        "```"
    ]
    
    if expected_behavior:
        expected_toon = to_toon(expected_behavior)
        prompt_parts.extend([
            "",
            "Expected Behavior (TOON format):",
            "```toon",
            expected_toon,
            "```"
        ])
    
    prompt_parts.append("\n\nExecute the test suite and report results.")
    
    return "\n".join(prompt_parts)


def estimate_token_savings(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Estimate token savings when using Toon vs JSON for a data structure.
    
    Args:
        data: Data structure to analyze
        
    Returns:
        Dictionary with savings metrics
    """
    from utils.toon_utils import compare_token_usage
    return compare_token_usage(data)
