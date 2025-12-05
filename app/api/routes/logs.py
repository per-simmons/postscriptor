"""
Execution logs API routes.

Provides access to execution history for publish operations.
"""
from typing import Optional
from fastapi import APIRouter

from app.services.execution_logger import ExecutionLogger

router = APIRouter()

# Default test user UUID
TEST_USER_ID = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"


@router.get("")
async def get_execution_logs(
    user_id: str = TEST_USER_ID,
    execution_type: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50
):
    """
    Get execution logs for the user.

    Args:
        execution_type: Filter by type (carousel_publish, twitter_publish, video_publish)
        status: Filter by status (started, completed, failed)
        limit: Maximum number of logs to return (default 50)

    Returns:
        List of execution log entries
    """
    logger = ExecutionLogger(user_id)
    logs = logger.get_logs(
        limit=limit,
        execution_type=execution_type,
        status=status
    )

    return {"logs": logs, "count": len(logs)}
