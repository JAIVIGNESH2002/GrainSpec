import os
import logging

from azure.monitor.opentelemetry import configure_azure_monitor
from opentelemetry import trace, metrics
from opentelemetry.sdk.resources import Resource
logger = logging.getLogger("grainspec")


def initialize_telemetry():
    connection_string = os.getenv(
        "APPLICATIONINSIGHTS_CONNECTION_STRING"
    )

    if not connection_string:
        logger.warning(
            "Application Insights telemetry is disabled"
        )
        return

    configure_azure_monitor(
        connection_string=connection_string,
        resource=Resource.create({
            "service.name": "grainspec-api",
            "service.version": "1.1.0",
            "deployment.environment.name": "dev"
        }),
        logger_name="grainspec",
        sampling_ratio=1.0,
        enable_live_metrics=False,
         instrumentation_options={
        "fastapi": {"enabled": False}
    }
    )

tracer = trace.get_tracer("grainspec")
meter = metrics.get_meter("grainspec")

token_counter = meter.create_counter(
    name="grainspec.ai.tokens",
    unit="{token}",
    description="Tokens consumed by AI operations"
)

operation_latency = meter.create_histogram(
    name="grainspec.ai.operation.duration",
    unit="ms",
    description="Duration of individual RAG operations"
)

isolation_violations = meter.create_counter(
    name="grainspec.security.tenant_isolation_violations",
    unit="{violation}",
    description="Detected cross-tenant retrieval violations"
)