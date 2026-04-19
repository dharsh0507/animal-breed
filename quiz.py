"""
quiz.py — FLW Training Quiz
Tests field workers on breed identification using visual traits.
Questions are generated from BREED_INFO — no hardcoding needed.
"""
import random
from breeds import BREED_INFO, ALL_BREEDS, get_species

NUM_OPTIONS = 4


def _make_question(breed: str) -> dict:
    info = BREED_INFO.get(breed, {})
    trait = random.choice(["color", "horns", "region", "purpose"])
    value = info.get(trait, "N/A")

    # Wrong options: pick from other breeds with different trait values
    wrong_pool = [
        b for b in ALL_BREEDS
        if b != breed and BREED_INFO.get(b, {}).get(trait) != value
    ]
    wrongs = random.sample(wrong_pool, min(NUM_OPTIONS - 1, len(wrong_pool)))
    options = wrongs + [breed]
    random.shuffle(options)

    trait_labels = {
        "color":   "coat color",
        "horns":   "horn shape",
        "region":  "native region",
        "purpose": "primary purpose",
    }
    return {
        "question": (f"Which breed has {trait_labels[trait]}: "
                     f"'{value}' and is a {get_species(breed)}?"),
        "options":  options,
        "answer":   breed,
        "hint":     f"Region: {info.get('region','?')} | Avg milk: {info.get('avg_milk_kg','?')} kg/yr",
    }


def generate_quiz(n: int = 10) -> list:
    """Generate n random quiz questions from the breed database."""
    breeds = random.sample(ALL_BREEDS, min(n, len(ALL_BREEDS)))
    return [_make_question(b) for b in breeds]


def score_quiz(questions: list, answers: list) -> dict:
    """Score submitted answers. questions from generate_quiz(), answers is list of breed strings."""
    correct = sum(q["answer"] == a for q, a in zip(questions, answers))
    total   = len(questions)
    return {
        "score":   correct,
        "total":   total,
        "percent": round(correct / total * 100, 1) if total else 0,
        "passed":  correct / total >= 0.7 if total else False,
    }
  