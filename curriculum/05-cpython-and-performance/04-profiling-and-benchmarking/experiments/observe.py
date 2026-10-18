import cProfile
import pstats


def main() -> None:
    profiler = cProfile.Profile()
    result = profiler.runcall(sum, range(1000))
    stats = pstats.Stats(profiler)
    assert result == 499500
    assert stats.total_calls > 0
    assert stats.total_tt >= 0
