from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import httpx

from . import prompts
from .core import Program, restore_least_omittable

OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "qwen2.5-coder:7b-instruct-q4_K_M"
STRATEGY = "initial"
TEMPERATURE = 0.0
MODEL = DEFAULT_MODEL
CACHE_DIR = Path(__file__).resolve().parent.parent / "cache"
TIMEOUT_SECONDS = 120.0


class LLMError(Exception):
    pass


@dataclass(frozen=True)
class UsageStats:
    prompt_tokens: int
    completion_tokens: int
    total_s: float


@dataclass(frozen=True)
class Reply:
    data: dict
    stats: UsageStats
    cached: bool


def _cache_file_for(request_key: dict) -> Path:
    digest = hashlib.sha256(
        json.dumps(request_key, sort_keys=True).encode()).hexdigest()[:32]
    return CACHE_DIR / f"{digest}.json"


def _post_chat_request(payload: dict) -> dict:
    last_error: Exception | None = None
    for _ in range(2):
        try:
            response = httpx.post(f"{OLLAMA_URL}/api/chat", json=payload,
                                  timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as error:
            last_error = error
    raise LLMError(f"Ollama request failed: {last_error!r}")


def chat(
    messages: list[dict],
    schema: dict,
    model: str | None = None,
    temperature: float | None = None,
    seed: int = 0,
    use_cache: bool = True,
) -> Reply:
    model = model or MODEL
    temperature = TEMPERATURE if temperature is None else temperature
    request_key = {"model": model, "messages": messages, "schema": schema,
                   "temperature": temperature, "seed": seed}
    cache_file = _cache_file_for(request_key)
    if use_cache and cache_file.exists():
        cached_entry = json.loads(cache_file.read_text())
        return Reply(cached_entry["data"], UsageStats(**cached_entry["stats"]), cached=True)

    response_body = _post_chat_request({
        "model": model,
        "messages": messages,
        "stream": False,
        "format": schema,
        "options": {"temperature": temperature, "seed": seed},
    })
    try:
        parsed_reply = json.loads(response_body["message"]["content"])
    except (KeyError, json.JSONDecodeError) as error:
        raise LLMError(f"model did not return valid JSON: {response_body!r}") from error

    stats = UsageStats(
        prompt_tokens=response_body.get("prompt_eval_count", 0),
        completion_tokens=response_body.get("eval_count", 0),
        total_s=response_body.get("total_duration", 0) / 1e9,
    )
    if use_cache:
        CACHE_DIR.mkdir(exist_ok=True)
        cache_file.write_text(json.dumps(
            {"key": request_key, "data": parsed_reply, "stats": stats.__dict__}, indent=2))
    return Reply(parsed_reply, stats, cached=False)


@dataclass(frozen=True)
class RankingProposal:
    ranking: list[str]
    is_valid: bool
    attempts: int
    prompt_tokens: int
    completion_tokens: int
    seconds: float
    error: str = ""


def _validate_ranking(program: Program, ranking: object) -> tuple[list[str], str]:
    if not isinstance(ranking, list) or not all(isinstance(atom, str) for atom in ranking):
        return [], "ranking must be a list of strings"
    unknown_atoms = sorted({atom for atom in ranking if atom not in program.atoms})
    if unknown_atoms:
        return [], f"unknown atoms: {', '.join(unknown_atoms)}"
    unique_ranking = list(dict.fromkeys(ranking))
    if not unique_ranking:
        return [], "ranking is empty"
    missing_atoms = sorted(program.atoms - set(unique_ranking))
    return unique_ranking + missing_atoms, ""


def propose_ranking(program: Program, seed: int = 0, model: str | None = None,
                    strategy: str | None = None) -> RankingProposal:
    messages, schema = prompts.ranking_request(program, strategy or STRATEGY)
    prompt_tokens = completion_tokens = 0
    seconds = 0.0
    error = ""
    for attempt in (1, 2):
        try:
            reply = chat(messages, schema, model=model, seed=seed)
        except LLMError as llm_error:
            error = str(llm_error)
            continue
        prompt_tokens += reply.stats.prompt_tokens
        completion_tokens += reply.stats.completion_tokens
        seconds += reply.stats.total_s
        ranking, error = _validate_ranking(program, reply.data.get("ranking"))
        if not error:
            return RankingProposal(ranking, True, attempt, prompt_tokens,
                                   completion_tokens, seconds)
        messages = messages + [
            {"role": "assistant", "content": json.dumps(reply.data)},
            {"role": "user", "content": f"Invalid: {error}. Use only the listed "
                                        "atoms, each once. Answer again."}]
    return RankingProposal([], False, 2, prompt_tokens, completion_tokens, seconds, error)


def llm_ranking(program: Program, seed: int = 0) -> list[str]:
    return propose_ranking(program, seed).ranking


def llm_omission(program: Program, budget: int, seed: int = 0) -> frozenset[str]:
    return frozenset(llm_ranking(program, seed)[:max(0, budget)])


def _validate_restore_choice(omitted: frozenset[str],
                             atoms_to_restore: object) -> tuple[list[str], str]:
    if (not isinstance(atoms_to_restore, list)
            or not all(isinstance(atom, str) for atom in atoms_to_restore)):
        return [], "restore must be a list of strings"
    not_omitted_atoms = sorted({atom for atom in atoms_to_restore if atom not in omitted})
    if not_omitted_atoms:
        return [], f"not omitted atoms: {', '.join(not_omitted_atoms)}"
    unique_choice = list(dict.fromkeys(atoms_to_restore))
    if not unique_choice:
        return [], "restore is empty"
    return unique_choice, ""


class LLMRestorePolicy:

    def __init__(object, seed: int = 0, model: str | None = None,
                 strategy: str | None = None):
        object.seed = seed
        object.model = model
        object.strategy = strategy
        object.decisions = 0
        object.fallbacks = 0
        object.prompt_tokens = 0
        object.completion_tokens = 0
        object.seconds = 0.0

    def __call__(object, program: Program, omitted: frozenset[str],
                 spurious_answer_sets: list[frozenset[str]],
                 ranking: list[str]) -> list[str]:
        object.decisions += 1
        messages, schema = prompts.restore_request(
            program, omitted, spurious_answer_sets, object.strategy or STRATEGY)
        for _ in (1, 2):
            try:
                reply = chat(messages, schema, model=object.model, seed=object.seed)
            except LLMError:
                continue
            object.prompt_tokens += reply.stats.prompt_tokens
            object.completion_tokens += reply.stats.completion_tokens
            object.seconds += reply.stats.total_s
            atoms_to_restore, error = _validate_restore_choice(
                omitted, reply.data.get("restore"))
            if not error:
                return atoms_to_restore
            messages = messages + [
                {"role": "assistant", "content": json.dumps(reply.data)},
                {"role": "user", "content": f"Invalid: {error}. Choose only from the "
                                            "omitted atoms. Answer again."}]
        object.fallbacks += 1
        return restore_least_omittable(program, omitted, spurious_answer_sets, ranking)
