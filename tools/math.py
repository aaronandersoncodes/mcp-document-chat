from pydantic import Field


def add(
    a: float = Field(description="First number to add"),
    b: float = Field(description="Second number to add"),
) -> float:
    """Add two numbers together and return the sum.

    Use this tool when you need to compute the exact sum of two numbers.

    Example:
        add(a=2, b=3) -> 5
    """
    return a + b
