"""Natural-language hospital delivery order parser for BEMO.

Converts free-text hospital requests into validated DeliveryTask dicts using
one of three backends:
1. Gemini REST API (when GEMINI_API_KEY is set)
2. Local Ollama REST API (when reachable at OLLAMA_URL)
3. Deterministic offline regex/keyword parser (always available, zero network)
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

from .hospital_nav_core import PLACES
from .restricted_zones import access_denial, zone_for_place
from .task_queue import DeliveryTask

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
DEFAULT_OLLAMA_MODEL = "qwen2.5:3b"
GEMINI_TIMEOUT_S = 10.0
OLLAMA_TIMEOUT_S = 3.0

VALID_PLACES = tuple(PLACES.keys())

# Canonical aliases mapped to keys in hospital_nav_core.PLACES.
PLACE_ALIASES = {
    "dock": "Dock",
    "charging dock": "Dock",
    "charging station": "Dock",
    "base": "Dock",
    "charger": "Dock",
    "pharmacy": "Pharmacy",
    "pharm": "Pharmacy",
    "dispensary": "Pharmacy",
    "laboratory": "Laboratory",
    "lab": "Laboratory",
    "labs": "Laboratory",
    "pathology": "Laboratory",
    "emergency": "Emergency",
    "emergency room": "Emergency",
    "emergency department": "Emergency",
    "er": "Emergency",
    "a&e": "Emergency",
    "casualty": "Emergency",
    "triage": "Emergency",
    "icu": "ICU",
    "intensive care": "ICU",
    "intensive care unit": "ICU",
    "ward": "Ward",
    "patient ward": "Ward",
    "general ward": "Ward",
    "reception": "Reception",
    "front desk": "Reception",
    "lobby": "Reception",
    "operating theatre": "Operating_Theatre",
    "operating_theatre": "Operating_Theatre",
    "operating theater": "Operating_Theatre",
    "operating_theater": "Operating_Theatre",
    "operating room": "Operating_Theatre",
    "surgery": "Operating_Theatre",
    "theatre": "Operating_Theatre",
    "theater": "Operating_Theatre",
    "ot": "Operating_Theatre",
}

# Longer aliases first so multi-word names match before shorter substrings.
_SORTED_ALIASES = sorted(PLACE_ALIASES.keys(), key=len, reverse=True)
_PLACE_PATTERN = re.compile(
    r"(?<!\w)(" + "|".join(re.escape(alias) for alias in _SORTED_ALIASES) + r")(?!\w)",
    re.IGNORECASE,
)

_PICKUP_PREP_RE = re.compile(
    r"(?:\b(?:pick\s*up|pickup|collect|fetch|get|grab)\s+(?:from|at)\s+(?:the\s+)?|"
    r"\bfrom\s+(?:the\s+)?)$",
    re.IGNORECASE,
)
_DEST_PREP_RE = re.compile(
    r"(?:\b(?:deliver|send|bring|take|drop\s*off|dropoff|transport|move|dispatch)\s+"
    r"(?:(?:it|them)\s+)?(?:to|into|at)\s+(?:the\s+)?|"
    r"\b(?:to|into|for)\s+(?:the\s+)?|"
    r"(?:->|=>)\s*(?:the\s+)?)$",
    re.IGNORECASE,
)
_LOCATION_PREP_RE = re.compile(
    r"(?:\b(?:to|from|at|in|into|for)\s+(?:the\s+)?|(?:->|=>)\s*(?:the\s+)?)$",
    re.IGNORECASE,
)
_EMERGENCY_MODIFIER_AFTER_RE = re.compile(
    r"^\s*(?::|-|\b(?:delivery|order|request|dispatch|transport|transfer|"
    r"meds|medication|blood|kit|supplies|supply|item|drop|run|priority|stat)\b)",
    re.IGNORECASE,
)

_SPOKEN_DIGITS = {
    "1": 1,
    "one": 1,
    "2": 2,
    "two": 2,
    "3": 3,
    "three": 3,
    "4": 4,
    "four": 4,
    "5": 5,
    "five": 5,
}
_PRIORITY_EXPLICIT_RE = re.compile(
    r"\b(?:priority(?:\s+level)?|prio|p)\s*[:=#]?\s*(1|2|3|4|5|one|two|three|four|five)\b",
    re.IGNORECASE,
)
_AUTH_EXPLICIT_RE = re.compile(
    r"\b(?:(?:authorization|authorisation|auth|clearance)(?:\s+(?:level|tier))?|level|tier)"
    r"\s*[:=#]?\s*(1|2|3|one|two|three)"
    r"(?:\s+(?:authorization|authorisation|auth|clearance))?\b",
    re.IGNORECASE,
)
_DOTTED_ACRONYM_RE = re.compile(
    r"\b(?:I\.C\.U\.|E\.R\.|O\.T\.)",
    re.IGNORECASE,
)
_URGENT_5_RE = re.compile(
    r"\b(?:urgent|stat|emergency|critical|code\s*blue|life[\s-]*threatening|immediately)\b",
    re.IGNORECASE,
)
_URGENT_4_RE = re.compile(
    r"\b(?:high\s+priority|asap|priority|rush|soon|fast|quick|quickly)\b",
    re.IGNORECASE,
)
_LOW_2_RE = re.compile(
    r"\b(?:low\s+priority|routine|whenever|non[\s-]*urgent|standard\s+routine)\b",
    re.IGNORECASE,
)
_LOW_1_RE = re.compile(
    r"\b(?:lowest\s+priority|backlog|deferred)\b",
    re.IGNORECASE,
)
_AUTH_HINT_RE = re.compile(
    r"\b(?:authorized|authorised|cleared|clearance|approved|override|"
    r"emergency|stat|critical|code\s*blue|surgeon|surgical\s+clearance)\b",
    re.IGNORECASE,
)

_LEADING_MARKER_RE = re.compile(r"^\s*(?:\d+\s*[.)]|[-*•])\s*")
_LEADING_VERB_RE = re.compile(
    r"^(?:(?:hey|hi|hello|ok|okay|um|uh|please|bemo|beemo|bmo|be\s+mo|robot|"
    r"can\s+you|could\s+you|would\s+you|will\s+you|"
    r"i\s+need\s+you\s+to|i\s+want\s+you\s+to|i\s+need\s+to|we\s+need\s+to|"
    r"need\s+to|needs\s+to|go\s+ahead\s+and|"
    r"deliver|delivery|take|send|bring|move|transport|dispatch|carry|"
    r"pick\s*up|pickup|collect|fetch|get|grab|drop\s*off|dropoff|order|"
    r"and|then|also|with|of|some|a|an|the)\b[\s:,-]*)+",
    re.IGNORECASE,
)
_TRAILING_NOISE_RE = re.compile(
    r"(?:[\s:,-]*\b(?:please|thanks|thank\s+you|and|then|also|to|from|at|for|with|in|into|of|the|a|an)\b)+$",
    re.IGNORECASE,
)


def _normalize_transcript(text: str) -> str:
    """Normalize speech-to-text quirks (dotted acronyms, extra spaces) while keeping line breaks."""
    normalized = _DOTTED_ACRONYM_RE.sub(lambda m: m.group(0).replace(".", ""), text)
    normalized = re.sub(r"[ \t]+", " ", normalized)
    return normalized.strip()


def _parse_digit_token(token: str) -> int:
    return _SPOKEN_DIGITS[token.strip().lower()]


def _clean_key(name: str) -> str:
    return re.sub(r"[\s\-]+", " ", str(name).strip().lower())


def resolve_place(name: object) -> str | None:
    """Resolve a place name or alias to a canonical key in PLACES, or None."""
    if not isinstance(name, str) or not name.strip():
        return None
    raw = name.strip()
    if raw in PLACES:
        return raw
    cleaned = _clean_key(raw)
    if cleaned in PLACE_ALIASES:
        return PLACE_ALIASES[cleaned]
    underscored = cleaned.replace(" ", "_")
    if underscored in PLACE_ALIASES:
        return PLACE_ALIASES[underscored]
    for place in VALID_PLACES:
        if place.lower() == underscored:
            return place
    if raw == "OR":
        return "Operating_Theatre"
    return None


def _clamp_int(value: object, low: int, high: int, default: int) -> int:
    if value is None or isinstance(value, bool):
        return default
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, parsed))


def _make_id_generator(next_id_fn):
    counter = [0]

    def _next_id() -> str:
        if next_id_fn is not None:
            task_id = str(next_id_fn()).strip()
            if task_id:
                return task_id
        counter[0] += 1
        return f"order-{counter[0]}"

    return _next_id


def _build_llm_prompt(text: str) -> str:
    places_str = ", ".join(VALID_PLACES)
    return (
        "You are a hospital delivery robot order parser.\n"
        f"Valid hospital locations: {places_str}.\n"
        "Convert the user's request into a JSON object with a single key \"tasks\" "
        "containing a list of delivery task objects.\n"
        "Each task object must have:\n"
        "- pickup: string (one of the valid locations, or \"\" if no pickup is stated)\n"
        "- destination: string (must be one of the valid locations)\n"
        "- priority: integer 1..5 (5=urgent/stat/emergency/critical, 4=high/asap, 3=normal, 2=routine/low, 1=lowest)\n"
        "- authorization: integer 1..3 (1=standard, 2=ICU authorized/emergency, 3=Operating_Theatre authorized/emergency; "
        "use 1 unless authorization, clearance, or emergency is stated)\n"
        "- payload: short description of the item (default \"medical item\")\n"
        "Return ONLY valid JSON with no markdown fences or explanation.\n"
        f"Order: {text}"
    )


def _strip_json_fences(raw_text: str) -> str:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _extract_raw_tasks(json_text: str) -> list[dict]:
    parsed = json.loads(_strip_json_fences(json_text))
    if isinstance(parsed, dict):
        tasks = parsed.get("tasks")
        if isinstance(tasks, list):
            return tasks
        if "destination" in parsed:
            return [parsed]
        raise ValueError("LLM JSON missing 'tasks' list")
    if isinstance(parsed, list):
        return parsed
    raise ValueError("LLM JSON must be an object or list")


def _call_gemini(text: str, api_key: str) -> list[dict]:
    model = os.environ.get("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )
    body = {
        "contents": [{"parts": [{"text": _build_llm_prompt(text)}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.1,
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=GEMINI_TIMEOUT_S) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    candidates = payload.get("candidates") or []
    if not candidates:
        raise ValueError("Gemini response contained no candidates")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    if not parts or "text" not in parts[0]:
        raise ValueError("Gemini response contained no text part")
    return _extract_raw_tasks(parts[0]["text"])


def _call_ollama(text: str) -> list[dict]:
    url = os.environ.get("OLLAMA_URL", DEFAULT_OLLAMA_URL).strip() or DEFAULT_OLLAMA_URL
    model = os.environ.get("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL).strip() or DEFAULT_OLLAMA_MODEL
    body = {
        "model": model,
        "prompt": _build_llm_prompt(text),
        "format": "json",
        "stream": False,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=OLLAMA_TIMEOUT_S) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if "response" not in payload or not isinstance(payload["response"], str):
        raise ValueError("Ollama response missing 'response' string")
    return _extract_raw_tasks(payload["response"])


def _find_place_mentions(clause: str) -> list[tuple[int, int, str]]:
    raw_matches = list(_PLACE_PATTERN.finditer(clause))
    other_place_exists = any(
        _clean_key(m.group(1)) != "emergency" for m in raw_matches
    )
    mentions: list[tuple[int, int, str]] = []
    for match in raw_matches:
        token = match.group(1)
        canonical = PLACE_ALIASES[_clean_key(token)]
        start, end = match.span()
        if _clean_key(token) == "emergency":
            before = clause[:start]
            after = clause[end:]
            if not _LOCATION_PREP_RE.search(before) and (
                other_place_exists or _EMERGENCY_MODIFIER_AFTER_RE.search(after)
            ):
                continue
        mentions.append((start, end, canonical))
    return mentions


def _is_pickup_only(clause: str) -> bool:
    mentions = _find_place_mentions(clause)
    if len(mentions) != 1:
        return False
    return bool(_PICKUP_PREP_RE.search(clause[:mentions[0][0]]))


def _split_clauses(text: str) -> list[str]:
    primary = [
        part.strip()
        for part in re.split(r"[\n;]+|(?<=[A-Za-z])\.\s+(?=[A-Z0-9])", text)
        if part.strip()
    ]
    clauses: list[str] = []
    for chunk in primary:
        cleaned = _LEADING_MARKER_RE.sub("", chunk).strip()
        if not cleaned:
            continue
        subparts = re.split(
            r"\s*,\s*(?:and\s+)?(?:then\s+)?|\s+\band\s+then\b\s+|\s+\bthen\b\s+|\s+\band\b\s+",
            cleaned,
            flags=re.IGNORECASE,
        )
        if (
            len(subparts) > 1
            and all(_find_place_mentions(p) and not _is_pickup_only(p) for p in subparts)
        ):
            clauses.extend(p.strip() for p in subparts if p.strip())
        else:
            clauses.append(cleaned)
    return clauses


def _infer_priority(clause: str, mentions: list[tuple[int, int, str]]) -> int:
    explicit = _PRIORITY_EXPLICIT_RE.search(clause)
    if explicit:
        return _parse_digit_token(explicit.group(1))

    # Mask out "emergency" when it is only naming the Emergency room.
    masked = clause
    for start, end, canonical in reversed(mentions):
        if canonical == "Emergency":
            masked = masked[:start] + " " * (end - start) + masked[end:]

    if _URGENT_5_RE.search(masked):
        return 5
    if _URGENT_4_RE.search(masked):
        return 4
    if _LOW_1_RE.search(masked):
        return 1
    if _LOW_2_RE.search(masked):
        return 2
    return 3


def _infer_authorization(
    clause: str,
    pickup: str,
    destination: str,
    mentions: list[tuple[int, int, str]],
) -> int:
    # Mask explicit priority phrases first so "priority level two" is not misread as auth 2.
    auth_text = _PRIORITY_EXPLICIT_RE.sub(lambda m: " " * len(m.group(0)), clause)
    explicit = _AUTH_EXPLICIT_RE.search(auth_text)
    if explicit:
        return _parse_digit_token(explicit.group(1))

    masked = clause
    for start, end, canonical in reversed(mentions):
        if canonical == "Emergency":
            masked = masked[:start] + " " * (end - start) + masked[end:]

    required = 1
    for place in (pickup, destination):
        zone = zone_for_place(place)
        if zone is not None:
            required = max(required, zone.required_authorization)

    if required > 1 and _AUTH_HINT_RE.search(masked):
        return min(3, required)
    return 1


def _extract_payload(clause: str, mentions: list[tuple[int, int, str]]) -> str:
    working = clause
    for start, end, _ in reversed(mentions):
        before = working[:start]
        prep = _PICKUP_PREP_RE.search(before) or _DEST_PREP_RE.search(before) or _LOCATION_PREP_RE.search(before)
        cut_start = prep.start() if prep else start
        working = working[:cut_start] + " " + working[end:]

    for pattern in (
        _PRIORITY_EXPLICIT_RE,
        _AUTH_EXPLICIT_RE,
        _URGENT_5_RE,
        _URGENT_4_RE,
        _LOW_2_RE,
        _LOW_1_RE,
        _AUTH_HINT_RE,
    ):
        working = pattern.sub(" ", working)

    working = re.sub(r"(?:->|=>)", " ", working)
    working = re.sub(r"[,:;()]+", " ", working)
    working = re.sub(r"\s+", " ", working).strip(" .,-")
    working = _LEADING_VERB_RE.sub("", working)
    working = _TRAILING_NOISE_RE.sub("", working)
    working = re.sub(r"\s+", " ", working).strip(" .,-")
    if not working or len(working) > 80:
        return "medical item"
    return working


def _parse_clause_offline(clause: str) -> dict:
    mentions = _find_place_mentions(clause)
    if not mentions:
        raise ValueError(f"Could not identify a valid hospital destination in: {clause!r}")

    pickup = ""
    destination = ""

    if len(mentions) == 1:
        start, _, place = mentions[0]
        if _PICKUP_PREP_RE.search(clause[:start]):
            raise ValueError(f"Pickup '{place}' found without a destination in: {clause!r}")
        destination = place
    else:
        for start, _, place in mentions:
            before = clause[:start]
            if _PICKUP_PREP_RE.search(before) and not pickup:
                pickup = place
            elif _DEST_PREP_RE.search(before):
                destination = place
        if not destination:
            destination = mentions[-1][2]
        if not pickup and len(mentions) >= 2 and mentions[0][2] != destination:
            pickup = mentions[0][2]
        if pickup == destination:
            pickup = ""

    priority = _infer_priority(clause, mentions)
    authorization = _infer_authorization(clause, pickup, destination, mentions)
    payload = _extract_payload(clause, mentions)

    return {
        "pickup": pickup,
        "destination": destination,
        "priority": priority,
        "authorization": authorization,
        "payload": payload,
    }


def _parse_offline(text: str) -> list[dict]:
    clauses = _split_clauses(text)
    if not clauses:
        raise ValueError("Order text must not be empty.")
    return [_parse_clause_offline(clause) for clause in clauses]


def _validate_and_normalize(raw_tasks: list[dict], next_id_fn) -> tuple[list[dict], list[str]]:
    if not raw_tasks:
        raise ValueError("No delivery tasks found in order.")

    next_id = _make_id_generator(next_id_fn)
    normalized: list[dict] = []
    warnings: list[str] = []

    for item in raw_tasks:
        if not isinstance(item, dict):
            raise ValueError("Each task must be a JSON object.")

        raw_dest = item.get("destination")
        destination = resolve_place(raw_dest)
        if destination is None:
            raise ValueError(f"Unknown destination: {raw_dest!r}")

        raw_pickup = item.get("pickup", "")
        if raw_pickup is None or (isinstance(raw_pickup, str) and not raw_pickup.strip()):
            pickup = ""
        else:
            pickup = resolve_place(raw_pickup)
            if pickup is None:
                raise ValueError(f"Unknown pickup location: {raw_pickup!r}")
            if pickup == destination:
                pickup = ""

        priority = _clamp_int(item.get("priority", 3), 1, 5, 3)
        authorization = _clamp_int(item.get("authorization", 1), 1, 3, 1)
        payload = str(item.get("payload", "") or "").strip() or "medical item"

        task_dict = {
            "id": next_id(),
            "pickup": pickup,
            "destination": destination,
            "priority": priority,
            "authorization": authorization,
            "payload": payload,
        }
        # Validate against DeliveryTask contract before accepting.
        DeliveryTask.from_dict(task_dict)
        normalized.append(task_dict)

        for place in (pickup, destination):
            if place:
                denial = access_denial(place, authorization)
                if denial:
                    warnings.append(denial)

    return normalized, warnings


def parse_order(text: str, next_id_fn=None, backend: str = "auto") -> dict:
    """Parse a natural-language hospital order into validated task dictionaries."""
    if not isinstance(text, str) or not text.strip():
        return {
            "ok": False,
            "tasks": [],
            "backend": backend,
            "note": "",
            "error": "Order text must not be empty.",
        }

    mode = str(backend or "auto").strip().lower()
    if mode not in ("auto", "gemini", "ollama", "offline"):
        return {
            "ok": False,
            "tasks": [],
            "backend": mode,
            "note": "",
            "error": f"Unknown backend: {backend!r}",
        }

    notes: list[str] = []
    clean_text = _normalize_transcript(text)

    if mode in ("auto", "gemini"):
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if api_key:
            try:
                raw_tasks = _call_gemini(clean_text, api_key)
                tasks, warnings = _validate_and_normalize(raw_tasks, next_id_fn)
                note = "; ".join(warnings) if warnings else "Parsed with Gemini."
                return {"ok": True, "tasks": tasks, "backend": "gemini", "note": note, "error": None}
            except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
                if mode == "gemini":
                    return {
                        "ok": False,
                        "tasks": [],
                        "backend": "gemini",
                        "note": "",
                        "error": f"Gemini backend failed: {exc}",
                    }
                notes.append(f"Gemini unavailable ({exc})")
        elif mode == "gemini":
            return {
                "ok": False,
                "tasks": [],
                "backend": "gemini",
                "note": "",
                "error": "GEMINI_API_KEY is not set.",
            }

    if mode in ("auto", "ollama"):
        try:
            raw_tasks = _call_ollama(clean_text)
            tasks, warnings = _validate_and_normalize(raw_tasks, next_id_fn)
            all_notes = notes + (warnings if warnings else ["Parsed with Ollama."])
            return {"ok": True, "tasks": tasks, "backend": "ollama", "note": "; ".join(all_notes), "error": None}
        except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            if mode == "ollama":
                return {
                    "ok": False,
                    "tasks": [],
                    "backend": "ollama",
                    "note": "",
                    "error": f"Ollama backend failed: {exc}",
                }
            notes.append(f"Ollama unavailable ({exc})")

    try:
        raw_tasks = _parse_offline(clean_text)
        tasks, warnings = _validate_and_normalize(raw_tasks, next_id_fn)
        all_notes = notes + (warnings if warnings else ["Parsed with offline rules."])
        return {
            "ok": True,
            "tasks": tasks,
            "backend": "offline",
            "note": "; ".join(all_notes),
            "error": None,
        }
    except ValueError as exc:
        return {
            "ok": False,
            "tasks": [],
            "backend": "offline",
            "note": "; ".join(notes),
            "error": str(exc),
        }
