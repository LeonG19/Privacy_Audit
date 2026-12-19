from pathlib import Path
import runpy
from pytest import approx

methods = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "scripts/analyze_pilot.py")
)
contrast = methods["contrast"]


def test_flip_sign_and_exact_reference():
    a = [0, 0, 0]
    b = [1, 1, 0]
    assert contrast(a, b, "more_appropriate") == (2 / 3, None)
    assert contrast(a, b, "less_appropriate") == (-2 / 3, None)
    assert contrast(b, a, "less_appropriate") == (2 / 3, None)
    # Two successes fall in the same triple in 8 of 20 partitions.
    assert contrast(b, a, "no_change") == approx((2 / 3, 4 / 15))
    # Two extreme allocations and 18 with a difference of one third.
    assert contrast(a, [1, 1, 1], "no_change") == approx((1, 0.4))
    assert contrast(b, b, "no_change") == approx((0, 4 / 15))


def test_interval_cutoff():
    for n in (9, 10):
        assert (
            methods["interval"]({i: [0, 1] for i in range(n)})["interval"] is None
        ) == (n < 10)
        assert (methods["rate"]([0, 1] * n, n)["interval"] is None) == (n < 10)
