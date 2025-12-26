"""
CostTracker - Track LLM API costs with SQLite storage.
"""

import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

from .pricing import get_pricing, ModelPricing, PRICING_DATABASE


class AlertLevel(Enum):
    """Budget alert levels."""
    OK = "ok"
    WARNING = "warning"  # 80% of budget
    CRITICAL = "critical"  # 100% of budget


@dataclass
class APICallLog:
    """Record of a single API call."""
    id: Optional[int]
    timestamp: datetime
    model: str
    input_tokens: int
    output_tokens: int
    cost: float
    project: Optional[str]
    tags: List[str]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "model": self.model,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "cost": self.cost,
            "project": self.project,
            "tags": self.tags,
            "metadata": self.metadata,
        }


@dataclass
class Budget:
    """Budget configuration."""
    amount: float
    period: str  # "day", "week", "month"
    warning_threshold: float = 0.8
    critical_threshold: float = 1.0


@dataclass
class BudgetStatus:
    """Current budget status."""
    budget: Budget
    spent: float
    remaining: float
    percentage: float
    alert_level: AlertLevel
    period_start: datetime
    period_end: datetime


class CostTracker:
    """
    Track LLM API costs with SQLite storage.

    Features:
    - Log API calls with tokens and costs
    - Track by project and tags
    - Set budgets with alerts
    - Generate reports
    - Export data
    """

    DEFAULT_DB_PATH = Path.home() / ".cost_tracker" / "costs.db"

    def __init__(self, db_path: Optional[Path] = None):
        """Initialize the cost tracker."""
        self.db_path = db_path or self.DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Initialize the SQLite database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS api_calls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    model TEXT NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    cost REAL NOT NULL,
                    project TEXT,
                    tags TEXT,
                    metadata TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS budgets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    amount REAL NOT NULL,
                    period TEXT NOT NULL,
                    warning_threshold REAL DEFAULT 0.8,
                    critical_threshold REAL DEFAULT 1.0,
                    created_at TEXT NOT NULL,
                    active INTEGER DEFAULT 1
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_api_calls_timestamp
                ON api_calls(timestamp)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_api_calls_project
                ON api_calls(project)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_api_calls_model
                ON api_calls(model)
            """)
            conn.commit()

    def log_call(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
        project: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        timestamp: Optional[datetime] = None,
        cost: Optional[float] = None,
    ) -> APICallLog:
        """
        Log an API call.

        Args:
            model: Model identifier (e.g., "gpt-4o", "claude-3-sonnet")
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            project: Optional project name for grouping
            tags: Optional list of tags
            metadata: Optional additional metadata
            timestamp: Optional timestamp (defaults to now)
            cost: Optional override cost (calculated from pricing if not provided)

        Returns:
            The logged API call record
        """
        timestamp = timestamp or datetime.now()
        tags = tags or []
        metadata = metadata or {}

        # Calculate cost if not provided
        if cost is None:
            pricing = get_pricing(model)
            if pricing:
                cost = pricing.calculate_cost(input_tokens, output_tokens)
            else:
                # Unknown model - cost will be 0
                cost = 0.0

        call = APICallLog(
            id=None,
            timestamp=timestamp,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost=cost,
            project=project,
            tags=tags,
            metadata=metadata,
        )

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO api_calls
                (timestamp, model, input_tokens, output_tokens, cost, project, tags, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    timestamp.isoformat(),
                    model,
                    input_tokens,
                    output_tokens,
                    cost,
                    project,
                    json.dumps(tags),
                    json.dumps(metadata),
                ),
            )
            call.id = cursor.lastrowid
            conn.commit()

        return call

    def get_calls(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        project: Optional[str] = None,
        model: Optional[str] = None,
        tags: Optional[List[str]] = None,
        limit: Optional[int] = None,
    ) -> List[APICallLog]:
        """
        Get API call logs with optional filters.
        """
        query = "SELECT * FROM api_calls WHERE 1=1"
        params: List[Any] = []

        if start_date:
            query += " AND timestamp >= ?"
            params.append(start_date.isoformat())

        if end_date:
            query += " AND timestamp <= ?"
            params.append(end_date.isoformat())

        if project:
            query += " AND project = ?"
            params.append(project)

        if model:
            query += " AND model = ?"
            params.append(model)

        query += " ORDER BY timestamp DESC"

        if limit:
            query += " LIMIT ?"
            params.append(limit)

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            rows = cursor.fetchall()

        calls = []
        for row in rows:
            call = APICallLog(
                id=row["id"],
                timestamp=datetime.fromisoformat(row["timestamp"]),
                model=row["model"],
                input_tokens=row["input_tokens"],
                output_tokens=row["output_tokens"],
                cost=row["cost"],
                project=row["project"],
                tags=json.loads(row["tags"]) if row["tags"] else [],
                metadata=json.loads(row["metadata"]) if row["metadata"] else {},
            )

            # Filter by tags if specified
            if tags:
                if not any(tag in call.tags for tag in tags):
                    continue

            calls.append(call)

        return calls

    def get_total_cost(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        project: Optional[str] = None,
        model: Optional[str] = None,
    ) -> float:
        """Get total cost for the given filters."""
        query = "SELECT SUM(cost) as total FROM api_calls WHERE 1=1"
        params: List[Any] = []

        if start_date:
            query += " AND timestamp >= ?"
            params.append(start_date.isoformat())

        if end_date:
            query += " AND timestamp <= ?"
            params.append(end_date.isoformat())

        if project:
            query += " AND project = ?"
            params.append(project)

        if model:
            query += " AND model = ?"
            params.append(model)

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(query, params)
            result = cursor.fetchone()
            return result[0] or 0.0

    def get_report(
        self,
        period: str = "month",
        group_by: str = "model",
    ) -> Dict[str, Any]:
        """
        Generate a cost report.

        Args:
            period: "day", "week", or "month"
            group_by: "model", "project", or "day"

        Returns:
            Report dictionary with totals and breakdowns
        """
        now = datetime.now()

        if period == "day":
            start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
        elif period == "week":
            start_date = now - timedelta(days=now.weekday())
            start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
        else:  # month
            start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        calls = self.get_calls(start_date=start_date)

        total_cost = sum(c.cost for c in calls)
        total_input_tokens = sum(c.input_tokens for c in calls)
        total_output_tokens = sum(c.output_tokens for c in calls)
        total_calls = len(calls)

        # Group breakdown
        breakdown: Dict[str, Dict[str, Any]] = {}
        for call in calls:
            if group_by == "model":
                key = call.model
            elif group_by == "project":
                key = call.project or "(no project)"
            else:  # day
                key = call.timestamp.strftime("%Y-%m-%d")

            if key not in breakdown:
                breakdown[key] = {
                    "cost": 0.0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "calls": 0,
                }

            breakdown[key]["cost"] += call.cost
            breakdown[key]["input_tokens"] += call.input_tokens
            breakdown[key]["output_tokens"] += call.output_tokens
            breakdown[key]["calls"] += 1

        return {
            "period": period,
            "start_date": start_date.isoformat(),
            "end_date": now.isoformat(),
            "total_cost": total_cost,
            "total_input_tokens": total_input_tokens,
            "total_output_tokens": total_output_tokens,
            "total_calls": total_calls,
            "breakdown": breakdown,
        }

    def set_budget(
        self,
        amount: float,
        period: str = "month",
        warning_threshold: float = 0.8,
        critical_threshold: float = 1.0,
    ) -> Budget:
        """
        Set a budget for cost tracking.

        Args:
            amount: Budget amount in USD
            period: "day", "week", or "month"
            warning_threshold: Percentage (0-1) for warning alert
            critical_threshold: Percentage (0-1) for critical alert
        """
        # Deactivate existing budgets
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE budgets SET active = 0 WHERE active = 1")

            conn.execute(
                """
                INSERT INTO budgets
                (amount, period, warning_threshold, critical_threshold, created_at, active)
                VALUES (?, ?, ?, ?, ?, 1)
                """,
                (
                    amount,
                    period,
                    warning_threshold,
                    critical_threshold,
                    datetime.now().isoformat(),
                ),
            )
            conn.commit()

        return Budget(
            amount=amount,
            period=period,
            warning_threshold=warning_threshold,
            critical_threshold=critical_threshold,
        )

    def get_budget(self) -> Optional[Budget]:
        """Get the current active budget."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM budgets WHERE active = 1 ORDER BY created_at DESC LIMIT 1"
            )
            row = cursor.fetchone()

        if not row:
            return None

        return Budget(
            amount=row["amount"],
            period=row["period"],
            warning_threshold=row["warning_threshold"],
            critical_threshold=row["critical_threshold"],
        )

    def get_budget_status(self) -> Optional[BudgetStatus]:
        """Get current budget status with alert level."""
        budget = self.get_budget()
        if not budget:
            return None

        now = datetime.now()

        # Calculate period boundaries
        if budget.period == "day":
            period_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            period_end = period_start + timedelta(days=1)
        elif budget.period == "week":
            period_start = now - timedelta(days=now.weekday())
            period_start = period_start.replace(hour=0, minute=0, second=0, microsecond=0)
            period_end = period_start + timedelta(days=7)
        else:  # month
            period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            if now.month == 12:
                period_end = period_start.replace(year=now.year + 1, month=1)
            else:
                period_end = period_start.replace(month=now.month + 1)

        spent = self.get_total_cost(start_date=period_start, end_date=now)
        remaining = max(0, budget.amount - spent)
        percentage = spent / budget.amount if budget.amount > 0 else 0

        # Determine alert level
        if percentage >= budget.critical_threshold:
            alert_level = AlertLevel.CRITICAL
        elif percentage >= budget.warning_threshold:
            alert_level = AlertLevel.WARNING
        else:
            alert_level = AlertLevel.OK

        return BudgetStatus(
            budget=budget,
            spent=spent,
            remaining=remaining,
            percentage=percentage,
            alert_level=alert_level,
            period_start=period_start,
            period_end=period_end,
        )

    def export_data(
        self,
        format: str = "json",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        project: Optional[str] = None,
    ) -> str:
        """
        Export cost data.

        Args:
            format: "json" or "csv"
            start_date: Optional start date filter
            end_date: Optional end date filter
            project: Optional project filter

        Returns:
            Formatted data string
        """
        calls = self.get_calls(
            start_date=start_date,
            end_date=end_date,
            project=project,
        )

        if format == "json":
            data = [call.to_dict() for call in calls]
            return json.dumps(data, indent=2)

        elif format == "csv":
            import csv
            import io

            output = io.StringIO()
            writer = csv.writer(output)

            # Header
            writer.writerow([
                "id",
                "timestamp",
                "model",
                "input_tokens",
                "output_tokens",
                "cost",
                "project",
                "tags",
            ])

            # Data rows
            for call in calls:
                writer.writerow([
                    call.id,
                    call.timestamp.isoformat(),
                    call.model,
                    call.input_tokens,
                    call.output_tokens,
                    f"{call.cost:.6f}",
                    call.project or "",
                    ",".join(call.tags),
                ])

            return output.getvalue()

        else:
            raise ValueError(f"Unsupported format: {format}")

    def clear_data(self, confirm: bool = False):
        """Clear all tracked data. Requires confirmation."""
        if not confirm:
            raise ValueError("Must set confirm=True to clear data")

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM api_calls")
            conn.execute("DELETE FROM budgets")
            conn.commit()
