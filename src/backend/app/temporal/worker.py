"""Temporal Worker runner: Registers activities, workflows, and handles standalone and embedded lifecycle."""

from __future__ import annotations

import asyncio
import logging
import signal
import sys

from temporalio.client import Client
from temporalio.worker import Worker

from app.core.config import settings
from app.temporal.activities.audit import record_workflow_audit
from app.temporal.activities.capacity import enforce_approval_capacity
from app.temporal.activities.execution import execute_device_commands
from app.temporal.activities.rollback import compensate_device_rollback
from app.temporal.activities.rule_eval import evaluate_change_rules
from app.temporal.activities.run_milestone import record_run_milestone
from app.temporal.activities.snapshot import collect_device_snapshot
from app.temporal.client import get_temporal_client
from app.temporal.workflows.device_change import DeviceChangeWorkflow

logger = logging.getLogger(__name__)


def create_ops_worker(client: Client, task_queue: str | None = None) -> Worker:
    """Create a configured Temporal Worker instance for Harukaze operations."""
    queue = task_queue or settings.TEMPORAL_TASK_QUEUE

    workflows = [
        DeviceChangeWorkflow,
    ]

    activities = [
        collect_device_snapshot,
        evaluate_change_rules,
        execute_device_commands,
        compensate_device_rollback,
        record_workflow_audit,
        enforce_approval_capacity,
        record_run_milestone,
    ]


    logger.info(
        "Instantiating Worker on queue '%s' with %d workflow(s) and %d activity(ies)",
        queue,
        len(workflows),
        len(activities),
    )

    return Worker(
        client,
        task_queue=queue,
        workflows=workflows,
        activities=activities,
    )


async def run_worker(
    stop_event: asyncio.Event | None = None,
    task_queue: str | None = None,
) -> None:
    """Run the Temporal worker until stop_event is triggered or OS signal is received."""
    client = await get_temporal_client()
    worker = create_ops_worker(client, task_queue=task_queue)

    if stop_event is None:
        stop_event = asyncio.Event()

        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, lambda s=sig: stop_event.set())
            except NotImplementedError:
                # Windows or unsupported environment
                pass

    logger.info("Temporal Worker polling task queue '%s'...", task_queue or settings.TEMPORAL_TASK_QUEUE)

    worker_task = asyncio.create_task(worker.run())
    stop_task = asyncio.create_task(stop_event.wait())

    _, pending = await asyncio.wait(
        [worker_task, stop_task],
        return_when=asyncio.FIRST_COMPLETED,
    )

    for p in pending:
        p.cancel()

    logger.info("Temporal Worker shut down gracefully.")


def main() -> None:
    """CLI entrypoint for standalone worker execution: python -m app.temporal.worker."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    logger.info("Starting standalone Harukaze Temporal Worker...")
    try:
        asyncio.run(run_worker())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Standalone Worker stopped by user/system signal.")
        sys.exit(0)


if __name__ == "__main__":
    main()
