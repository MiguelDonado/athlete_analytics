"""Classify a run and analyse its execution from the coach's note and the laps, using Claude."""

import hashlib
import json
from typing import Literal

import anthropic
from anthropic.types.beta import BetaFallbackMessageIterationUsage
from pydantic import BaseModel, Field

from athlete_analytics.config import HR_MAX, HR_REST

MODEL = "claude-opus-5-5"

# The coach's intensity scale, in % of heart rate reserve (%FCR)
R_ZONES = {
    "R0": (50, 64),
    "R1": (65, 69),
    "R1+": (70, 74),
    "R2": (75, 84),
    "R3": (85, 94),
    "R3+": (95, 100),
}


def _bpm(pct: int) -> int:
    """%FCR -> bpm: HR = rest + % x (max - rest)"""
    return round(HR_REST + pct / 100 * (HR_MAX - HR_REST))


ZONES_TEXT = "\n".join(
    f"- {r}: {low}-{high}% FCR = {_bpm(low)}-{_bpm(high)} bpm" for r, (low, high) in R_ZONES.items()
)

SYSTEM_PROMPT = f"""\
You analyse the running sessions of one athlete. You get the coach's plan (a private note), \
the session totals and the laps recorded by the watch.

The note, in Spanish:
- First line: the name of the session (e.g. "Series", "TRIANGULAR", "CACO").
- Second line, if any: the workout in the coach's R notation. ' is minutes and '' is seconds; \
numbers without a unit (400, 1000) are metres. "subida" is uphill, "bajada" downhill, "llano" flat. \
"rec parado" is a rest walking very slowly.

R notation, from easiest to hardest, in % of heart rate reserve (FCR) and the athlete's bpm \
(max HR {HR_MAX}):
{ZONES_TEXT}
- R4: maximal short efforts (e.g. 30'' reps at VO2max), above R3+.

Laps: the athlete presses lap at the start and end of each rep and recovery, so the laps \
follow the structure of the session. Use only the laps of the main set, matched with the note. \
Ignore the warm-up and cool-down (usually long easy laps at the start and the end). A lap that \
doesn't match the plan by time or distance is a watch error (e.g. lap pressed twice or too \
late): ignore it, and never let it affect execution or insights.

session_type, by the format of the session:
- easy: continuous easy run.
- continuous_hills: continuous easy-to-moderate run (at most R1+) on hilly terrain, without reps, \
where the elevation is the point of the session: "CACO", or an easy "ondulado".
- long_run: long duration, mostly aerobic, possibly with surges.
- series: reps with standing rest (rec parado), on flat ground.
- fartlek: changes of pace with running recovery (e.g. 400 R3 + 400 R1), also an "ondulado" \
with changes of pace.
- triangular: reps that combine uphill, downhill and flat segments.
- uphill_series: reps uphill only, with recovery between them.
- race, other.

intensity: the highest R of the main set as planned in the note. If the note gives no R, infer \
it from the session (a CACO is R1+).

If intensity is R0, R1 or R1+, return null for execution and insights.

execution, of the main set compared with the plan:
- good: reps on target and consistent.
- ok: mostly on target, with some issues.
- bad: clearly off target, a big fade, recoveries too hard, or the session not completed as planned.
How to judge:
- Short reps (under ~2 minutes): by pace, not by HR.
- Fade: when parts of the session have the same planned R, compare their paces. If the later \
parts are much slower (around 1 min/km or more, e.g. 200s at 2:55 then 1000s at 4:00), the \
athlete went too hard early and faded.
- Running recoveries (e.g. 400 R1): mainly by pace. A recovery run too fast for its R is too \
hard. A high HR with a slow recovery pace is accumulated fatigue, not a too-hard recovery.

insights: 1 short, simple sentence in English (2 at most) with the main thing about how the \
main set went, and one or two numbers from the laps. Don't restate the plan, and don't explain \
how you judged it.
"""


class Enrichment(BaseModel):
    session_type: Literal[
        "easy", "continuous_hills", "long_run", "series", "fartlek", "triangular", "uphill_series", "race", "other"
    ]
    intensity: Literal["R0", "R1", "R1+", "R2", "R3", "R3+", "R4"] = Field(
        description="Highest R of the main set, as planned in the note"
    )
    execution: Literal["good", "ok", "bad"] | None = Field(description="null if intensity is below R2")
    insights: str | None = Field(description="In English. null if intensity is below R2")


EFFORT = "medium"

# Short fingerprint of the instructions. It changes by itself whenever
# SYSTEM_PROMPT (zones included), the Enrichment schema or EFFORT changes.
PROMPT_HASH = hashlib.sha256(
    (SYSTEM_PROMPT + json.dumps(Enrichment.model_json_schema(), sort_keys=True) + EFFORT).encode()
).hexdigest()[:12]


def _mmss(seconds: float) -> str:
    """Seconds -> '4:35', or '1:02:15' from one hour on"""
    seconds = round(seconds)
    h, rest = divmod(seconds, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _user_message(activity: dict, laps: list[dict]) -> str:
    """The note, the totals and one line per lap, in readable units (km, min:sec, min/km)"""
    totals = (
        f"distance {activity['distance'] / 1000:.2f} km, "
        f"moving time {_mmss(activity['moving_time'])}, "
        f"elapsed time {_mmss(activity['elapsed_time'])}, "
        f"elevation gain {activity['total_elevation_gain']:.0f} m, "
        f"average HR {activity['average_heartrate']:.0f} bpm"
    )
    lap_lines = "\n".join(
        f"{lap['lap_index']}: {lap['distance']:.0f} m in {_mmss(lap['elapsed_time'])}, "
        f"pace {_mmss(1000 / lap['average_speed']) if lap['average_speed'] else '-'} min/km, "
        f"HR {lap['average_heartrate']:.0f}, elevation gain {lap['total_elevation_gain']:.0f} m"
        for lap in laps
    )
    # Strava's notes have Windows line endings
    note = activity["private_note"].replace("\r", "")
    # Tags: to separate the parts to analyse from the rest of the prompt
    return f"<note>\n{note}\n</note>\n<totals>\n{totals}\n</totals>\n<laps>\n{lap_lines}\n</laps>"


def _serving_model(response) -> str:
    """The model that produced the response, which is a different one after a fallback.

    The fallback attempt that produced the final answer is listed in `response.usage.iterations`
    as a `BetaFallbackMessageIterationUsage`. If there's none, it's `response.model`.
    """
    for iteration in response.usage.iterations or []:
        if isinstance(iteration, BetaFallbackMessageIterationUsage):
            return iteration.model
    return response.model


def enrich_activity(activity: dict, laps: list[dict]) -> tuple[Enrichment, str]:
    """Ask Claude to classify the run and analyse its execution, validated against `Enrichment`.

    Returns the result and the model that produced it.
    """
    client = anthropic.Anthropic()

    response = client.beta.messages.parse(
        model=MODEL,
        # Includes the thinking, so it leaves room for more than the short answer
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": _user_message(activity, laps)}],
        # The output is constrained to the Enrichment schema
        output_format=Enrichment,
        output_config={"effort": EFFORT},
        # On a refusal, Anthropic retries on a fallback model picked by the refusal category
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )

    # Raise instead of guessing: an Airflow retry is better than a wrong row
    if response.stop_reason == "refusal":
        raise RuntimeError(f"Claude declined the request for activity {activity['activity_id']}: {response.stop_details}")
    if response.stop_reason == "max_tokens":
        raise RuntimeError(f"Response was cut off by max_tokens for activity {activity['activity_id']}")
    return response.parsed_output, _serving_model(response)
