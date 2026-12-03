import os
import logging
import functools

from contextlib import contextmanager
from azure.identity import ManagedIdentityCredential
from azure.monitor.opentelemetry import configure_azure_monitor

from opentelemetry import trace
from opentelemetry.context import attach, detach
from opentelemetry.propagate import extract
from opentelemetry.trace import SpanKind, Status, StatusCode


TELEMETRY_ENABLED = False

telemetry_logger = logging.getLogger("nhl.telemetry")
telemetry_logger.setLevel(logging.INFO)

tracer = trace.get_tracer("nhl.database")


def initialize_telemetry():
    global TELEMETRY_ENABLED

    if TELEMETRY_ENABLED:
        return

    connection_string = os.getenv(
        "APPLICATIONINSIGHTS_CONNECTION_STRING"
    )

    if not connection_string:
        logging.info(
            "Additional Azure Monitor telemetry is disabled."
        )
        return

    try:
        client_id = os.getenv("AZURE_CLIENT_ID")

        credential = (
            ManagedIdentityCredential(client_id=client_id)
            if client_id
            else ManagedIdentityCredential()
        )

        configure_azure_monitor(
            connection_string=connection_string,
            credential=credential,
            logger_name="nhl.telemetry",
            enable_live_metrics=False,
            enable_performance_counters=False,
            disable_offline_storage=True,
            instrumentation_options={
                "azure_sdk": {"enabled": False},
                "django": {"enabled": False},
                "fastapi": {"enabled": False},
                "flask": {"enabled": False},
                "psycopg2": {"enabled": False},
                "requests": {"enabled": False},
                "urllib": {"enabled": False},
                "urllib3": {"enabled": False},
                "httpx": {"enabled": False}
            }
        )

        telemetry_logger.propagate = False

        TELEMETRY_ENABLED = True

        logging.info(
            "Additional Azure Monitor telemetry initialized."
        )

    except Exception:
        logging.warning(
            "Additional telemetry initialization failed. "
            "Core API functionality remains available."
        )


@contextmanager
def request_trace_context(function_context):
    if not TELEMETRY_ENABLED or function_context is None:
        yield
        return

    try:
        trace_context = function_context.trace_context

        carrier = {
            "traceparent": trace_context.Traceparent,
            "tracestate": trace_context.Tracestate or ""
        }

        context_token = attach(extract(carrier))

    except Exception:
        logging.warning(
            "Request trace correlation could not be initialized."
        )
        yield
        return

    try:
        yield
    finally:
        detach(context_token)


def record_validation_event(updated_count, timestamp):
    if not TELEMETRY_ENABLED:
        return

    try:
        telemetry_logger.info(
            "NHL batch validation completed successfully.",
            extra={
                "microsoft.custom_event.name": "ValidationTriggered",
                "updatedCount": updated_count,
                "timestamp": timestamp,
                "goalThreshold": 40,
                "validationStatus": "Success"
            }
        )

    except Exception:
        logging.warning(
            "Custom validation event could not be recorded."
        )


def track_sql_dependency(operation_name):
    def decorator(handler):

        @functools.wraps(handler)
        def wrapper(*args, **kwargs):

            if not TELEMETRY_ENABLED:
                return handler(*args, **kwargs)

            server = os.getenv(
                "SQL_SERVER",
                "sql-final-nhl-dm.database.windows.net"
            )

            database = os.getenv(
                "SQL_DATABASE",
                "sqldb-final-nhl-dm"
            )

            with tracer.start_as_current_span(
                operation_name,
                kind=SpanKind.CLIENT,
                attributes={
                    "db.system": "mssql",
                    "db.name": database,
                    "db.operation": operation_name,
                    "server.address": server,
                    "server.port": 1433,
                    "net.peer.name": server,
                    "db.system.name": "microsoft.sql_server",
                    "db.namespace": database
                },
                record_exception=False,
                set_status_on_exception=False
            ) as span:

                try:
                    result = handler(*args, **kwargs)

                    span.set_status(
                        Status(StatusCode.OK)
                    )

                    return result

                except Exception:
                    span.set_status(
                        Status(
                            StatusCode.ERROR,
                            "Azure SQL operation failed"
                        )
                    )

                    raise

        return wrapper

    return decorator