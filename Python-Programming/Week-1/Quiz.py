"""CLI Quiz Game

Questions are loaded from Questions.json (same folder).
"""

import json
import random
import sys
import time
from pathlib import Path

QUESTION_FILE = Path(__file__).with_name("Questions.json")
TIME_LIMIT = 15  # seconds allowed per question
LETTERS = ["A", "B", "C", "D"]


def load_questions(path):
    """Load and validate questions from a JSON file."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        sys.exit(f"Could not find {path}. Put Questions.json next to Quiz.py.")
    except json.JSONDecodeError as err:
        sys.exit(f"{path} is not valid JSON: {err}")

    for i, q in enumerate(data, start=1):
        try:
            assert len(q["choices"]) == 4
            assert q["answer"] in LETTERS
            q["question"], q["category"]
        except (KeyError, AssertionError):
            sys.exit(f"Question #{i} in {path} is malformed.")
    return data


def choose_category(questions):
    """Let the user pick a category (or all of them). Returns a filtered list."""
    categories = sorted({q["category"] for q in questions})
    print("Choose a category:")
    print("  0. All categories")
    for i, name in enumerate(categories, start=1):
        print(f"  {i}. {name}")

    while True:
        try:
            choice = int(input("Enter a number: "))
            if choice == 0:
                return list(questions)
            return [q for q in questions if q["category"] == categories[choice - 1]]
        except (ValueError, IndexError):
            print("Invalid choice, please enter one of the numbers above.")


def ask_question(q, number, total):
    """Ask one question. Returns True if answered correctly within the time limit."""
    print(f"\nQuestion {number}/{total}  [{q['category']}]")
    print(q["question"])
    for letter, text in zip(LETTERS, q["choices"]):
        print(f"  {letter}) {text}")

    start = time.time()
    while True:
        answer = input(f"Your answer (A/B/C/D) - {TIME_LIMIT}s: ").strip().upper()
        if answer in LETTERS:
            break
        print("Invalid input. Please type A, B, C or D.")
    elapsed = time.time() - start

    if elapsed > TIME_LIMIT:
        print(f"Too slow! ({elapsed:.1f}s) No point for this one.")
        return False
    if answer == q["answer"]:
        print("Correct!")
        return True

    correct_text = q["choices"][LETTERS.index(q["answer"])]
    print(f"Wrong. The correct answer was {q['answer']}) {correct_text}")
    return False


def feedback(score, total):
    percent = score / total * 100
    if percent >= 80:
        return "Excellent!"
    if percent >= 50:
        return "Good"
    return "Try Again"


def play():
    questions = choose_category(load_questions(QUESTION_FILE))
    if not questions:
        sys.exit("No questions in that category.")

    random.shuffle(questions)
    score = 0
    for number, q in enumerate(questions, start=1):
        if ask_question(q, number, len(questions)):
            score += 1

    print("\n" + "=" * 30)
    print(f"Final score: {score}/{len(questions)} "
          f"({score / len(questions) * 100:.0f}%)")
    print(feedback(score, len(questions)))
    print("=" * 30)


def main():
    print("=== CLI Quiz Game ===\n")
    try:
        while True:
            play()
            again = input("\nPlay again? (y/n): ").strip().lower()
            if again != "y":
                break
            print()
    except (KeyboardInterrupt, EOFError):
        print("\nQuiz ended. Goodbye!")
        return
    print("Thanks for playing!")


if __name__ == "__main__":
    main()