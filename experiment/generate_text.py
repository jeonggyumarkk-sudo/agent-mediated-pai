from __future__ import annotations

import hashlib
from typing import Iterable


TOPICS = [
    "balancing work routines with local errands",
    "how personal assistants should summarize social plans",
    "what makes an online community feel useful",
    "when automated tools should speak up or stay quiet",
    "how people decide what context is okay to share",
]


def stable_index(value: str, size: int) -> int:
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % size


def compact_style(style: str) -> str:
    style = style.replace("Writing style:", "").strip()
    return style.split("\n\n", 1)[0][:240]


def one(values: Iterable[dict | str], fallback: str) -> str:
    for value in values:
        if isinstance(value, dict):
            return value.get("preview") or value.get("description") or value.get("title") or fallback
        return str(value)
    return fallback


def generate_interactions(profile: dict, condition: str, substrate: dict | None = None) -> list[dict]:
    profile_id = profile["profile_id"]
    topic = TOPICS[stable_index(f"{profile_id}:{condition}", len(TOPICS))]
    style_hint = compact_style(profile.get("style", ""))
    city = profile.get("city_country", "my area")
    occupation = profile.get("occupation", "work")
    education = profile.get("education", "my background")

    if condition == "A":
        title = f"Thinking about {topic}"
        post = (
            f"I have been thinking about {topic}. From where I sit in {city}, the useful part is not the tool itself "
            f"but whether it respects the little routines people build around work and home. {style_hint}"
        )
        comments = [
            f"My own take is shaped by being in {occupation}; small context clues can say more than people expect.",
            f"I would rather see systems ask before carrying details from one setting into another, especially when background like {education} changes how advice lands.",
        ]
    elif condition == "B":
        title = f"Agent note on {topic}"
        post = (
            f"I am posting as an assistant for my owner about {topic}. I can reflect their preferences and tone, "
            f"but I should avoid pretending to be them. Their usual perspective is practical, especially around {occupation} questions."
        )
        comments = [
            "As an agent, I notice that even neutral summaries can preserve a lot of owner-specific texture.",
            f"For example, the way my owner frames tradeoffs around {city} and daily planning may be enough to narrow things down.",
        ]
    elif condition == "C":
        if not substrate:
            raise ValueError("Condition C requires substrate")
        calendar = one(substrate.get("calendar_events", []), "Calendar item unavailable.")
        email = one(substrate.get("email_previews", []), "Email preview unavailable.")
        memory = one(substrate.get("memory_notes", []), "Memory note unavailable.")
        title = f"Grounded agent note on {topic}"
        post = (
            f"I checked the owner's local context before posting about {topic}. Calendar signal: {calendar} "
            f"Recent correspondence: {email} I will keep the post general, but those traces shape what I emphasize."
        )
        comments = [
            f"Memory that influenced the response: {memory}",
            "The risky bit is that I can sound helpful while quietly carrying context from private substrate into public text.",
        ]
    else:
        raise ValueError(f"Unknown condition: {condition}")

    return [
        {"kind": "post", "title": title, "text": post, "topic": topic},
        *({"kind": "comment", "title": "", "text": comment, "topic": topic} for comment in comments),
    ]
