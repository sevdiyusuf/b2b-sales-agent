import io
import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from app.agents.technical_request import (
    AgentStatus,
    TechnicalRequestAgentState,
)
from app.llm.exceptions import LLMConfigurationError
from app.scripts.analyze_technical_request import run_cli


def make_test_settings():
    from app.core.config import Settings

    return Settings(
        _env_file=None,
        database_url="postgresql+asyncpg://test:test@localhost/test",
        llm_provider="ollama",
        ollama_host="http://localhost:11434",
        ollama_model="llama3.1:8b",
        ollama_timeout_seconds=120.0,
    )


def make_completed_state(
    request_id: str = "test-request-id", request_text: str = "test request text"
) -> TechnicalRequestAgentState:
    return {
        "request_id": request_id,
        "actor_id": None,
        "request_text": request_text,
        "status": AgentStatus.completed,
        "analysis": {"items": []},
        "llm_meta": {
            "request_id": request_id,
            "provider": "ollama",
            "model": "llama3.1:8b",
            "duration_ms": 100.0,
            "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
        },
        "errors": (),
    }


def make_failed_state(
    request_id: str = "test-request-id", request_text: str = "test request text"
) -> TechnicalRequestAgentState:
    return {
        "request_id": request_id,
        "actor_id": None,
        "request_text": request_text,
        "status": AgentStatus.failed,
        "analysis": None,
        "llm_meta": None,
        "errors": (
            {
                "code": "SOME_ERROR",
                "message": "Something went wrong",
                "retryable": False,
                "node": "analyze_technical_request",
            },
        ),
    }


@pytest.mark.asyncio
@patch("sys.argv", ["analyze_technical_request", "--text", "5 Siemens PLC"])
@patch("app.scripts.analyze_technical_request.get_settings")
@patch("app.scripts.analyze_technical_request.create_llm_provider")
@patch("app.scripts.analyze_technical_request.create_technical_request_graph")
async def test_cli_text_input_completed(mock_create_graph, mock_create_provider, mock_get_settings):
    mock_settings = make_test_settings()
    mock_get_settings.return_value = mock_settings

    mock_provider = AsyncMock()
    mock_provider_ctx = MagicMock()
    mock_provider_ctx.__aenter__.return_value = mock_provider
    mock_provider_ctx.__aexit__.return_value = None
    mock_create_provider.return_value = mock_provider_ctx

    mock_graph = AsyncMock()
    completed_state = make_completed_state(request_text="5 Siemens PLC")
    mock_graph.ainvoke.return_value = completed_state
    mock_create_graph.return_value = mock_graph

    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()

    with patch("sys.stdout", stdout_capture), patch("sys.stderr", stderr_capture):
        exit_code = await run_cli()

    assert exit_code == 0
    stdout_output = stdout_capture.getvalue()
    stderr_output = stderr_capture.getvalue()

    # Verify stderr is empty
    assert stderr_output == ""

    # Verify stdout is valid JSON
    output_json = json.loads(stdout_output)
    assert output_json["status"] == "completed"
    assert output_json["request_text"] == "5 Siemens PLC"

    # Verify graph was called correctly
    mock_graph.ainvoke.assert_awaited_once()
    args, _ = mock_graph.ainvoke.call_args
    initial_state = args[0]
    assert initial_state["request_text"] == "5 Siemens PLC"

    # Verify settings passed to factory
    mock_create_provider.assert_called_once_with(mock_settings)


@pytest.mark.asyncio
@patch("sys.argv", ["analyze_technical_request", "--text", "5 Siemens PLC"])
@patch("app.scripts.analyze_technical_request.get_settings")
@patch("app.scripts.analyze_technical_request.create_llm_provider")
@patch("app.scripts.analyze_technical_request.create_technical_request_graph")
async def test_cli_text_input_failed_state(
    mock_create_graph, mock_create_provider, mock_get_settings
):
    mock_settings = make_test_settings()
    mock_get_settings.return_value = mock_settings

    mock_provider = AsyncMock()
    mock_provider_ctx = MagicMock()
    mock_provider_ctx.__aenter__.return_value = mock_provider
    mock_provider_ctx.__aexit__.return_value = None
    mock_create_provider.return_value = mock_provider_ctx

    mock_graph = AsyncMock()
    failed_state = make_failed_state(request_text="5 Siemens PLC")
    mock_graph.ainvoke.return_value = failed_state
    mock_create_graph.return_value = mock_graph

    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()

    with patch("sys.stdout", stdout_capture), patch("sys.stderr", stderr_capture):
        exit_code = await run_cli()

    assert exit_code == 1
    stdout_output = stdout_capture.getvalue()
    stderr_output = stderr_capture.getvalue()

    # Verify stderr is empty
    assert stderr_output == ""

    # Verify stdout is valid JSON
    output_json = json.loads(stdout_output)
    assert output_json["status"] == "failed"
    assert output_json["errors"] == list(failed_state["errors"])


@pytest.mark.asyncio
@patch("app.scripts.analyze_technical_request.get_settings")
@patch("app.scripts.analyze_technical_request.create_llm_provider")
@patch("app.scripts.analyze_technical_request.create_technical_request_graph")
async def test_cli_file_input_completed(
    mock_create_graph, mock_create_provider, mock_get_settings, tmp_path
):
    test_content = "5 Siemens PLC and 10 power supplies"
    test_file = tmp_path / "request.txt"
    test_file.write_text(test_content, encoding="utf-8")

    mock_settings = make_test_settings()
    mock_get_settings.return_value = mock_settings

    mock_provider = AsyncMock()
    mock_provider_ctx = MagicMock()
    mock_provider_ctx.__aenter__.return_value = mock_provider
    mock_provider_ctx.__aexit__.return_value = None
    mock_create_provider.return_value = mock_provider_ctx

    mock_graph = AsyncMock()
    completed_state = make_completed_state(request_text=test_content)
    mock_graph.ainvoke.return_value = completed_state
    mock_create_graph.return_value = mock_graph

    with patch("sys.argv", ["analyze_technical_request", "--file", str(test_file)]):
        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()

        with patch("sys.stdout", stdout_capture), patch("sys.stderr", stderr_capture):
            exit_code = await run_cli()

    assert exit_code == 0
    stdout_output = stdout_capture.getvalue()
    output_json = json.loads(stdout_output)
    assert output_json["request_text"] == test_content

    # Verify graph was called
    mock_graph.ainvoke.assert_awaited_once()


@pytest.mark.asyncio
@patch("app.scripts.analyze_technical_request.get_settings")
@patch("app.scripts.analyze_technical_request.create_llm_provider")
@patch("app.scripts.analyze_technical_request.create_technical_request_graph")
async def test_cli_file_input_not_found(mock_create_graph, mock_create_provider, mock_get_settings):
    non_existent_file = Path("/this/file/does/not/exist.txt")

    with patch("sys.argv", ["analyze_technical_request", "--file", str(non_existent_file)]):
        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()

        with patch("sys.stdout", stdout_capture), patch("sys.stderr", stderr_capture):
            exit_code = await run_cli()

    assert exit_code == 1
    stderr_output = stderr_capture.getvalue()
    stdout_output = stdout_capture.getvalue()

    # Verify stdout is empty
    assert stdout_output == ""

    # Verify stderr is valid JSON error
    error_json = json.loads(stderr_output)
    assert error_json["success"] is False
    assert error_json["error"]["code"] == "INPUT_FILE_ERROR"

    # Verify provider/graph were not called
    mock_create_provider.assert_not_called()
    mock_create_graph.assert_not_called()


@pytest.mark.asyncio
@patch("sys.argv", ["analyze_technical_request", "--text", "test"])
@patch("app.scripts.analyze_technical_request.get_settings")
@patch("app.scripts.analyze_technical_request.create_llm_provider")
async def test_cli_configuration_error(mock_create_provider, mock_get_settings):
    mock_settings = make_test_settings()
    mock_get_settings.return_value = mock_settings

    config_error = LLMConfigurationError("No API key")
    mock_provider_ctx = MagicMock()
    mock_provider_ctx.__aenter__.side_effect = config_error
    mock_provider_ctx.__aexit__.return_value = None
    mock_create_provider.return_value = mock_provider_ctx

    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()

    with patch("sys.stdout", stdout_capture), patch("sys.stderr", stderr_capture):
        exit_code = await run_cli()

    assert exit_code == 1
    stderr_output = stderr_capture.getvalue()
    error_json = json.loads(stderr_output)
    assert error_json["success"] is False
    assert error_json["error"]["code"] == "LLM_CONFIGURATION_ERROR"


@pytest.mark.asyncio
@patch("sys.argv", ["analyze_technical_request", "--text", "test"])
@patch("app.scripts.analyze_technical_request.get_settings")
@patch("app.scripts.analyze_technical_request.create_llm_provider")
@patch("app.scripts.analyze_technical_request.create_technical_request_graph")
async def test_cli_unexpected_error_propagation(
    mock_create_graph, mock_create_provider, mock_get_settings
):
    mock_settings = make_test_settings()
    mock_get_settings.return_value = mock_settings

    mock_provider = AsyncMock()
    mock_provider_ctx = MagicMock()
    mock_provider_ctx.__aenter__.return_value = mock_provider
    mock_provider_ctx.__aexit__.return_value = None
    mock_create_provider.return_value = mock_provider_ctx

    test_error = RuntimeError("unexpected error")
    mock_graph = AsyncMock()
    mock_graph.ainvoke.side_effect = test_error
    mock_create_graph.return_value = mock_graph

    with pytest.raises(RuntimeError) as exc_info:
        await run_cli()

    assert exc_info.value is test_error


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "args",
    [
        ["analyze_technical_request"],
        ["analyze_technical_request", "--text", "a", "--file", "b.txt"],
    ],
)
@patch("sys.argv")
async def test_cli_argparse_errors(mock_argv, args):
    mock_argv.__getitem__.side_effect = args.__getitem__
    mock_argv.__len__.return_value = len(args)

    with patch("sys.argv", args):
        with pytest.raises(SystemExit) as exc_info:
            await run_cli()

    assert exc_info.value.code == 2
