"""Guess the Number - with difficulty levels, hints, high scores and a leaderboard."""

import random

SCORES_FILE = "highscores.txt"

# name -> (max tries, score multiplier)
DIFFICULTIES = {
    "1": ("Easy", 10, 1),
    "2": ("Medium", 7, 2),
    "3": ("Hard", 5, 3),
}


def choose_difficulty():
    print("\nChoose a difficulty:")
    for key, (name, tries, _) in DIFFICULTIES.items():
        print(f"  {key}. {name} ({tries} tries)")
    while True:
        choice = input("Enter 1, 2 or 3: ").strip()
        if choice in DIFFICULTIES:
            return DIFFICULTIES[choice]
        print("Invalid choice, try again.")


def get_guess():
    while True:
        raw = input("Your guess (1-100): ").strip()
        if raw.isdigit() and 1 <= int(raw) <= 100:
            return int(raw)
        print("Please enter a whole number between 1 and 100.")


def give_hint(secret):
    """Return a hint about the secret number."""
    hints = []
    hints.append("The number is " + ("even." if secret % 2 == 0 else "odd."))
    for d in (3, 5, 7):
        if secret % d == 0:
            hints.append(f"The number is divisible by {d}.")
            break
    return random.choice(hints)


def save_score(username, difficulty, score):
    with open(SCORES_FILE, "a", encoding="utf-8") as f:
        f.write(f"{username},{difficulty},{score}\n")


def load_scores():
    scores = []
    try:
        with open(SCORES_FILE, "r", encoding="utf-8") as f:
            for line in f:
                parts = line.strip().split(",")
                if len(parts) == 3 and parts[2].isdigit():
                    scores.append((parts[0], parts[1], int(parts[2])))
    except FileNotFoundError:
        pass
    return scores


def show_leaderboard(limit=10):
    scores = sorted(load_scores(), key=lambda s: s[2], reverse=True)[:limit]
    print("\n===== LEADERBOARD =====")
    if not scores:
        print("No scores yet. Be the first!")
    else:
        print(f"{'#':<3}{'Player':<15}{'Level':<10}{'Score':>6}")
        for i, (name, level, score) in enumerate(scores, 1):
            print(f"{i:<3}{name:<15}{level:<10}{score:>6}")
    print("=======================")


def play_round():
    level_name, max_tries, multiplier = choose_difficulty()
    secret = random.randint(1, 100)
    print(f"\n{level_name} mode: I'm thinking of a number between 1 and 100. "
          f"You have {max_tries} tries.")

    for attempt in range(1, max_tries + 1):
        guess = get_guess()
        remaining = max_tries - attempt

        if guess == secret:
            score = (remaining + 1) * 10 * multiplier
            print(f"\nCorrect! You got it in {attempt} "
                  f"{'try' if attempt == 1 else 'tries'}. Score: {score}")
            username = input("Enter your name for the leaderboard: ").strip() or "Anonymous"
            save_score(username, level_name, score)
            return

        print("Too High!" if guess > secret else "Too Low!")
        print(f"Guesses remaining: {remaining}")

        if attempt == 3 and remaining > 0:
            print("Hint:", give_hint(secret))

    print(f"\nOut of tries! The number was {secret}.")


def main():
    print("=== GUESS THE NUMBER ===")
    while True:
        print("\n1. Play\n2. Leaderboard\n3. Quit")
        choice = input("Select an option: ").strip()
        if choice == "1":
            play_round()
        elif choice == "2":
            show_leaderboard()
        elif choice == "3":
            print("Thanks for playing!")
            break
        else:
            print("Invalid option.")


if __name__ == "__main__":
    main()