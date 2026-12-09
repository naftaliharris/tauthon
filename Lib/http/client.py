from httplib import *
from httplib import __doc__, HTTPMessage, LineTooLong, error
# Not in the __all__ of httplib, but in http.client of Python 3 and of
# the future package for Python 2:
from httplib import (HTTP_PORT, HTTPS_PORT,
                     CONTINUE, SWITCHING_PROTOCOLS, PROCESSING,
                     OK, CREATED, ACCEPTED, NON_AUTHORITATIVE_INFORMATION,
                     NO_CONTENT, RESET_CONTENT, PARTIAL_CONTENT,
                     MULTI_STATUS, IM_USED,
                     MULTIPLE_CHOICES, MOVED_PERMANENTLY, FOUND, SEE_OTHER,
                     NOT_MODIFIED, USE_PROXY, TEMPORARY_REDIRECT,
                     BAD_REQUEST, UNAUTHORIZED, PAYMENT_REQUIRED, FORBIDDEN,
                     NOT_FOUND, METHOD_NOT_ALLOWED, NOT_ACCEPTABLE,
                     PROXY_AUTHENTICATION_REQUIRED, REQUEST_TIMEOUT,
                     CONFLICT, GONE, LENGTH_REQUIRED, PRECONDITION_FAILED,
                     REQUEST_ENTITY_TOO_LARGE, REQUEST_URI_TOO_LONG,
                     UNSUPPORTED_MEDIA_TYPE, REQUESTED_RANGE_NOT_SATISFIABLE,
                     EXPECTATION_FAILED, UNPROCESSABLE_ENTITY, LOCKED,
                     FAILED_DEPENDENCY, UPGRADE_REQUIRED,
                     INTERNAL_SERVER_ERROR, NOT_IMPLEMENTED, BAD_GATEWAY,
                     SERVICE_UNAVAILABLE, GATEWAY_TIMEOUT,
                     HTTP_VERSION_NOT_SUPPORTED, INSUFFICIENT_STORAGE,
                     NOT_EXTENDED, MAXAMOUNT)

__all__ = ["HTTPResponse", "HTTPConnection",
           "HTTPException", "NotConnected", "UnknownProtocol",
           "UnknownTransferEncoding", "UnimplementedFileMode",
           "IncompleteRead", "InvalidURL", "ImproperConnectionState",
           "CannotSendRequest", "CannotSendHeader", "ResponseNotReady",
           "BadStatusLine", "LineTooLong", "error", "responses"]
try:
    HTTPSConnection
except NameError:
    pass
else:
    __all__.append("HTTPSConnection")
