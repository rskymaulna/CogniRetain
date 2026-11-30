from datetime import datetime, timedelta
from typing import Tuple

def calculate_sm2_schedule(
    quality: int,
    repetitions: int = 0,
    easiness_factor: float = 2.5,
    interval: int = 1
) -> Tuple[int, float, int, datetime]:
    """
    Algoritma SuperMemo 2 (SM-2):
    quality (q): 0-5
    returns: (new_repetitions, new_easiness_factor, new_interval_days, next_review_date)
    """
    # Clamp quality to 0-5
    q = max(0, min(5, quality))

    # Calculate new easiness factor
    # EF' = EF + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    new_ef = easiness_factor + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    if new_ef < 1.3:
        new_ef = 1.3

    if q < 3:
        # Retention failed: reset repetition count & interval
        new_reps = 0
        new_interval = 1
    else:
        new_reps = repetitions + 1
        if new_reps == 1:
            new_interval = 1
        elif new_reps == 2:
            new_interval = 6
        else:
            new_interval = int(round(interval * new_ef))

    next_review = datetime.utcnow() + timedelta(days=new_interval)
    return new_reps, round(new_ef, 4), new_interval, next_review

def convert_percentage_to_quality(score_percentage: float) -> int:
    """
    Mengubah persentase nilai (0 - 100%) menjadi skala kualitas ingatan SM-2 (0 - 5).
    """
    if score_percentage >= 90.0:
        return 5
    elif score_percentage >= 75.0:
        return 4
    elif score_percentage >= 60.0:
        return 3
    elif score_percentage >= 40.0:
        return 2
    elif score_percentage >= 20.0:
        return 1
    else:
        return 0
