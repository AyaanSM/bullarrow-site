"""How the ratings of Share Dilution Risk are shown: their names and their scale. How a company is rated isn't in this repository.

Pure logic: no Streamlit, no network and no file access.
"""

LEVELS = ("Low", "Some", "High", "Very High")


def corrected(chance, model):
    """The chance as it came true: how often ratings near this one were followed by a quarter more shares, with a straight line between the groups."""
    said, came = model["said"], model["came"]
    place = next(place for place in range(1, len(said)) if chance <= said[place])
    part = (chance - said[place - 1]) / (said[place] - said[place - 1])
    return came[place - 1] + part * (came[place] - came[place - 1])


def base(model):
    """The log-odds of a company with the usual number of each sign."""
    return model["start"] + sum(weight * model["usual"][name] for name, weight in model["weights"].items())
