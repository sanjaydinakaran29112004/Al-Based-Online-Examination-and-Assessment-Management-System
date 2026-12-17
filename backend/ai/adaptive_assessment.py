DIFFICULTY_LEVELS = ["Easy", "Medium", "Hard"]


def next_adaptive_difficulty(current_difficulty, recent_outcomes):
    """
    Rule-based adaptive practice difficulty engine.
    - Last 2 consecutive correct -> step up difficulty.
    - Last 2 consecutive incorrect -> step down difficulty.
    - Otherwise -> maintain current difficulty.
    """
    if current_difficulty not in DIFFICULTY_LEVELS:
        current_difficulty = "Medium"
    idx = DIFFICULTY_LEVELS.index(current_difficulty)

    if len(recent_outcomes) >= 2:
        last_two = recent_outcomes[-2:]
        if all(last_two):
            return DIFFICULTY_LEVELS[min(len(DIFFICULTY_LEVELS) - 1, idx + 1)]
        if not any(last_two):
            return DIFFICULTY_LEVELS[max(0, idx - 1)]
    return current_difficulty
