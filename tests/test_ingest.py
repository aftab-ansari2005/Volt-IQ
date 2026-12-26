import pandas as pd
import pytest

from voltiq.ingest import resample


def fixture():
    return pd.DataFrame(
        dict(
            clock=[i / 10 for i in range(11)],
            speed=36,
            volts=360,
            amps=-10,
            pack=15,
            outside=10,
            pedal=22,
            charge=0,
        )
    )


def test_partial_second_units_and_missing_charge():
    out = resample(fixture(), "B33")
    assert out.samples.tolist() == [10, 1]
    assert out.meters.sum() == pytest.approx(11)
    assert out.wh.sum() == pytest.approx(1.1)
    assert out.charge.isna().all()


def test_gap_rejected():
    with pytest.raises(ValueError, match="10 Hz"):
        resample(fixture().drop(2), "A10")
