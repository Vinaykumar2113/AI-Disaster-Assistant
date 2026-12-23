"""Safety guidance: fixed advice by disaster type, reworded by an LLM if one is configured."""
import logging
import re

from .config import OPENAI_API_KEY, OPENAI_MODEL

log = logging.getLogger(__name__)

EMERGENCY = "If anyone is in danger, call your local emergency number now (112 in India)."

ADVICE = {
    "flood": (
        r"flood|water (level|rising)|drown",
        "Move to higher ground. Do not walk or drive through flood water. "
        "Switch off electricity at the mains only if you can reach it without touching water.",
    ),
    "earthquake": (
        r"earth ?quake|tremor|shaking",
        "Indoors: drop, cover under a sturdy table and hold on until the shaking stops. "
        "Outdoors: move away from buildings, trees and power lines. Expect aftershocks.",
    ),
    "cyclone": (
        r"cyclone|hurricane|typhoon|storm",
        "Stay indoors, away from windows. If officials tell you to evacuate, go early. "
        "Do not go out when the wind drops suddenly, because the other side of the storm may follow.",
    ),
    "landslide": (
        r"land ?slide|mud ?slide|falling rocks",
        "Move away from the path of the slide, to the side and uphill. "
        "Stay out of valleys and low areas, and keep clear of the slide afterwards, as more can follow.",
    ),
    "fire": (
        r"\bfires?\b|smoke|burning",
        "Get out and stay out. Stay low under smoke, and check doors for heat before opening them. "
        "Use stairs, not lifts. If your clothes catch fire, stop, drop and roll.",
    ),
}
GENERAL = (
    "Tell me the type of emergency, such as a flood, earthquake, cyclone, landslide or fire, "
    "for specific steps. Follow instructions from local officials."
)


def rule_answer(question: str) -> str:
    matches = [advice for pattern, advice in ADVICE.values() if re.search(pattern, question, re.I)]
    return "\n\n".join([EMERGENCY, *(matches or [GENERAL])])


def answer(question: str) -> tuple[str, str]:
    """Return (answer, source). The emergency line always comes first, whoever writes the rest."""
    fixed = rule_answer(question)
    if OPENAI_API_KEY:
        try:
            from openai import OpenAI

            response = OpenAI(api_key=OPENAI_API_KEY, timeout=15, max_retries=1).chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "You give short, calm safety steps to people in a disaster. Base them on this "
                        f"approved advice and do not contradict it:\n{fixed}\nIf the question is about "
                        "something else, say you can only help with emergencies. Never invent shelter "
                        "locations, phone numbers or live conditions.",
                    },
                    {"role": "user", "content": question},
                ],
            )
            if text := response.choices[0].message.content:
                return f"{EMERGENCY}\n\n{text.strip()}", "llm"
        except Exception:
            log.exception("LLM answer failed; using the fixed advice")
    return fixed, "rules"
