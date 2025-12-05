#!/usr/bin/env python3
"""
Toon Format Integration Demo
Demonstrates token savings when using Toon format vs JSON
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from utils.toon_utils import compare_token_usage, to_toon, from_toon
from utils.llm_prompt_optimizer import optimize_refactoring_prompt, optimize_migration_plan_prompt


def demo_basic_usage():
    """Demonstrate basic Toon encoding/decoding"""
    print("=" * 60)
    print("Demo 1: Basic Toon Usage")
    print("=" * 60)
    
    data = {
        "migration_id": "mig-12345",
        "status": "IN_PROGRESS",
        "steps": [
            {"step_id": "step-1", "description": "Analyze dependencies", "status": "COMPLETED"},
            {"step_id": "step-2", "description": "Refactor code", "status": "IN_PROGRESS"},
            {"step_id": "step-3", "description": "Validate changes", "status": "PENDING"}
        ],
        "metadata": {
            "created_at": "2024-01-15T10:00:00Z",
            "created_by": "user@example.com",
            "project_id": "project-abc-123"
        }
    }
    
    toon_string = to_toon(data)
    decoded = from_toon(toon_string)
    
    print(f"Original data type: {type(data)}")
    print(f"Toon string length: {len(toon_string)} characters")
    print(f"Decoded data matches original: {data == decoded}")
    print(f"\nToon representation (first 200 chars):")
    print(toon_string[:200] + "..." if len(toon_string) > 200 else toon_string)
    print()


def demo_token_comparison():
    """Compare token usage between JSON and Toon"""
    print("=" * 60)
    print("Demo 2: Token Usage Comparison")
    print("=" * 60)
    
    # Migration plan example
    migration_plan = {
        "migration_id": "mig-12345",
        "high_level_goal": "Migrate AWS DynamoDB application to GCP Firestore",
        "status": "IN_PROGRESS",
        "current_step_index": 2,
        "steps": [
            {
                "step_id": "step-1",
                "description": "Analyze DynamoDB schema",
                "agent_responsible": "Refactor",
                "status": "COMPLETED",
                "input_data": {
                    "source_schema": {
                        "TableName": "Customers",
                        "Attributes": {"id": "S", "name": "S", "email": "S"},
                        "KeySchema": [{"AttributeName": "id", "KeyType": "HASH"}]
                    }
                },
                "output_data": {
                    "firestore_schema": {
                        "CollectionName": "customers",
                        "Fields": {"id": {"type": "string"}, "name": {"type": "string"}, "email": {"type": "string"}}
                    }
                }
            },
            {
                "step_id": "step-2",
                "description": "Refactor application code",
                "agent_responsible": "Refactor",
                "status": "IN_PROGRESS",
                "input_data": {"files": ["app.py", "models.py"]},
                "output_data": {}
            },
            {
                "step_id": "step-3",
                "description": "Validate refactored code",
                "agent_responsible": "Validation",
                "status": "PENDING",
                "input_data": {},
                "output_data": {}
            }
        ]
    }
    
    comparison = compare_token_usage(migration_plan)
    
    print("Token Usage Comparison:")
    print(f"  JSON:  {comparison['json']['tokens_estimated']:.1f} tokens ({comparison['json']['characters']} chars)")
    print(f"  Toon:  {comparison['toon']['tokens_estimated']:.1f} tokens ({comparison['toon']['characters']} chars)")
    print(f"\n  Savings: {comparison['savings']['tokens_percent']:.1f}% ({comparison['savings']['tokens_estimated']:.1f} tokens)")
    print(f"  Character reduction: {comparison['savings']['characters_percent']:.1f}%")
    print()


def demo_llm_prompt_optimization():
    """Demonstrate LLM prompt optimization"""
    print("=" * 60)
    print("Demo 3: LLM Prompt Optimization")
    print("=" * 60)
    
    # Refactoring prompt example
    source_code = """
import boto3

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('Customers')

def get_customer(customer_id):
    response = table.get_item(Key={'id': customer_id})
    return response.get('Item')
"""
    
    context = {
        "dependencies": ["boto3>=1.26.0"],
        "region": "us-east-1",
        "table_name": "Customers",
        "key_schema": {"id": "HASH"}
    }
    
    prompt = optimize_refactoring_prompt(
        source_code=source_code,
        source_platform="aws",
        target_platform="gcp",
        context=context
    )
    
    print("Optimized Refactoring Prompt:")
    print("-" * 60)
    print(prompt[:500] + "..." if len(prompt) > 500 else prompt)
    print()
    
    # Migration plan prompt example
    migration_plan = {
        "migration_id": "mig-12345",
        "status": "IN_PROGRESS",
        "steps": [
            {"step_id": "step-1", "status": "COMPLETED"},
            {"step_id": "step-2", "status": "IN_PROGRESS"}
        ]
    }
    
    plan_prompt = optimize_migration_plan_prompt(
        goal="Migrate DynamoDB to Firestore",
        migration_plan=migration_plan,
        current_step=1
    )
    
    print("Optimized Migration Plan Prompt:")
    print("-" * 60)
    print(plan_prompt[:500] + "..." if len(plan_prompt) > 500 else plan_prompt)
    print()


def main():
    """Run all demos"""
    print("\n" + "=" * 60)
    print("Toon Format Integration Demo")
    print("=" * 60)
    print()
    
    try:
        demo_basic_usage()
        demo_token_comparison()
        demo_llm_prompt_optimization()
        
        print("=" * 60)
        print("All demos completed successfully!")
        print("=" * 60)
        print("\nFor more information, see TOON_INTEGRATION.md")
        
    except ImportError as e:
        print(f"Error: Missing required dependencies. {e}")
        print("Please install: pip install python-toon")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
