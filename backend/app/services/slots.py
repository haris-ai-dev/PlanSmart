"""Conflict-free slot search shared by the planner and the rescheduling engine."""
STEP = 30  # minutes


def overlaps(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return a_start < b_end and b_start < a_end


def has_conflict(busy: list[tuple[int, int]], start: int, end: int) -> bool:
    return any(overlaps(start, end, b0, b1) for b0, b1 in busy)


def find_free_start(
    busy: list[tuple[int, int]], duration: int, window_start: int, window_end: int,
    earliest: int | None = None, preferred: int | None = None,
) -> int | None:
    """Return the first free start (minutes) fitting `duration`, or None.

    Searches from `preferred` to the window end first, then from the window start.
    """
    floor = max(window_start, earliest or 0)

    def scan(lo: int, hi: int) -> int | None:
        s = -(-max(lo, floor) // STEP) * STEP  # round up to the step
        while s + duration <= hi:
            if not has_conflict(busy, s, s + duration):
                return s
            s += STEP
        return None

    if preferred is not None and preferred > floor:
        found = scan(preferred, window_end)
        if found is not None:
            return found
    return scan(floor, window_end)
