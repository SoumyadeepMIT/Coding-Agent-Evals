from math import sqrt

# Dollars per million tokens: (input, output, cache write, cache read). Checked 2026-12-21.
PRICES = {
    "claude-haiku-5-5": {
        "small": (0.10, 0.50, 0.125, 0.01),  # prompt up to 100,000 tokens
        "large": (0.50, 2.50, 0.625, 0.05),  # prompt over 100,000 tokens
    },
    "claude-sonnet-5-6": {
        "small": (2.00, 10.00, 2.50, 0.10),
        "large": (2.00, 10.00, 2.50, 0.10),  # same price for long prompts
    },
    "claude-haiku-4-5": {
        "small": (1.00, 5.00, 1.25, 0.10),
        "large": (1.00, 5.00, 1.25, 0.10),
    },
}


def cost_usd(model: str, usage: dict) -> float:
    """Dollars for ONE API call's usage."""
    if model not in PRICES:
        raise ValueError(f"No prices for {model}. Add them to PRICES.")
    prompt = (usage["input_tokens"] + usage["cache_creation_input_tokens"]
              + usage["cache_read_input_tokens"])
    size = "large" if prompt > 100_000 else "small"
    p_in, p_out, p_write, p_read = PRICES[model][size]
    return (usage["input_tokens"] * p_in
            + usage["output_tokens"] * p_out
            + usage["cache_creation_input_tokens"] * p_write
            + usage["cache_read_input_tokens"] * p_read) / 1_000_000


def wilson(passed: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a pass rate. Returns (low, high) between 0 and 1."""
    if total == 0:
        return (0.0, 1.0)
    p = passed / total
    d = 1 + z**2 / total
    center = (p + z**2 / (2 * total)) / d
    half = (z / d) * sqrt(p * (1 - p) / total + z**2 / (4 * total**2))
    return (max(0.0, center - half), min(1.0, center + half))