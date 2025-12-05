"""
Flask API Server for Cloud Migration Agent
Exposes REST API endpoints for frontend consumption
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import asyncio
import os
import sys
from datetime import datetime
from typing import Dict, Any

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import with error handling for optional modules
try:
    from main import run_migration_workflow
except ImportError:
    run_migration_workflow = None

try:
    from security import rbac_manager, Role
except ImportError:
    rbac_manager = None
    Role = None

try:
    from feedback import feedback_channel, BugSeverity
except ImportError:
    feedback_channel = None
    BugSeverity = None

try:
    from metrics import kpi_tracker
except ImportError:
    kpi_tracker = None

try:
    from migration import rollback_manager, parallel_executor, MigrationStep
except ImportError:
    rollback_manager = None
    parallel_executor = None
    MigrationStep = None

try:
    from utils.toon_compliance import verify_toon_compliance
except ImportError:
    verify_toon_compliance = None

try:
    from utils.toon_utils import to_toon, from_toon, format_for_llm
    TOON_AVAILABLE = True
except ImportError:
    try:
        from toon import encode as to_toon, decode as from_toon
        TOON_AVAILABLE = True
        def format_for_llm(data, format_type="toon"):
            return to_toon(data) if format_type == "toon" else json.dumps(data, indent=2)
    except ImportError:
        TOON_AVAILABLE = False
        def to_toon(data):
            import json
            return json.dumps(data)
        def from_toon(data):
            import json
            return json.loads(data)
        def format_for_llm(data, format_type="toon"):
            import json
            return json.dumps(data, indent=2)

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend

def get_response_format():
    """Get the requested response format from request headers or query params"""
    # Check Accept header first
    accept_header = request.headers.get('Accept', '')
    if 'application/toon' in accept_header or 'toon' in accept_header.lower():
        return 'toon'
    
    # Check query parameter
    if request.args.get('format') == 'toon':
        return 'toon'
    
    # Default to JSON for API compatibility
    return 'json'

def make_response(data, status_code=200):
    """Create response in requested format (JSON or Toon)"""
    fmt = get_response_format()
    
    if fmt == 'toon' and TOON_AVAILABLE:
        response = app.response_class(
            response=to_toon(data),
            status=status_code,
            mimetype='application/toon'
        )
        return response
    else:
        return jsonify(data), status_code

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    })

@app.route('/api/migrations', methods=['POST'])
def initiate_migration():
    """Initiate a new migration"""
    try:
        data = request.json
        goal = data.get('goal', '')
        user_id = data.get('user_id', 'api-user')
        project_id = data.get('project_id')
        
        # Check RBAC permissions (if available)
        if rbac_manager and not rbac_manager.can_initiate_migration(user_id):
            return jsonify({
                "error": f"User {user_id} does not have permission to initiate migrations"
            }), 403
        
        # Return immediately with migration ID (async execution would happen in background)
        migration_id = f"mig-{int(datetime.now().timestamp())}"
        
        # In production, this would queue the migration task
        # For now, return success immediately
        return jsonify({
            "status": "success",
            "migration_id": migration_id,
            "goal": goal,
            "message": "Migration initiated successfully"
        })
            
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/api/migrations/<migration_id>/status', methods=['GET'])
def get_migration_status(migration_id: str):
    """Get migration status and progress"""
    # In production, this would query the actual migration status
    # For demo, return simulated progress
    status_data = {
        "migration_id": migration_id,
        "status": "IN_PROGRESS",
        "progress": 45,
        "agents": {
            "orchestrator": {"status": "WORKING", "progress": 60},
            "refactor": {"status": "ACTIVE", "progress": 30},
            "validation": {"status": "IDLE", "progress": 0}
        }
    }
    return make_response(status_data)

@app.route('/api/migrations', methods=['GET'])
def list_migrations():
    """List all migrations"""
    # In a real implementation, this would query a database
    return jsonify({
        "migrations": [
            {
                "id": "mig-123",
                "goal": "Migrate DynamoDB to Firestore",
                "status": "completed",
                "created_at": "2024-01-15T10:00:00Z"
            }
        ]
    })

@app.route('/api/migrations/<migration_id>/rollback', methods=['POST'])
def rollback_migration(migration_id: str):
    """Rollback a migration"""
    try:
        data = request.json or {}
        snapshot_id = data.get('snapshot_id')
        
        if not rollback_manager:
            return jsonify({"error": "Rollback manager not available"}), 503
        result = rollback_manager.rollback_migration(migration_id, snapshot_id)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/migrations/<migration_id>/snapshots', methods=['GET'])
def list_snapshots(migration_id: str):
    """List snapshots for a migration"""
    try:
        if not rollback_manager:
            return jsonify({"error": "Rollback manager not available"}), 503
        snapshots = rollback_manager.list_snapshots(migration_id)
        return jsonify({"snapshots": snapshots})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/kpis', methods=['GET'])
def get_kpis():
    """Get KPI metrics"""
    try:
        if not kpi_tracker:
            return make_response({"error": "KPI tracker not available"}, 503)
        summary = kpi_tracker.get_kpi_summary()
        return make_response(summary)
    except Exception as e:
        return make_response({"error": str(e)}, 500)

@app.route('/api/kpis/export', methods=['GET'])
def export_kpis():
    """Export KPI metrics (supports JSON and Toon formats)"""
    try:
        if not kpi_tracker:
            return make_response({"error": "KPI tracker not available"}, 503)
        metrics_json = kpi_tracker.export_metrics_to_json()
        return make_response({"metrics": metrics_json})
    except Exception as e:
        return make_response({"error": str(e)}, 500)

@app.route('/api/translate', methods=['POST'])
def translate_service():
    """Translate a service configuration"""
    try:
        data = request.json
        source_service = data.get('source_service')
        target_service = data.get('target_service')
        config = data.get('config')
        
        if not all([source_service, target_service, config]):
            return jsonify({"error": "Missing required fields"}), 400
        
        # Import appropriate translator
        from agents.refactor.refactor_agent import create_refactor_agent
        from toon import encode, decode
        
        agent = create_refactor_agent()
        
        # Find translator tool
        translator_name = f"translate_{source_service.lower()}_to_{target_service.lower().replace(' ', '_')}"
        translator_tool = None
        
        for tool in agent.tools:
            if translator_name in tool.__name__.lower():
                translator_tool = tool
                break
        
        if not translator_tool:
            return jsonify({
                "error": f"Translation not available for {source_service} → {target_service}"
            }), 404
        
        # Execute translation
        input_toon = encode(config)
        result_toon = translator_tool(input_toon)
        result = decode(result_toon)
        
        return jsonify({
            "status": "success",
            "source": source_service,
            "target": target_service,
            "result": result
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/bugs', methods=['POST'])
def report_bug():
    """Report a bug"""
    try:
        data = request.json
        if not feedback_channel:
            return jsonify({"error": "Feedback channel not available"}), 503
        bug_report = feedback_channel.report_bug(
            title=data.get('title', ''),
            description=data.get('description', ''),
            agent_name=data.get('agent_name', 'unknown'),
            agent_version=data.get('agent_version', '1.0.0'),
            prompt_trajectory=data.get('prompt_trajectory', []),
            response_trajectory=data.get('response_trajectory', []),
            intermediate_payloads_toon=data.get('intermediate_payloads_toon', ''),
            tool_calls=data.get('tool_calls', []),
            session_id=data.get('session_id', 'api-session'),
            environment_details=data.get('environment_details', {}),
            reproduction_steps=data.get('reproduction_steps', []),
            expected_result=data.get('expected_result', ''),
            actual_result=data.get('actual_result', ''),
            severity=BugSeverity[data.get('severity', 'MEDIUM').upper()]
        )
        
        return jsonify({
            "status": "success",
            "bug_id": getattr(bug_report, 'bug_id', 'N/A'),
            "message": "Bug report submitted successfully"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/toon/compliance', methods=['GET'])
def check_toon_compliance():
    """Check TOON compliance"""
    try:
        if not verify_toon_compliance:
            return jsonify({"error": "TOON compliance checker not available"}), 503
        compliance = verify_toon_compliance()
        return jsonify(compliance)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/users', methods=['GET'])
def list_users():
    """List all users"""
    try:
        if not rbac_manager:
            return jsonify({"users": []}), 200
        users = []
        for user_id, user in rbac_manager.users.items():
            users.append({
                "user_id": user_id,
                "email": user.email,
                "roles": [role.value for role in user.roles],
                "created_at": user.created_at.isoformat() if hasattr(user, 'created_at') else None
            })
        return jsonify({"users": users})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/users', methods=['POST'])
def create_user():
    """Create a new user"""
    try:
        data = request.json
        if not rbac_manager:
            return jsonify({"error": "RBAC manager not available"}), 503
        user = rbac_manager.create_user(
            user_id=data.get('user_id'),
            email=data.get('email'),
            roles=[Role[role.upper()] for role in data.get('roles', [])],
            created_by=data.get('created_by', 'api-admin')
        )
        return jsonify({
            "status": "success",
            "user": {
                "user_id": user.user_id,
                "email": user.email,
                "roles": [role.value for role in user.roles]
            }
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/services', methods=['GET'])
def list_services():
    """List available service translations"""
    from agents.refactor.refactor_agent import create_refactor_agent
    
    agent = create_refactor_agent()
    services = []
    
    for tool in agent.tools:
        if 'translate' in tool.__name__.lower():
            # Extract service names from function name
            name = tool.__name__
            if 'to' in name:
                parts = name.replace('translate_', '').split('_to_')
                if len(parts) == 2:
                    services.append({
                        "source": parts[0].replace('_', ' ').title(),
                        "target": parts[1].replace('_', ' ').title(),
                        "function": name
                    })
    
    return jsonify({"services": services})

@app.route('/api/refactor', methods=['POST'])
def refactor_code():
    """Refactor source code from AWS/Azure to GCP"""
    try:
        data = request.json
        source_code = data.get('source_code', '')
        source_platform = data.get('source_platform', 'aws').lower()
        target_platform = data.get('target_platform', 'gcp').lower()
        
        if not source_code:
            return jsonify({"error": "Source code is required"}), 400
        
        if target_platform != 'gcp':
            return jsonify({"error": "Only GCP target platform is currently supported"}), 400
        
        # Import refactor agent
        from agents.refactor.refactor_agent import create_refactor_agent
        from google.adk.runners import Runner
        from google.adk.sessions import InMemorySessionService
        from google.genai import types
        import asyncio
        
        # Create refactor agent
        refactor_agent = create_refactor_agent()
        
        # Create a session for the refactoring task
        session_service = InMemorySessionService()
        user_id = "api-user"
        session_id = f"refactor-{int(datetime.now().timestamp())}"
        app_name = "agents"
        
        # Create session
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        session = loop.run_until_complete(
            session_service.create_session(
                app_name=app_name,
                user_id=user_id,
                session_id=session_id
            )
        )
        
        # Create runner
        runner = Runner(
            agent=refactor_agent,
            app_name=app_name,
            session_service=session_service
        )
        
        # Prepare optimized prompt using Toon format for better token efficiency
        try:
            from utils.llm_prompt_optimizer import optimize_refactoring_prompt
            prompt = optimize_refactoring_prompt(
                source_code=source_code,
                source_platform=source_platform,
                target_platform=target_platform
            )
        except ImportError:
            # Fallback to original prompt format
            prompt = f"""You are a code refactoring expert. Refactor the following {source_platform.upper()} code to GCP equivalent code.

Source Code:
```python
{source_code}
```

Instructions:
1. Identify all AWS/Azure services and SDK calls in the code
2. Translate each service to its GCP equivalent:
   - AWS DynamoDB → Google Cloud Firestore
   - AWS S3 → Google Cloud Storage
   - AWS Lambda → Google Cloud Functions
   - AWS SQS → Google Cloud Pub/Sub
   - AWS SNS → Google Cloud Pub/Sub
   - AWS EC2 → Google Compute Engine
   - AWS RDS → Google Cloud SQL
   - Azure Cosmos DB → Firestore
   - Azure Blob Storage → Cloud Storage
   - Azure Functions → Cloud Functions
   - etc.
3. Update all imports (boto3 → google-cloud-* libraries)
4. Update SDK calls and method names to GCP equivalents
5. Maintain the same functionality and logic flow
6. Provide ONLY the refactored code in a Python code block

Return the complete refactored code ready to use."""
        
        user_message = types.Content(
            role='user',
            parts=[types.Part(text=prompt)]
        )
        
        # Run the refactoring
        refactored_code = ""
        changes = []
        
        async def run_refactor():
            nonlocal refactored_code, changes
            async for event in runner.run_async(
                user_id=user_id,
                session_id=session_id,
                new_message=user_message
            ):
                if event.content and event.content.parts:
                    refactored_code += event.content.parts[0].text + "\n"
                if event.is_final_response():
                    break
        
        loop.run_until_complete(run_refactor())
        loop.close()
        
        # Extract refactored code (clean up the response)
        if refactored_code:
            # Try to extract code blocks
            import re
            code_blocks = re.findall(r'```(?:python)?\n(.*?)```', refactored_code, re.DOTALL)
            if code_blocks:
                refactored_code = code_blocks[-1].strip()
            else:
                # If no code blocks, try to find the code section
                lines = refactored_code.split('\n')
                code_started = False
                cleaned_lines = []
                for line in lines:
                    if '```' in line or 'refactored' in line.lower() or 'gcp' in line.lower():
                        code_started = True
                    if code_started and not line.strip().startswith('```'):
                        cleaned_lines.append(line)
                if cleaned_lines:
                    refactored_code = '\n'.join(cleaned_lines).strip()
        
        # Generate summary of changes
        if source_platform == 'aws':
            if 'boto3' in source_code.lower() or 'dynamodb' in source_code.lower():
                changes.append({"type": "Database", "description": "DynamoDB → Firestore"})
            if 's3' in source_code.lower():
                changes.append({"type": "Storage", "description": "S3 → Cloud Storage"})
            if 'lambda' in source_code.lower():
                changes.append({"type": "Compute", "description": "Lambda → Cloud Functions"})
            if 'sqs' in source_code.lower():
                changes.append({"type": "Messaging", "description": "SQS → Pub/Sub"})
        
        return jsonify({
            "status": "success",
            "refactored_code": refactored_code or "Refactoring completed. Please check the response.",
            "changes": changes,
            "summary": f"Code refactored from {source_platform.upper()} to {target_platform.upper()}"
        })
        
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"Error in refactor_code: {error_details}")
        return jsonify({
            "error": str(e),
            "details": error_details
        }), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
