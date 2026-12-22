import os
import sys
import requests
from dotenv import load_dotenv

load_dotenv()

LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://127.0.0.1:1235/v1").rstrip("/")
LLM_API_KEY = os.getenv("LLM_API_KEY", "lm-studio").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5-vl-3b-instruct").strip()

CATEGORIES = [
    "مدل‌های هوش مصنوعی",
    "AI Agents",
    "سخت‌افزار و زیرساخت",
    "هوش مصنوعی مولد",
    "رباتیک و آینده فناوری",
]


def match_category(raw_cat: str) -> str:
    text = raw_cat.strip()
    for cat in CATEGORIES:
        if cat in text:
            return cat

    low = text.lower()
    if "agent" in low or "ایجنت" in text or "عامل" in text:
        return "AI Agents"
    if (
        "سخت‌افزار" in text
        or "سخت افزار" in text
        or "زیرساخت" in text
        or "hardware" in low
        or "chip" in low
        or "gpu" in low
    ):
        return "سخت‌افزار و زیرساخت"
    if "مولد" in text or "تصویر" in text or "ویدیو" in text or "generative" in low:
        return "هوش مصنوعی مولد"
    if "ربات" in text or "robot" in low:
        return "رباتیک و آینده فناوری"
    return "مدل‌های هوش مصنوعی"


def parse_response(content: str) -> dict | None:
    result = {"fa_title": "", "category": "", "fa_summary": ""}
    current_key = None

    for raw_line in content.splitlines():
        clean_line = raw_line.replace("**", "").strip()
        if not clean_line:
            continue

        matched_header = False
        if ":" in clean_line:
            key_part, value_part = clean_line.split(":", 1)
            key_norm = key_part.strip().lower().lstrip("-•*0123456789. ")
            val = value_part.strip().strip('"').strip("«»").strip()

            if key_norm == "title" or key_norm.startswith("عنوان"):
                result["fa_title"] = val
                current_key = "fa_title"
                matched_header = True
            elif (
                key_norm == "category"
                or key_norm.startswith("دسته")
                or key_norm.startswith("کلید")
            ):
                result["category"] = match_category(val)
                current_key = "category"
                matched_header = True
            elif key_norm == "summary" or key_norm.startswith("خلاصه"):
                result["fa_summary"] = val
                current_key = "fa_summary"
                matched_header = True

        if not matched_header and current_key == "fa_summary":
            result["fa_summary"] = f"{result['fa_summary']} {clean_line}".strip()

    if not result["category"]:
        result["category"] = "مدل‌های هوش مصنوعی"

    if not result["fa_title"] or not result["fa_summary"]:
        print("Raw output:", content)
        return None

    return result


def analyze_article(title: str, summary: str) -> dict | None:
    prompt = f"""Translate and summarize the following English AI news into natural, accurate Persian.

Rules:
1. Keep company/product names and standard AI terms in English (e.g., OpenAI, Google, Anthropic, AI Agents).
2. Output EXACTLY 3 lines using the exact English labels TITLE:, CATEGORY:, and SUMMARY: (do NOT translate the labels).
3. For CATEGORY:, choose ONLY ONE exact option from: {", ".join(CATEGORIES)}
4. Translate accurately without inventing facts (e.g., "reasoning model" = مدل استدلال‌گر, "latency" = تاخیر, "tool use" = استفاده از ابزار, "coding agents" = ایجنت‌های برنامه‌نویسی).
5. Write natural Persian news style in 2 short sentences for SUMMARY.

Example:
TITLE: معرفی تراشه جدید Nvidia برای آموزش مدل‌های بزرگ
CATEGORY: سخت‌افزار و زیرساخت
SUMMARY: شرکت Nvidia نسل تازه‌ای از شتاب‌دهنده‌های خود را با مصرف برق کمتر معرفی کرد. این سخت‌افزار هزینه اجرای مدل‌ها را در دیتاسنترها کاهش می‌دهد.

Now process this news:
English Title: {title}
English Text: {summary}
"""

    url = f"{LLM_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are an accurate English-to-Persian technology news editor. Follow the exact output format.",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.15,
        "max_tokens": 350,
    }

    try:
        with requests.Session() as session:
            if "127.0.0.1" in LLM_BASE_URL or "localhost" in LLM_BASE_URL:
                session.trust_env = False
            response = session.post(url, headers=headers, json=payload, timeout=180)
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"].strip()
    except Exception as exc:
        print(f"AI Engine error: {exc}")
        return None

    return parse_response(content)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    sample_title = "OpenAI releases a faster reasoning model for coding agents"
    sample_summary = (
        "The new model cuts latency by 40 percent while improving multi-step tool use "
        "and code debugging across local developer environments."
    )
    print("Sending test news to LM Studio...")
    output = analyze_article(sample_title, sample_summary)
    print("Result:", output)
