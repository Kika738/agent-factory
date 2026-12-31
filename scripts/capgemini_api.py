"""Client minimal de l'API Capgemini compatible OpenAI (chat completions)."""

import json
import random
import time
import urllib.error
import urllib.request
from email.utils import parsedate_to_datetime

API_URL = "https://openai.generative-eu.engine.capgemini.com/v1/chat/completions"
MAX_RESPONSE_BYTES = 1_000_000
MAX_RETRY_DELAY = 60
MAX_ATTEMPTS = 4


class ApiError(Exception):
    pass


class TruncatedResponse(ApiError):
    """The model hit max_tokens: the request itself succeeded, so callers may keep using the API."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ApiError("Redirection API refusée.")


def retry_after_seconds(header: str | None) -> float | None:
    if not header:
        return None
    header = header.strip()
    if header.isascii() and header.isdigit():
        return float(header)
    try:
        date = parsedate_to_datetime(header)
        return max(0, date.timestamp() - time.time()) if date.tzinfo is not None else None
    except (ValueError, OverflowError, OSError):
        return None


def parse_json_content(content: str) -> object:
    text = content.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3 and lines[-1].strip() == "```":
            text = "\n".join(lines[1:-1]).strip()
    try:
        return json.loads(text)
    except ValueError:
        start = text.find("{")
        if start == -1:
            raise
        obj, end = json.JSONDecoder().raw_decode(text, start)
        trailing = text[end:].strip()
        if trailing and trailing != "```":
            raise ValueError("Contenu inattendu après le JSON.")
        return obj


def chat_completion(
    model: str,
    api_key: str,
    messages: list[dict[str, str]],
    label: str,
    max_tokens: int | None = None,
    temperature: float | None = None,
) -> str:
    """Return the assistant message content; ``label`` names the caller in error messages."""
    payload: dict = {"model": model, "messages": messages}
    if max_tokens is not None:
        payload["max_tokens"] = max_tokens
    if temperature is not None:
        payload["temperature"] = temperature
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    raw = None
    for attempt in range(MAX_ATTEMPTS):
        try:
            with urllib.request.build_opener(NoRedirect()).open(request, timeout=120) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
            break
        except urllib.error.HTTPError as error:
            if error.code in (429, 503):
                delay = retry_after_seconds(error.headers.get("Retry-After") if error.headers else None)
                if delay is not None and delay > MAX_RETRY_DELAY:
                    raise ApiError(
                        f"API indisponible pour {label} : HTTP {error.code}. "
                        f"Le délai demandé dépasse {MAX_RETRY_DELAY} s ; relancez plus tard."
                    ) from error
                if attempt < MAX_ATTEMPTS - 1:
                    time.sleep(max(delay, 1) if delay is not None else random.uniform(0.75, 1) * 15 * 2**attempt)
                    continue
            raise ApiError(f"API indisponible pour {label} : HTTP {error.code}.") from error
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise ApiError(f"Impossible de contacter l'API pour {label}.") from error
    assert raw is not None
    if len(raw) > MAX_RESPONSE_BYTES:
        raise ApiError(f"Réponse trop volumineuse pour {label}.")
    try:
        choice = json.loads(raw)["choices"][0]
        truncated = choice.get("finish_reason") == "length"
        content = choice["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError, AttributeError) as error:
        raise ApiError(f"Réponse API invalide pour {label}.") from error
    if truncated:
        raise TruncatedResponse(f"Réponse tronquée pour {label}.")
    if not isinstance(content, str):
        raise ApiError(f"Réponse API invalide pour {label}.")
    return content
