import logging
from contextvars import ContextVar
from uuid import UUID, uuid4


request_id = ContextVar("request_id", default="-")
logger = logging.getLogger("http.requests")


class RequestFilter(logging.Filter):
    def filter(self, record):
        record.request_id = getattr(getattr(record, "request", None), "request_id", request_id.get())
        return True


class RequestIdMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            value = UUID(request.headers.get("X-Request-ID", ""))
        except ValueError:
            value = uuid4()
        request.request_id = str(value)
        token = request_id.set(str(value))
        try:
            response = self.get_response(request)
            response["X-Request-ID"] = str(value)
            level = logging.ERROR if response.status_code >= 500 else logging.INFO
            logger.log(level, "%s %s %d", request.method, request.path, response.status_code)
            return response
        finally:
            request_id.reset(token)
