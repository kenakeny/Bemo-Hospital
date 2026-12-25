import json
import os
import urllib.error
from unittest import mock

from robot_workshop import llm_dispatcher
from robot_workshop.llm_dispatcher import parse_order, resolve_place
from robot_workshop.restricted_zones import access_denial
from robot_workshop.task_queue import DeliveryTask


class _FakeResponse:
    def __init__(self, payload: dict):
        self._body = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def _counter_id():
    n = [0]

    def _next():
        n[0] += 1
        return f"T{n[0]}"

    return _next


def test_offline_single_order_with_pickup_and_payload():
    res = parse_order(
        "Deliver antibiotics from Pharmacy to Ward",
        next_id_fn=_counter_id(),
        backend="offline",
    )
    assert res["ok"] is True
    assert res["backend"] == "offline"
    assert res["error"] is None
    assert len(res["tasks"]) == 1
    task = res["tasks"][0]
    assert task == {
        "id": "T1",
        "pickup": "Pharmacy",
        "destination": "Ward",
        "priority": 3,
        "authorization": 1,
        "payload": "antibiotics",
    }
    parsed = DeliveryTask.from_dict(task)
    assert parsed.stage == "pickup"
    assert parsed.target == "Pharmacy"


def test_offline_destination_only_and_aliases():
    cases = [
        ("Send bandages to lab", "Laboratory"),
        ("Bring gauze to ER", "Emergency"),
        ("Drop off forms at reception", "Reception"),
        ("Take instruments to operating theatre", "Operating_Theatre"),
        ("Send kit to surgery", "Operating_Theatre"),
        ("Deliver tray to OT", "Operating_Theatre"),
        ("Return to dock", "Dock"),
    ]
    for text, expected_dest in cases:
        res = parse_order(text, backend="offline")
        assert res["ok"] is True, f"Failed for {text!r}: {res}"
        assert res["tasks"][0]["destination"] == expected_dest
        assert res["tasks"][0]["pickup"] == ""


def test_offline_multi_order_and_compound_payload():
    res = parse_order(
        "1. Deliver antibiotics and saline from Pharmacy to Ward\n"
        "2. Urgent blood sample from lab to ER; bring forms to reception",
        next_id_fn=_counter_id(),
        backend="offline",
    )
    assert res["ok"] is True
    assert len(res["tasks"]) == 3
    assert [t["id"] for t in res["tasks"]] == ["T1", "T2", "T3"]
    assert res["tasks"][0]["pickup"] == "Pharmacy"
    assert res["tasks"][0]["destination"] == "Ward"
    assert "antibiotics" in res["tasks"][0]["payload"]
    assert "saline" in res["tasks"][0]["payload"]
    assert res["tasks"][1]["pickup"] == "Laboratory"
    assert res["tasks"][1]["destination"] == "Emergency"
    assert res["tasks"][1]["priority"] == 5
    assert res["tasks"][2]["destination"] == "Reception"


def test_offline_urgency_and_emergency_disambiguation():
    urgent = parse_order("STAT epinephrine from pharmacy to ward", backend="offline")
    assert urgent["ok"] is True
    assert urgent["tasks"][0]["priority"] == 5

    critical = parse_order("Critical delivery of plasma to Emergency", backend="offline")
    assert critical["ok"] is True
    assert critical["tasks"][0]["destination"] == "Emergency"
    assert critical["tasks"][0]["priority"] == 5

    # "Emergency" as a destination without urgency keywords should remain normal priority.
    normal_er = parse_order("Deliver bandages from pharmacy to emergency", backend="offline")
    assert normal_er["ok"] is True
    assert normal_er["tasks"][0]["destination"] == "Emergency"
    assert normal_er["tasks"][0]["priority"] == 3

    # "Emergency delivery ... to Ward" uses emergency as urgency, not destination.
    em_mod = parse_order("Emergency delivery of oxygen to Ward", backend="offline")
    assert em_mod["ok"] is True
    assert em_mod["tasks"][0]["destination"] == "Ward"
    assert em_mod["tasks"][0]["pickup"] == ""
    assert em_mod["tasks"][0]["priority"] == 5

    routine = parse_order("Routine linens to Ward", backend="offline")
    assert routine["ok"] is True
    assert routine["tasks"][0]["priority"] == 2


def test_offline_restricted_zone_authorization():
    # Without clearance/emergency hint, ICU gets auth 1 and note warns about access denial.
    unauth_icu = parse_order("Deliver blood sample from lab to ICU", backend="offline")
    assert unauth_icu["ok"] is True
    assert unauth_icu["tasks"][0]["destination"] == "ICU"
    assert unauth_icu["tasks"][0]["authorization"] == 1
    assert access_denial("ICU", unauth_icu["tasks"][0]["authorization"]) is not None
    assert "ICU requires authorization 2" in unauth_icu["note"]

    # With authorized/emergency hint, ICU gets auth 2.
    auth_icu = parse_order("Authorized delivery of blood from lab to ICU", backend="offline")
    assert auth_icu["ok"] is True
    assert auth_icu["tasks"][0]["authorization"] == 2
    assert access_denial("ICU", auth_icu["tasks"][0]["authorization"]) is None

    emerg_icu = parse_order("Emergency epinephrine from pharmacy to ICU", backend="offline")
    assert emerg_icu["ok"] is True
    assert emerg_icu["tasks"][0]["authorization"] == 2
    assert emerg_icu["tasks"][0]["priority"] == 5

    # Operating Theatre requires auth 3 when authorized or explicitly set.
    auth_ot = parse_order("Cleared surgical kit from pharmacy to OT", backend="offline")
    assert auth_ot["ok"] is True
    assert auth_ot["tasks"][0]["destination"] == "Operating_Theatre"
    assert auth_ot["tasks"][0]["authorization"] == 3
    assert access_denial("Operating_Theatre", auth_ot["tasks"][0]["authorization"]) is None

    explicit_auth = parse_order("Deliver scalpel to Operating Theatre auth 3", backend="offline")
    assert explicit_auth["ok"] is True
    assert explicit_auth["tasks"][0]["authorization"] == 3


def test_invalid_inputs_rejected_cleanly():
    empty = parse_order("   ", backend="offline")
    assert empty["ok"] is False
    assert empty["tasks"] == []
    assert empty["error"]

    unknown = parse_order("Deliver coffee to Cafeteria", backend="offline")
    assert unknown["ok"] is False
    assert unknown["tasks"] == []
    assert unknown["error"]

    pickup_only = parse_order("Pick up meds from Pharmacy", backend="offline")
    assert pickup_only["ok"] is False
    assert pickup_only["tasks"] == []

    bad_backend = parse_order("Deliver meds to Ward", backend="unknown_engine")
    assert bad_backend["ok"] is False
    assert "Unknown backend" in bad_backend["error"]

    assert resolve_place("Cafeteria") is None


def test_mocked_gemini_structured_json_response():
    gemini_reply = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps({
                                "tasks": [
                                    {
                                        "pickup": "pharmacy",
                                        "destination": "icu",
                                        "priority": 5,
                                        "authorization": 2,
                                        "payload": "epinephrine",
                                    }
                                ]
                            })
                        }
                    ]
                }
            }
        ]
    }
    with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-key"}, clear=False):
        with mock.patch.object(
            llm_dispatcher.urllib.request,
            "urlopen",
            return_value=_FakeResponse(gemini_reply),
        ) as mocked_open:
            res = parse_order("Urgent epinephrine from pharmacy to ICU", next_id_fn=_counter_id(), backend="auto")

    assert mocked_open.call_count == 1
    assert res["ok"] is True
    assert res["backend"] == "gemini"
    assert res["error"] is None
    assert res["tasks"] == [
        {
            "id": "T1",
            "pickup": "Pharmacy",
            "destination": "ICU",
            "priority": 5,
            "authorization": 2,
            "payload": "epinephrine",
        }
    ]


def test_mocked_ollama_json_response():
    ollama_reply = {
        "response": json.dumps({
            "tasks": [
                {
                    "pickup": "lab",
                    "destination": "er",
                    "priority": 4,
                    "authorization": 1,
                    "payload": "blood test",
                }
            ]
        })
    }
    env = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
    with mock.patch.dict(os.environ, env, clear=True):
        with mock.patch.object(
            llm_dispatcher.urllib.request,
            "urlopen",
            return_value=_FakeResponse(ollama_reply),
        ):
            res = parse_order("ASAP blood test from lab to ER", next_id_fn=_counter_id(), backend="auto")

    assert res["ok"] is True
    assert res["backend"] == "ollama"
    assert res["tasks"] == [
        {
            "id": "T1",
            "pickup": "Laboratory",
            "destination": "Emergency",
            "priority": 4,
            "authorization": 1,
            "payload": "blood test",
        }
    ]


def test_fallback_to_offline_on_unreachable_and_malformed_llms():
    # Case 1: Both Gemini and Ollama unreachable -> falls back to offline.
    with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-key"}, clear=False):
        with mock.patch.object(
            llm_dispatcher.urllib.request,
            "urlopen",
            side_effect=urllib.error.URLError("connection refused"),
        ):
            res = parse_order("Deliver bandages from pharmacy to ward", backend="auto")

    assert res["ok"] is True
    assert res["backend"] == "offline"
    assert "Gemini unavailable" in res["note"]
    assert "Ollama unavailable" in res["note"]
    assert res["tasks"][0]["destination"] == "Ward"

    # Case 2: Gemini returns malformed JSON, Ollama returns unknown destination -> falls back to offline.
    malformed_gemini = _FakeResponse({"candidates": [{"content": {"parts": [{"text": "not valid json"}]}}]})
    bad_dest_ollama = _FakeResponse({"response": json.dumps({"tasks": [{"destination": "Mars"}]})})
    with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-key"}, clear=False):
        with mock.patch.object(
            llm_dispatcher.urllib.request,
            "urlopen",
            side_effect=[malformed_gemini, bad_dest_ollama],
        ):
            res = parse_order("Send saline to Reception", backend="auto")

    assert res["ok"] is True
    assert res["backend"] == "offline"
    assert res["tasks"][0]["destination"] == "Reception"
    assert res["tasks"][0]["payload"] == "saline"

    # Case 3: Explicit backend='ollama' with bad destination returns ok=False without falling back.
    bad_dest_ollama_2 = _FakeResponse({"response": json.dumps({"tasks": [{"destination": "Mars"}]})})
    with mock.patch.object(
        llm_dispatcher.urllib.request,
        "urlopen",
        return_value=bad_dest_ollama_2,
    ):
        res_explicit = parse_order("Send saline to Mars", backend="ollama")

    assert res_explicit["ok"] is False
    assert res_explicit["backend"] == "ollama"
    assert "Unknown destination" in res_explicit["error"]


def test_voice_filler_words_and_spoken_priority_clearance():
    res = parse_order(
        "hey bemo can you please deliver antibiotics from the pharmacy to the ward priority five",
        next_id_fn=_counter_id(),
        backend="offline",
    )
    assert res["ok"] is True
    assert res["tasks"] == [
        {
            "id": "T1",
            "pickup": "Pharmacy",
            "destination": "Ward",
            "priority": 5,
            "authorization": 1,
            "payload": "antibiotics",
        }
    ]

    icu_voice = parse_order(
        "hey bemo take blood sample from lab to icu level two please thank you",
        backend="offline",
    )
    assert icu_voice["ok"] is True
    assert icu_voice["tasks"][0]["pickup"] == "Laboratory"
    assert icu_voice["tasks"][0]["destination"] == "ICU"
    assert icu_voice["tasks"][0]["authorization"] == 2
    assert icu_voice["tasks"][0]["payload"] == "blood sample"
    assert access_denial("ICU", icu_voice["tasks"][0]["authorization"]) is None

    ot_voice = parse_order(
        "could you please bring surgical kit to operating theater clearance level three",
        backend="offline",
    )
    assert ot_voice["ok"] is True
    assert ot_voice["tasks"][0]["destination"] == "Operating_Theatre"
    assert ot_voice["tasks"][0]["authorization"] == 3
    assert ot_voice["tasks"][0]["payload"] == "surgical kit"

    # "priority level two" sets priority=2 and must not leak into authorization=2.
    prio_level = parse_order(
        "okay beemo deliver linens to ward priority level two",
        backend="offline",
    )
    assert prio_level["ok"] is True
    assert prio_level["tasks"][0]["priority"] == 2
    assert prio_level["tasks"][0]["authorization"] == 1
    assert prio_level["tasks"][0]["payload"] == "linens"


def test_voice_pickup_then_deliver_and_punctuation_free_multi_order():
    pickup_deliver = parse_order(
        "hey bemo pick up insulin from pharmacy and deliver it to ward priority four",
        backend="offline",
    )
    assert pickup_deliver["ok"] is True
    assert len(pickup_deliver["tasks"]) == 1
    assert pickup_deliver["tasks"][0]["pickup"] == "Pharmacy"
    assert pickup_deliver["tasks"][0]["destination"] == "Ward"
    assert pickup_deliver["tasks"][0]["priority"] == 4
    assert pickup_deliver["tasks"][0]["payload"] == "insulin"

    multi_voice = parse_order(
        "hey bemo deliver bandages to ward and then bring gauze to reception",
        next_id_fn=_counter_id(),
        backend="offline",
    )
    assert multi_voice["ok"] is True
    assert len(multi_voice["tasks"]) == 2
    assert multi_voice["tasks"][0]["destination"] == "Ward"
    assert multi_voice["tasks"][0]["payload"] == "bandages"
    assert multi_voice["tasks"][1]["destination"] == "Reception"
    assert multi_voice["tasks"][1]["payload"] == "gauze"


def test_voice_emergency_and_dotted_acronyms():
    em_voice = parse_order(
        "hey bemo emergency epinephrine from pharmacy to I.C.U.",
        backend="offline",
    )
    assert em_voice["ok"] is True
    assert em_voice["tasks"][0]["pickup"] == "Pharmacy"
    assert em_voice["tasks"][0]["destination"] == "ICU"
    assert em_voice["tasks"][0]["priority"] == 5
    assert em_voice["tasks"][0]["authorization"] == 2
    assert em_voice["tasks"][0]["payload"] == "epinephrine"

    er_voice = parse_order(
        "hi bemo send gauze to E.R.",
        backend="offline",
    )
    assert er_voice["ok"] is True
    assert er_voice["tasks"][0]["destination"] == "Emergency"
    assert er_voice["tasks"][0]["priority"] == 3
    assert er_voice["tasks"][0]["payload"] == "gauze"
