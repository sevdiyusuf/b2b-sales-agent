from app.core.exceptions import ApplicationError


class ToolNotFoundError(ApplicationError):
    code = "TOOL_NOT_FOUND"
    default_message = "The requested tool was not found."


class DuplicateToolError(ApplicationError):
    code = "DUPLICATE_TOOL"
    default_message = "A tool with this name is already registered."
