"""Summarise sustained stationary charging episodes separately from regeneration."""

from voltiq.explore import load


def sessions(log):
    new = log.sec.diff().ne(1) | log.trip.ne(log.trip.shift()) | log.plug.ne(log.plug.shift())
    block = new.cumsum()
    hits = log.loc[log.plug]
    episodes = hits.groupby(block.loc[hits.index]).agg(
        trip=("trip", "first"),
        start=("sec", "min"),
        end=("sec", "max"),
        ticks=("samples", "sum"),
        energy_wh=("wh", "sum"),
        peak_input=("watts", "min"),
        pack_start=("pack", "first"),
        pack_end=("pack", "last"),
    )
    episodes["minutes"] = episodes.ticks / 600
    episodes["received_kwh"] = -episodes.energy_wh / 1000
    episodes["mean_kw"] = 60 * episodes.received_kwh / episodes.minutes
    episodes["peak_kw"] = -episodes.peak_input / 1000
    return episodes.drop(columns=["ticks", "energy_wh", "peak_input"]).round(3)


if __name__ == "__main__":
    print(sessions(load()).to_string(index=False))
