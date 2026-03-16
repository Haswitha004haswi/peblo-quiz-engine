LEVELS = ["easy", "medium", "hard"]

# Thresholds
PROMOTE_AFTER = 3   # correct streak needed to go up
DEMOTE_AFTER  = 2   # wrong streak needed to go down


def adjust_difficulty(
    current: str,
    is_correct: bool,
    correct_streak: int,
    incorrect_streak: int,
) -> tuple[str, int, int]:
    """
    Returns (next_difficulty, new_correct_streak, new_incorrect_streak).
    """
    if is_correct:
        correct_streak += 1
        incorrect_streak = 0
    else:
        incorrect_streak += 1
        correct_streak = 0

    idx = LEVELS.index(current)

    if is_correct and correct_streak >= PROMOTE_AFTER:
        idx = min(idx + 1, len(LEVELS) - 1)
        correct_streak = 0   # reset after promotion

    elif not is_correct and incorrect_streak >= DEMOTE_AFTER:
        idx = max(idx - 1, 0)
        incorrect_streak = 0  # reset after demotion

    return LEVELS[idx], correct_streak, incorrect_streak
