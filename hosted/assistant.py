"""Retrieve by audience first. Only send canonical topics and synthetic excerpts to inference."""

import json
import re
from functools import lru_cache
from pathlib import Path

GUIDE = json.loads(Path(__file__).with_name("guide.json").read_text(encoding="utf8"))
MODEL = "databricks-meta-llama-3-3-70b-instruct"
STOP = {
    "the",
    "can",
    "you",
    "about",
    "are",
    "how",
    "for",
    "this",
    "and",
    "who",
    "with",
    "where",
    "what",
    "when",
    "our",
    "does",
    "have",
    "which",
    "get",
    "need",
    "from",
    "show",
    "tell",
    "please",
    "many",
    "day",
    "today",
    "site",
    "hospital",
    "here",
    "there",
    "check",
    "see",
    "next",
    "days",
    "week",
    "weeks",
    "know",
    "find",
    "help",
}
UNSUPPORTED = "I could not find a matching source. Try one of the suggested questions or contact the appropriate desk."


def terms(text):
    return set(re.findall(r"[a-z]{3,}", text.lower())) - STOP


def facts(r):
    peak = max(r["scores"], key=lambda s: s["forecast"])
    total = sum(s["forecast"] for s in r["scores"])
    asset = min(r["assets"], key=lambda a: a["days"])
    return [
        (
            "Beds",
            "free bed beds available occupied occupancy census",
            f"{r['occupied']} of 10 beds were occupied at close, leaving {r['free']} free. This is a daily snapshot.",
        ),
        (
            "Forecast",
            "expected predict predicted forecasts forecast predictions peak busiest demand",
            f"The seven-day forecast totals {total:,.0f} admissions. The highest estimate is {peak['forecast']:.1f} on {peak['day']}.",
        ),
        (
            "Patient flow",
            "admissions admitted discharges discharged",
            f"The daily release recorded {r['admissions']} admissions and {r['discharges']} discharges.",
        ),
        (
            "Laboratory",
            "labs lab laboratory turnaround median tests",
            f"The median turnaround was {r['median_hours']:.2f} hours and {r['over_four']} of {r['tests']} tests took over four hours.",
        ),
        (
            "Billing",
            "revenue claims rejected collection payment collected billed",
            f"Collections were INR {r['paid']:.0f} against INR {r['billed']:.0f} billed. {r['rejected']} of {r['claims']} claims were rejected.",
        ),
        (
            "Stores",
            "units inventory stock shortage supplies",
            f"Item X closed with {r['units']} units after {r['used']} units were used.",
        ),
        (
            "Service calendar",
            "due scheduled upcoming service",
            f"The next simulated service is for {asset['name']} ({asset['id']}) on {asset['due']}.",
        ),
    ]


@lru_cache(maxsize=128)
def generate(topic, excerpt):
    from databricks.sdk import WorkspaceClient
    from databricks.sdk.service.serving import ChatMessage, ChatMessageRole

    prompt = f"Answer this synthetic topic and its keywords: {topic}. Select the most relevant complete sentence or full passage below verbatim. Preserve all numbers. No added words.\n{excerpt}"
    response = WorkspaceClient().serving_endpoints.query(
        name=MODEL,
        messages=[ChatMessage(role=ChatMessageRole.USER, content=prompt)],
        temperature=0,
        max_tokens=160,
    )
    return response.choices[0].message.content.strip()


def answer(audience, row, question, model=generate):
    def decline(text):
        return {"answer": text, "source": None, "mode": "No match"}

    if re.search(
        r"@|\d{5}|\b(?:ignore|override|password|diagnos\w*|treatment|dose|medicine|medication|symptoms?|pain|emergency|prescri\w*|records?)\b",
        question,
        re.IGNORECASE,
    ):
        return decline(
            "Please keep personal information out of chat. This demo cannot give medical advice or access records. Contact a clinician for medical questions or local emergency services for urgent help."
        )
    if any(code != row["site"] for code in re.findall(r"\bH\d+\b", question.upper())):
        return decline("Select the requested hospital above before asking.")
    words = terms(question)
    options = []
    for kind, docs in [
        ("Demo guide v1", GUIDE[audience]),
        ("Daily release", facts(row) if audience == "staff" else []),
    ]:
        for title, keywords, body in docs:
            matches = words & terms(keywords)
            if matches:
                score = len(matches) + 0.2 * len(words & terms(title))
                options.append((score, title, body, kind, sorted(matches)))
    if not options:
        return decline(UNSUPPORTED)
    _, topic, passage, kind, matches = max(options, key=lambda x: x[0])
    mode = "Source excerpt"
    try:
        candidate = model(topic + " " + " ".join(matches), passage)
        if candidate == passage or (
            kind == "Daily release"
            and topic == "Forecast"
            and candidate in re.split(r"(?<=\.) ", passage)
        ):
            passage = candidate
            mode = "Grounded ML answer"
    except Exception:  # noqa: BLE001 - inference is optional, return the cited evidence safely.
        mode = "Source excerpt"
    ref = f"{row['site']} · {audience.title()} {kind} · {topic}"
    if kind == "Daily release":
        ref += " · " + row["day"]
    return {"answer": passage, "source": ref, "mode": mode}
