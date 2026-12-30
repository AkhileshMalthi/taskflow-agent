import argparse
import time
from collections import Counter

from taskflow.adapters.pydantic_ai_extractor import groq_extractor

from .examples import EXAMPLES, Example
from .scoring import passes

MODEL_NAME = "openai/gpt-oss-120b"
SECONDS_BETWEEN_CALLS = 3


def run_once(extractor, example: Example) -> str | None:
    try:
        changes = extractor.extract(example.earlier, example.new, example.known)
    except Exception as error:
        return f"{type(error).__name__}: {error}"
    if passes(changes, example.known, example.expected):
        return None
    return f"got {changes}"


def main() -> None:
    options = _read_options()
    extractor = groq_extractor(MODEL_NAME)
    examples = [each for each in EXAMPLES if each.held_out == options.held_out]
    passed, total = Counter(), Counter()

    for example in examples:
        for _ in range(options.repeats):
            problem = run_once(extractor, example)
            total[example.category] += 1
            passed[example.category] += problem is None
            if problem:
                print(f"FAIL {example.name}: {problem[:400]}")
            time.sleep(SECONDS_BETWEEN_CALLS)

    for category in total:
        print(f"{category}: {passed[category]}/{total[category]}")
    print(f"all: {passed.total()}/{total.total()}")


def _read_options() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Score task extraction on labelled examples"
    )
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument(
        "--held-out", action="store_true", help="run the final check set"
    )
    return parser.parse_args()


if __name__ == "__main__":
    main()
