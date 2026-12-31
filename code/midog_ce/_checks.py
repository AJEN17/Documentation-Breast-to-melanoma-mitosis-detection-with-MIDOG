"""Input checks for the extracted computations."""


def require(condition, message):
    if not condition:
        raise ValueError(message)
