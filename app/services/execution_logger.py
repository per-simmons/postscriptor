"""
Execution logging service for tracking all publish operations.

Logs carousel publish, Twitter publish, video publish, and any other
automated or manual execution operations.
"""
import time
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID

from app.services.supabase import get_supabase_client

# Default test user UUID
DEFAULT_USER_ID = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"


class ExecutionLogger:
    """Logger for tracking execution of publish and generation operations."""

    def __init__(self, user_id: str = DEFAULT_USER_ID):
        self.user_id = user_id
        self.supabase = get_supabase_client()

    def start_execution(
        self,
        execution_type: str,
        post_id: Optional[str] = None,
        job_id: Optional[str] = None,
        platforms: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Start logging an execution.

        Args:
            execution_type: Type of execution (e.g., 'carousel_publish',
                          'twitter_publish', 'video_publish', 'carousel_generate')
            post_id: Associated post ID if applicable
            job_id: Associated job ID if applicable
            platforms: List of target platforms
            metadata: Additional metadata to store

        Returns:
            log_id: UUID of the created log entry
        """
        data = {
            "user_id": self.user_id,
            "execution_type": execution_type,
            "status": "started",
            "platforms": platforms or [],
            "metadata": metadata or {},
        }

        if post_id:
            data["post_id"] = post_id
        if job_id:
            data["job_id"] = job_id

        result = self.supabase.table("execution_logs").insert(data).execute()

        return result.data[0]["id"]

    def complete_execution(
        self,
        log_id: str,
        result_data: Optional[Dict[str, Any]] = None,
        metadata_update: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Mark an execution as completed successfully.

        Args:
            log_id: UUID of the log entry to update
            result_data: Result data from the execution (permalinks, IDs, etc.)
            metadata_update: Additional metadata to merge
        """
        # Get the original log to calculate duration
        original = self.supabase.table("execution_logs") \
            .select("started_at, metadata") \
            .eq("id", log_id) \
            .single() \
            .execute()

        started_at = datetime.fromisoformat(original.data["started_at"].replace("Z", "+00:00"))
        now = datetime.now(started_at.tzinfo)
        duration_ms = int((now - started_at).total_seconds() * 1000)

        # Merge metadata if provided
        existing_metadata = original.data.get("metadata", {}) or {}
        if metadata_update:
            existing_metadata.update(metadata_update)

        update_data = {
            "status": "completed",
            "completed_at": now.isoformat(),
            "duration_ms": duration_ms,
            "result_data": result_data or {},
            "metadata": existing_metadata,
        }

        self.supabase.table("execution_logs") \
            .update(update_data) \
            .eq("id", log_id) \
            .execute()

    def fail_execution(
        self,
        log_id: str,
        error_message: str,
        result_data: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Mark an execution as failed.

        Args:
            log_id: UUID of the log entry to update
            error_message: Error message describing the failure
            result_data: Any partial result data
        """
        # Get the original log to calculate duration
        original = self.supabase.table("execution_logs") \
            .select("started_at") \
            .eq("id", log_id) \
            .single() \
            .execute()

        started_at = datetime.fromisoformat(original.data["started_at"].replace("Z", "+00:00"))
        now = datetime.now(started_at.tzinfo)
        duration_ms = int((now - started_at).total_seconds() * 1000)

        update_data = {
            "status": "failed",
            "completed_at": now.isoformat(),
            "duration_ms": duration_ms,
            "error_message": error_message,
            "result_data": result_data or {},
        }

        self.supabase.table("execution_logs") \
            .update(update_data) \
            .eq("id", log_id) \
            .execute()

    def get_logs(
        self,
        limit: int = 50,
        execution_type: Optional[str] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Fetch execution logs for the user.

        Args:
            limit: Maximum number of logs to return
            execution_type: Filter by execution type
            status: Filter by status

        Returns:
            List of log entries
        """
        query = self.supabase.table("execution_logs") \
            .select("*") \
            .eq("user_id", self.user_id) \
            .order("created_at", desc=True) \
            .limit(limit)

        if execution_type:
            query = query.eq("execution_type", execution_type)
        if status:
            query = query.eq("status", status)

        result = query.execute()
        return result.data


# Convenience function for quick logging
def log_execution(
    execution_type: str,
    user_id: str = DEFAULT_USER_ID,
    **kwargs
) -> ExecutionLogger:
    """
    Context manager style helper for logging executions.

    Usage:
        logger = ExecutionLogger(user_id)
        log_id = logger.start_execution("carousel_publish", post_id=post_id, platforms=platforms)
        try:
            # ... do the work ...
            logger.complete_execution(log_id, result_data={"permalinks": {...}})
        except Exception as e:
            logger.fail_execution(log_id, str(e))
            raise
    """
    return ExecutionLogger(user_id)
