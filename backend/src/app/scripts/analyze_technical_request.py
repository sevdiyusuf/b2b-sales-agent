import argparse
import asyncio
import json
import sys
from pathlib import Path
from uuid import uuid4

from pydantic import TypeAdapter

from app.agents.technical_request import (
    AgentStatus,
    TechnicalRequestAgentState,
    create_initial_technical_request_state,
    create_technical_request_graph,
)
from app.application.services.technical_request_analyzer import TechnicalRequestAnalyzer
from app.core.config import get_settings
from app.core.exceptions import ApplicationError
from app.llm.context import LLMContext
from app.llm.exceptions import LLMError
from app.llm.factory import create_llm_provider


def _print_error_json(
    *,
    request_id: str,
    code: str,
    message: str,
    retryable: bool | None = None,
) -> None:
    error: dict[str, object] = {
        "code": code,
        "message": message,
    }
    if retryable is not None:
        error["retryable"] = retryable

    payload = {
        "success": False,
        "error": error,
        "meta": {
            "request_id": request_id,
        },
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2), file=sys.stderr)


def _read_request_text_from_file(path_value: str) -> str:
    path = Path(path_value)
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"Could not read request file '{path_value}': {exc}") from exc


async def run_cli() -> int:
    parser = argparse.ArgumentParser(description="Technical Request Analysis CLI")
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument("--text", type=str, help="Technical request text")
    input_group.add_argument("--file", type=str, help="Path to a UTF-8 text file")
    args = parser.parse_args()

    settings = get_settings()
    request_id = uuid4().hex

    if args.text is not None:
        request_text = args.text
    else:
        try:
            request_text = _read_request_text_from_file(args.file)
        except ValueError as exc:
            _print_error_json(
                request_id=request_id,
                code="INPUT_FILE_ERROR",
                message=str(exc),
            )
            return 1

    context = LLMContext(request_id=request_id)
    state_adapter = TypeAdapter(TechnicalRequestAgentState)

    try:
        initial_state = create_initial_technical_request_state(
            request_text=request_text,
            context=context,
        )
        async with create_llm_provider(settings) as provider:
            analyzer = TechnicalRequestAnalyzer(provider=provider)
            graph = create_technical_request_graph(analyzer=analyzer)
            result = await graph.ainvoke(initial_state)
    except LLMError as exc:
        _print_error_json(
            request_id=request_id,
            code=exc.code,
            message=exc.message,
            retryable=exc.retryable,
        )
        return 1
    except ApplicationError as exc:
        _print_error_json(
            request_id=request_id,
            code=exc.code,
            message=exc.message,
        )
        return 1

    print(state_adapter.dump_json(result, indent=2).decode("utf-8"))
    exit_code = 0 if result["status"] == AgentStatus.completed else 1
    return exit_code


def main() -> None:
    raise SystemExit(asyncio.run(run_cli()))


if __name__ == "__main__":
    main()
