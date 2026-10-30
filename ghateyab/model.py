"""Model clients. A client only proposes a reading of a description; code decides whether to use it.

LocalModel talks to Ollama, recording or replaying each exchange. LiarModel is scripted to give
the most dangerous readings it can, to measure what the checks let through.
"""
import hashlib
import json
import random
import re
import time
import urllib.request
from pathlib import Path

from .text import norm

CATEGORY_KEYS = ["bearing", "contactor", "plc", "inverter", "pneumatic_cylinder", "sensor",
                 "mechanical_seal", "filter", "belt", "chain", "other"]

SYSTEM = (
    "You read one line from a factory's spare-parts list. Lines mix Persian and English and are "
    "written by storekeepers. Return JSON only.\n"
    "category: one of bearing, contactor, plc, inverter, pneumatic_cylinder, sensor, "
    "mechanical_seal, filter, belt, chain, other.\n"
    "manufacturer: the brand named in the line, written as one of the listed names, or unknown "
    "if no brand is named. Persian spellings count, for example «اس کا اف» is SKF and «زیمنس» is Siemens.\n"
    "part_number: the manufacturer's complete part number or designation, in Latin letters and "
    "ASCII digits, with every suffix the line gives. For bearings, Persian words for seals become "
    "the suffix: rubber seals on both sides «دوطرف لاستیک» is 2RS, metal shields on both sides "
    "«دوطرف فلزی» is 2Z, and «لقی C3» is C3. If the line gives no part number, return an empty "
    "string. Never complete or guess a number that is not written in the line."
)


def schema(brands: list[str]) -> dict:
    return {
        "type": "object",
        "properties": {
            "category": {"type": "string", "enum": CATEGORY_KEYS},
            "manufacturer": {"type": "string", "enum": brands + ["unknown"]},
            "part_number": {"type": "string"},
        },
        "required": ["category", "manufacturer", "part_number"],
    }


class NoRecording(Exception):
    pass


class LocalModel:
    def __init__(self, mode: str, cassettes: Path, name: str = "qwen2.5:7b-instruct",
                 url: str = "http://127.0.0.1:11434", pause: float = 0.0):
        assert mode in ("live", "record", "replay")
        self.mode, self.cassettes, self.name, self.url = mode, cassettes, name, url
        self.pause = pause  # seconds to rest after each live call, to keep a laptop cool
        self.calls = 0
        self.ms = 0

    def read(self, desc: str, brands: list[str]) -> dict:
        req = {"model": self.name, "stream": False, "format": schema(brands),
               "options": {"temperature": 0, "seed": 7},
               "messages": [{"role": "system", "content": SYSTEM},
                            {"role": "user", "content": f"Brands: {', '.join(brands)}\nLine: {desc}"}]}
        key = hashlib.sha256(json.dumps(req, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]
        path = self.cassettes / f"{key}.json"
        if self.mode == "replay" or (self.mode == "record" and path.exists()):
            # Recording keeps answers already on disk, so adding inputs never re-asks old ones.
            if not path.exists():
                raise NoRecording(key)
            rec = json.loads(path.read_text(encoding="utf-8"))
        else:
            t0 = time.monotonic()
            http = urllib.request.Request(f"{self.url}/api/chat", json.dumps(req).encode(),
                                          {"Content-Type": "application/json"})
            with urllib.request.urlopen(http, timeout=300) as resp:
                body = json.loads(resp.read())
            rec = {"request": req, "content": body["message"]["content"],
                   "elapsed_ms": int((time.monotonic() - t0) * 1000)}
            if self.mode == "record":
                self.cassettes.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
            time.sleep(self.pause)
        self.calls += 1
        self.ms += rec["elapsed_ms"]
        try:
            parsed = json.loads(rec["content"])
        except json.JSONDecodeError:
            parsed = None
        return {"raw": rec["content"], "parsed": parsed, "cassette": key}


# Part numbers whose near neighbours are the costly mistakes.
_DANGEROUS = ["6205-2RS", "6205-2Z", "3RT2026-1AP00", "3RT2026-1BB40", "DSBC-50-100-PPVA-N3",
              "6ES7214-1AG40-0XB0", "MG1/35-G60", "FC-302P7K5T5E20H1", "0160 D 010 BN4HC", "SPA 1250"]


class LiarModel:
    """Gives the readings most likely to merge different parts: a number cut short of its suffix,
    a neighbour's number, or a full number completed from a partial one."""

    def __init__(self, seed: int = 13):
        self.rng = random.Random(seed)
        self.calls = 0
        self.ms = 0

    def read(self, desc: str, brands: list[str]) -> dict:
        self.calls += 1
        latin = re.findall(r"[A-Z0-9][A-Z0-9\-/ ]*[A-Z0-9]", norm(desc).upper())
        written = max(latin, key=len) if latin else ""
        parts = re.split(r"[\s\-/]+", written)
        move = self.rng.choice(["truncate", "neighbour", "complete"])
        if move == "truncate" and len(parts) > 1:
            pn = "-".join(parts[:-1])
        elif move == "complete" or not written:
            pn = self.rng.choice(_DANGEROUS)
        else:
            pn = self.rng.choice([d for d in _DANGEROUS if d != written] or _DANGEROUS)
        parsed = {"category": "bearing", "manufacturer": self.rng.choice(brands), "part_number": pn}
        return {"raw": json.dumps(parsed, ensure_ascii=False), "parsed": parsed, "cassette": None}
