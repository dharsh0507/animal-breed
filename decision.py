"""
decision.py — Decision Support System
Compares AI prediction vs FLW manual selection.
Flags mismatches, explains why, and suggests correction with breed traits.
"""
from breeds import BREED_INFO, get_species

CONFIDENCE_THRESHOLD = 55.0  # below this: uncertain
MISMATCH_WARN_CONF   = 70.0  # above this: strongly warn FLW if they disagree


def evaluate(ai_results: list, flw_breed: str) -> dict:
    """
    ai_results : list of dicts from predict.predict() — top-3 predictions
    flw_breed  : breed manually selected by FLW
    Returns a decision dict consumed by the API and UI.
    """
    top = ai_results[0]
    ai_breed  = top["breed"]
    ai_conf   = top["confidence"]
    uncertain = ai_conf < CONFIDENCE_THRESHOLD

    # Check if FLW choice appears anywhere in top-3
    ai_breeds_top3 = [r["breed"] for r in ai_results]
    flw_in_top3    = flw_breed in ai_breeds_top3

    if flw_breed is None or flw_breed == ai_breed:
        status  = "MATCH"
        message = None
        action  = "CONFIRM"
    elif flw_in_top3:
        # FLW picked a plausible alternative — soft warning
        status  = "SOFT_MISMATCH"
        message = (f"AI suggested '{ai_breed}' ({ai_conf}% confidence) but "
                   f"'{flw_breed}' is also a possibility. Please verify visually.")
        action  = "VERIFY"
    elif uncertain:
        # AI itself is not confident — trust FLW
        status  = "AI_UNCERTAIN"
        message = (f"AI confidence is low ({ai_conf}%). "
                   f"Your selection '{flw_breed}' has been recorded.")
        action  = "ACCEPT_FLW"
    else:
        # Strong mismatch — AI is confident but FLW disagrees
        status  = "MISMATCH"
        message = (f"⚠️ AI strongly predicts '{ai_breed}' ({ai_conf}% confidence) "
                   f"but you selected '{flw_breed}'. Please re-examine the animal.")
        action  = "WARN"

    # Build trait comparison for FLW education
    ai_info  = BREED_INFO.get(ai_breed,  {})
    flw_info = BREED_INFO.get(flw_breed, {}) if flw_breed else {}

    comparison = None
    if flw_breed and flw_breed != ai_breed:
        comparison = {
            "ai_breed":  {"name": ai_breed,  "species": get_species(ai_breed),  **ai_info},
            "flw_breed": {"name": flw_breed, "species": get_species(flw_breed), **flw_info},
            "key_differences": _diff_traits(ai_info, flw_info),
        }

    return {
        "status":     status,
        "action":     action,
        "message":    message,
        "ai_breed":   ai_breed,
        "ai_conf":    ai_conf,
        "flw_breed":  flw_breed,
        "uncertain":  uncertain,
        "comparison": comparison,
    }


def _diff_traits(a: dict, b: dict) -> list:
    diffs = []
    for key in ("color", "horns", "region", "purpose"):
        va, vb = a.get(key), b.get(key)
        if va and vb and va != vb:
            diffs.append({"trait": key, "ai_value": va, "flw_value": vb})
    return diffs
