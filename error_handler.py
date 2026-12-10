import logging

import openai

from azure.core.exceptions import (
    AzureError,
    HttpResponseError,
    ClientAuthenticationError,
    ServiceRequestError,
    ServiceResponseError
)

from fastapi.responses import JSONResponse

from errors import TenantIsolationError

logger = logging.getLogger("grainspec.errors")


def handle_error(error, request_id):

    status = 500
    code = "INTERNAL_ERROR"
    message = "An unexpected error occurred"
    retryable = False

    if isinstance(error, TenantIsolationError):
        code = "TENANT_ISOLATION_VIOLATION"
        message = "Unable to process the request"

    elif isinstance(error, openai.RateLimitError):
        status = 503
        code = "DEPENDENCY_RATE_LIMITED"
        message = "AI service is temporarily busy"
        retryable = True

    elif isinstance(error, openai.APITimeoutError):
        status = 504
        code = "DEPENDENCY_TIMEOUT"
        message = "AI service timed out"
        retryable = True

    elif isinstance(error, (
        openai.AuthenticationError,
        openai.PermissionDeniedError,
        ClientAuthenticationError
    )):
        status = 503
        code = "DEPENDENCY_AUTH_FAILURE"
        message = "A required service is unavailable"

    elif isinstance(error, (
        openai.APIConnectionError,
        ServiceRequestError,
        ServiceResponseError
    )):
        status = 503
        code = "DEPENDENCY_CONNECTION_FAILURE"
        message = "Unable to connect to a required service"
        retryable = True

    elif isinstance(error, HttpResponseError):

        upstream_status = error.status_code

        status = 503
        code = "DEPENDENCY_ERROR"
        message = "A required service is unavailable"

        if upstream_status in (401, 403):
            code = "DEPENDENCY_AUTH_FAILURE"

        elif upstream_status == 429:
            code = "DEPENDENCY_RATE_LIMITED"
            retryable = True

        elif upstream_status in (500, 502, 503, 504):
            retryable = True

    elif isinstance(error, openai.InternalServerError):
        status = 503
        code = "DEPENDENCY_ERROR"
        message = "AI service is temporarily unavailable"
        retryable = True

    elif isinstance(error, (openai.APIError, AzureError)):
        status = 503
        code = "DEPENDENCY_ERROR"
        message = "A required service is unavailable"

    log_level = (
        logging.CRITICAL
        if isinstance(error, TenantIsolationError)
        else logging.ERROR
    )

    logger.log(
        log_level,
        "request_id=%s error_code=%s status=%s exception_type=%s",
        request_id,
        code,
        status,
        type(error).__name__
    )

    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "code": code,
                "message": message,
                "retryable": retryable,
                "request_id": request_id
            }
        },
        headers={"X-Request-ID": request_id}
    )