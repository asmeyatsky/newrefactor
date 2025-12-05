# Toon Format Integration Guide

This project integrates the [Toon format](https://github.com/toon-format/toon) to reduce token usage when passing structured data to LLMs and between system components.

## Overview

Toon is a compact, token-efficient serialization format designed for LLM interactions. By using Toon instead of JSON, we can significantly reduce token consumption, which translates to:
- Lower API costs
- Faster response times
- Ability to send more data in context windows

## Integration Points

### 1. Utility Modules

#### `utils/toon_utils.py`
Core utilities for Toon encoding/decoding:
- `to_toon(data)` - Convert Python objects to Toon format
- `from_toon(toon_string)` - Decode Toon strings back to Python
- `compare_token_usage(data)` - Compare JSON vs Toon token usage
- `format_for_llm(data)` - Format data for LLM consumption

#### `utils/llm_prompt_optimizer.py`
Optimized prompt creation for LLMs:
- `create_optimized_prompt()` - Create prompts with Toon-formatted data
- `optimize_migration_plan_prompt()` - Migration-specific prompts
- `optimize_refactoring_prompt()` - Code refactoring prompts
- `optimize_validation_prompt()` - Validation test prompts

### 2. Agent Tools

All agent tools use Toon format for inputs and outputs:
- **Orchestrator Agent**: Migration plans are stored in Toon format
- **Refactor Agent**: Schema translations use Toon format
- **Validation Agent**: Test configurations and results use Toon format

### 3. API Server

The API server supports both JSON and Toon formats:
- Default: JSON (for frontend compatibility)
- Toon: Request with `Accept: application/toon` header or `?format=toon` query parameter

Example:
```bash
# JSON (default)
curl http://localhost:5000/api/migrations/mig-123/status

# Toon format
curl -H "Accept: application/toon" http://localhost:5000/api/migrations/mig-123/status
# or
curl http://localhost:5000/api/migrations/mig-123/status?format=toon
```

### 4. Service Translators

All service translation tools (`service_translators*.py`) use Toon format:
- Input: Toon-encoded configuration
- Output: Toon-encoded translated configuration

## Usage Examples

### Basic Usage

```python
from utils.toon_utils import to_toon, from_toon

# Encode data
data = {
    "migration_id": "mig-123",
    "status": "IN_PROGRESS",
    "steps": [
        {"step_id": "step-1", "status": "COMPLETED"},
        {"step_id": "step-2", "status": "PENDING"}
    ]
}
toon_string = to_toon(data)

# Decode data
decoded_data = from_toon(toon_string)
```

### LLM Prompt Optimization

```python
from utils.llm_prompt_optimizer import optimize_refactoring_prompt

prompt = optimize_refactoring_prompt(
    source_code=code_string,
    source_platform="aws",
    target_platform="gcp",
    context={"dependencies": ["boto3"], "region": "us-east-1"}
)
# This prompt uses Toon format for context, reducing token usage
```

### Token Usage Comparison

```python
from utils.toon_utils import compare_token_usage

data = {
    "large": "dataset" * 100,
    "nested": {"structure": {"with": "many": "levels"}}
}

comparison = compare_token_usage(data)
print(f"Token savings: {comparison['savings']['tokens_percent']}%")
```

## Benefits

### Token Reduction

Typical token savings when using Toon vs JSON:
- Simple objects: 10-20% reduction
- Complex nested structures: 20-40% reduction
- Arrays with repeated structures: 30-50% reduction

### Example Savings

For a migration plan with 10 steps:
- JSON: ~450 tokens
- Toon: ~320 tokens
- **Savings: ~29%**

## Migration Guide

### Replacing JSON with Toon

**Before:**
```python
import json

data = {"key": "value"}
json_string = json.dumps(data)
decoded = json.loads(json_string)
```

**After:**
```python
from utils.toon_utils import to_toon, from_toon

data = {"key": "value"}
toon_string = to_toon(data)
decoded = from_toon(toon_string)
```

### API Responses

**Before:**
```python
return jsonify(data)
```

**After:**
```python
from api.server import make_response
return make_response(data)  # Automatically uses Toon if requested
```

## Best Practices

1. **Use Toon for LLM interactions**: Always use Toon when passing structured data to LLMs
2. **Use JSON for API responses**: Keep JSON as default for frontend compatibility, but support Toon
3. **Tool inputs/outputs**: All agent tools should use Toon format
4. **Large data structures**: Prefer Toon for large nested structures
5. **Fallback support**: Always have JSON fallback for compatibility

## Troubleshooting

### Import Errors

If you see import errors, ensure `python-toon` is installed:
```bash
pip install python-toon
```

### Decoding Errors

If Toon decoding fails, the utilities will automatically fall back to JSON:
```python
from utils.toon_utils import from_toon
try:
    data = from_toon(toon_string)
except:
    # Automatic JSON fallback
    pass
```

### Compatibility

Toon format is backward compatible. If a component doesn't support Toon, it will automatically use JSON fallback.

## References

- [Toon Format GitHub](https://github.com/toon-format/toon)
- [Toon Specification](https://github.com/toon-format/toon/blob/main/SPEC.md)
- Project Toon Compliance: `utils/toon_compliance.py`
