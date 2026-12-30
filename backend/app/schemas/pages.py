from .applications import Application, ApplicationSummary
from .common import Page
from .responses import ResponseRow, ResponseSummary


class ApplicationPage(Page[Application]):
    summary: ApplicationSummary


class ResponsePage(Page[ResponseRow]):
    summary: ResponseSummary
