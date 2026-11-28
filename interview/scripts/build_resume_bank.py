#!/usr/bin/env python3
"""Compile bank_source/d*.py into data/resume_bank/*.json + index.json.

Run from anywhere:  python3 interview/scripts/build_resume_bank.py
The JSON is committed; re-run this after editing any bank_source module.
"""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1]          # interview/
REPO_ROOT = APP_DIR.parent                              # interview-taker-/
OUT_DIR = REPO_ROOT / "data" / "resume_bank"
SCHEMA_VERSION = 1

sys.path.insert(0, str(APP_DIR))

from bank_source.anchors import ANCHORS  # noqa: E402
from bank_source.pivot_revisions import PIVOT_REVISIONS  # noqa: E402

DOMAIN_MODULES = [
    "d01_cpp", "d02_cuda", "d03_llm_serving", "d04_backend_rag", "d05_radar", "d06_rlvr",
    "d07_robotics", "d08_fdv", "d09_archimind", "d10_oss", "d11_core_ml", "d12_curveballs",
]


def _ids(entry: dict[str, object]) -> list[str]:
    return [f"{entry['id']}-{n:03d}" for n in range(1, int(entry["question_count"]) + 1)]


def build() -> dict[str, object]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    index_domains = []
    total = 0
    for order, module_name in enumerate(DOMAIN_MODULES, start=1):
        module = importlib.import_module(f"bank_source.{module_name}")
        domain = module.DOMAIN
        questions = []
        for number, raw in enumerate(module.QUESTIONS, start=1):
            anchor_id = str(raw["anchor_id"])
            if anchor_id not in ANCHORS:
                raise SystemExit(f"{module_name} q{number}: unknown anchor {anchor_id!r}")
            anchor = ANCHORS[anchor_id]
            flags = list(raw["red_flags_to_avoid"]) + [
                trap for trap in domain["core_traps"] if trap not in raw["red_flags_to_avoid"]
            ]
            qid = f"{domain['id']}-{number:03d}"
            pivot = PIVOT_REVISIONS.get(qid, raw["steering_pivot"])
            questions.append({
                "id": qid,
                "domain": domain["id"],
                "difficulty": raw["difficulty"],
                "interviewer_background": raw["interviewer_background"],
                "question": raw["question"],
                "what_they_really_test": raw["what_they_really_test"],
                "direct_answer_30s": raw["direct_answer_30s"],
                "steering_pivot": pivot,
                "target_anchor": anchor["label"],
                "anchor_id": anchor_id,
                "invited_followup": raw["invited_followup"],
                "knockout_answer": raw["knockout_answer"],
                "red_flags_to_avoid": flags,
            })
        payload = {
            "schema_version": SCHEMA_VERSION,
            "domain": domain["id"],
            "title": domain["title"],
            "priority": domain["priority"],
            "core_traps": domain["core_traps"],
            "questions": questions,
        }
        file_name = f"{order:02d}_{domain['id']}.json"
        (OUT_DIR / file_name).write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        index_domains.append({
            "id": domain["id"],
            "title": domain["title"],
            "file": file_name,
            "priority": domain["priority"],
            "question_count": len(questions),
        })
        total += len(questions)

    unknown = set(PIVOT_REVISIONS) - {q for d in index_domains for q in _ids(d)}
    if unknown:
        raise SystemExit(f"pivot revisions for unknown ids: {sorted(unknown)}")
    index = {
        "schema_version": SCHEMA_VERSION,
        "source": "krishna_resume.pdf / krishna_resume.tex + master resume + manuscripts",
        "total_questions": total,
        "domains": index_domains,
        "anchors": ANCHORS,
    }
    (OUT_DIR / "index.json").write_text(
        json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return index


if __name__ == "__main__":
    result = build()
    for entry in result["domains"]:
        print(f"{entry['question_count']:>3}  {entry['id']}")
    print(f"{result['total_questions']:>3}  TOTAL -> {OUT_DIR}")
