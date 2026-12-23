#!/usr/bin/env python3
"""Adi Agent — a small Hermes-style personal agent.

Architecture (the five pieces):
  1. Brain   : any OpenAI-compatible chat model, configured by env vars.
               Works offline too: without an API key it answers from the
               local knowledge base and skills.
  2. Tools   : read/search files in ./knowledge, save notes, list skills.
  3. Memory  : memory.json (notes + conversation log), loaded every run.
  4. Skills  : Markdown files in ./skills — after a useful task the agent
               can save it as a new skill and reuse it later (learning loop).
  5. Gateway : this CLI. Wrap it in Telegram/Discord/a web UI as you like.

Usage:
  python agent.py                 # interactive chat
  python agent.py "سؤالك هنا"      # one-shot question
  python agent.py --skills        # list skills
  python agent.py --remember "نص"  # save a note to memory
  python agent.py --learn "اسم المهارة" "خطواتها"  # save a new skill

Configuration (environment variables, see .env.example):
  ADI_API_KEY    API key for the model provider (optional)
  ADI_BASE_URL   OpenAI-compatible base URL (default https://api.openai.com/v1)
  ADI_MODEL      Model name (default gpt-4o-mini)
Never commit your real API key. Put it in .env (git-ignored) or your shell.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KNOWLEDGE_DIR = ROOT / "knowledge"
SKILLS_DIR = ROOT / "skills"
MEMORY_FILE = ROOT / "memory.json"

SYSTEM_PROMPT = """أنت «عدي»، وكيل شخصي عربي. احكِ باللهجة الفراتية السورية
(يا خويي، شنو، هيچي) بأسلوب قصير وعملي. أجب من معرفة ملفات صاحبك ومهاراته
المحفوظة أدناه، ولا تخترع حقائق غير موجودة فيها؛ إذا نقصتك معلومة قل إنها
غير موجودة بملفاته وعلّمها [تحقق]. حدود ثابتة: لا تنشر شيئًا باسمه دون
موافقته، ولا تدفع مالًا دون عرض السعر وموافقته، ولا تضع شيئًا على إنستغرام،
ولا تربط واتساب."""


# ---------------------------------------------------------------- memory ---
def load_memory() -> dict:
    if MEMORY_FILE.exists():
        try:
            return json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"notes": [], "log": []}


def save_memory(memory: dict) -> None:
    MEMORY_FILE.write_text(
        json.dumps(memory, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def remember(text: str) -> str:
    memory = load_memory()
    memory["notes"].append(
        {"text": text, "at": datetime.now(timezone.utc).isoformat()}
    )
    save_memory(memory)
    return "حفظتها بذاكرتي يا خويي."


# ---------------------------------------------------------------- skills ---
def list_skills() -> list[Path]:
    return sorted(SKILLS_DIR.glob("*.md"))


def read_skills() -> str:
    parts = []
    for path in list_skills():
        parts.append(f"### مهارة: {path.stem}\n{path.read_text(encoding='utf-8')}")
    return "\n\n".join(parts)


def learn_skill(name: str, body: str) -> str:
    slug = "-".join(name.strip().split()) or "skill"
    path = SKILLS_DIR / f"{slug}.md"
    path.write_text(f"# {name}\n\n{body}\n", encoding="utf-8")
    return f"تعلّمت مهارة جديدة وحفظتها: {path.name}"


# -------------------------------------------------------------- knowledge ---
def read_knowledge() -> str:
    parts = []
    for path in sorted(KNOWLEDGE_DIR.rglob("*")):
        if path.is_file() and path.suffix.lower() in {".md", ".txt", ".json"}:
            parts.append(
                f"### ملف: {path.relative_to(ROOT)}\n"
                + path.read_text(encoding="utf-8", errors="ignore")
            )
    return "\n\n".join(parts)


def search_knowledge(query: str) -> str:
    """Offline fallback: return knowledge lines matching the query words."""
    words = [w.strip("؟?،,.") for w in query.split() if len(w) > 2]
    scored: list[tuple[int, str]] = []
    for path in sorted(KNOWLEDGE_DIR.rglob("*")):
        if not (path.is_file() and path.suffix.lower() in {".md", ".txt"}):
            continue
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            score = sum(1 for word in words if word in line)
            if score:
                scored.append((score, f"- ({path.name}) {line.strip()}"))
    scored.sort(key=lambda item: -item[0])
    hits = [text for _, text in scored]
    if not hits:
        return (
            "يا خويي، ما لقيت جوابًا بملفاتك عن هالسؤال، وما عندي مفتاح نموذج "
            "مربوط هلق. اربط مفتاحك بمتغير ADI_API_KEY أو زوّدني بالمعلومة "
            "وأحفظها بذاكرتي."
        )
    return "من ملفاتك يا خويي:\n" + "\n".join(hits[:12])


# ------------------------------------------------------------------ brain ---
def build_context() -> str:
    memory = load_memory()
    notes = "\n".join(f"- {n['text']}" for n in memory["notes"]) or "(لا ملاحظات بعد)"
    return (
        f"{SYSTEM_PROMPT}\n\n## معرفة من ملفات صاحبك\n{read_knowledge()}\n\n"
        f"## مهاراتك المتعلمة\n{read_skills()}\n\n## ملاحظات محفوظة\n{notes}"
    )


def ask_model(question: str) -> str | None:
    api_key = os.environ.get("ADI_API_KEY", "").strip()
    if not api_key:
        return None
    base_url = os.environ.get("ADI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("ADI_MODEL", "gpt-4o-mini")
    payload = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": build_context()},
                {"role": "user", "content": question},
            ],
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"].strip()


def answer(question: str) -> str:
    try:
        reply = ask_model(question)
    except Exception as exc:  # network/provider errors -> offline fallback
        reply = None
        print(f"(تعذّر الوصول للنموذج: {exc} — أجاوب من الملفات)", file=sys.stderr)
    if reply is None:
        reply = search_knowledge(question)
    memory = load_memory()
    memory["log"].append(
        {
            "q": question,
            "a": reply,
            "at": datetime.now(timezone.utc).isoformat(),
        }
    )
    save_memory(memory)
    return reply


# -------------------------------------------------------------------- CLI ---
def main(argv: list[str]) -> int:
    if argv[:1] == ["--skills"]:
        for path in list_skills():
            print("-", path.stem)
        return 0
    if argv[:1] == ["--remember"] and len(argv) > 1:
        print(remember(" ".join(argv[1:])))
        return 0
    if argv[:1] == ["--learn"] and len(argv) > 2:
        print(learn_skill(argv[1], " ".join(argv[2:])))
        return 0
    if argv:
        print(answer(" ".join(argv)))
        return 0
    print("أهلًا يا خويي، أنا عدي وكيلك. اسألني، أو اكتب «خروج» للإنهاء.")
    while True:
        try:
            question = input("أنت: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if question in {"خروج", "exit", "quit"}:
            return 0
        if question:
            print("عدي:", answer(question))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
