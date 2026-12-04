"""Token stream for the compliance chat channel.

The graph nodes, tools, and prompts stay as they are. When no chat turn is
active, generation is still ``deps.generate_answer``. A chat turn sets a
control on this thread so the same generate node can yield tokens and stop
when the staff member aborts.

This is not LangGraph ``interrupt()``. That API pauses a graph for human
approval. Abort here stops the token iterator so later tokens are not produced.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterator
from contextvars import ContextVar
from typing import Any

from .memory.phi import phi_scan


class GenerationAborted(Exception):
    """The staff member stopped this reply. The partial text stays."""


class StreamControl:
    def __init__(self, abort: threading.Event, on_token: Callable[[str], None]) -> None:
        self.abort = abort
        self.on_token = on_token
        self.parts: list[str] = []

    def collect(self, question: str, context: list[dict[str, Any]]) -> str:
        for token in iterate_model_tokens(question, context, self.abort):
            if self.abort.is_set():
                raise GenerationAborted()
            if not token:
                continue
            candidate = "".join(self.parts) + token
            if phi_scan(candidate).hit:
                break
            self.parts.append(token)
            self.on_token(token)
        if self.abort.is_set():
            raise GenerationAborted()
        return "".join(self.parts)


_control: ContextVar[StreamControl | None] = ContextVar("compliance_chat_stream", default=None)


def push_control(control: StreamControl):
    return _control.set(control)


def pop_control(token) -> None:
    _control.reset(token)


def answer_text(deps: Any, question: str, context: list[dict[str, Any]]) -> str:
    """One generation. The chat control streams it; every other caller does not."""
    control = _control.get()
    if control is None:
        return deps.generate_answer(question, context)
    return control.collect(question, context)


def iterate_model_tokens(
    question: str,
    context: list[dict[str, Any]],
    abort: threading.Event,
) -> Iterator[str]:
    """Stream the same prompt the knowledge agent already sends. Stop if aborted."""
    from data.pipelines.rag import (
        assert_distinct_models,
        build_prompt,
        generation_model,
        get_llm_client,
    )

    assert_distinct_models()
    client = get_llm_client()
    stream = client.chat.completions.create(
        model=generation_model(),
        messages=build_prompt(question, context),
        temperature=0,
        max_tokens=500,
        stream=True,
    )
    try:
        for chunk in stream:
            if abort.is_set():
                return
            text = _delta_text(chunk)
            if text:
                yield text
    finally:
        close = getattr(stream, "close", None)
        if callable(close):
            close()


def _delta_text(chunk: Any) -> str:
    choices = chunk.get("choices") if isinstance(chunk, dict) else getattr(chunk, "choices", None)
    if not choices:
        return ""
    choice = choices[0]
    delta = choice.get("delta") if isinstance(choice, dict) else getattr(choice, "delta", None)
    if delta is None:
        return ""
    content = delta.get("content") if isinstance(delta, dict) else getattr(delta, "content", None)
    return content or ""
