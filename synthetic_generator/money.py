"""Naira formatting and amounts in words, as they appear on Nigerian bills."""

_ONES = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten",
         "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen",
         "Eighteen", "Nineteen"]
_TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]


def _below_thousand(n):
    words = []
    if n >= 100:
        words += [_ONES[n // 100], "Hundred"]
        n %= 100
        if n:
            words.append("and")
    if n >= 20:
        words.append(_TENS[n // 10] + (f"-{_ONES[n % 10]}" if n % 10 else ""))
    elif n:
        words.append(_ONES[n])
    return " ".join(words)


def in_words(amount):
    """1250500.50 -> 'One Million, Two Hundred and Fifty Thousand, Five Hundred Naira, Fifty Kobo Only'."""
    naira = int(amount)
    kobo = round((amount - naira) * 100)
    if naira == 0:
        text = "Zero"
    else:
        parts = []
        for value, name in [(10 ** 9, "Billion"), (10 ** 6, "Million"), (1000, "Thousand"), (1, "")]:
            if naira >= value:
                parts.append(f"{_below_thousand(naira // value)} {name}".strip())
                naira %= value
        text = ", ".join(parts)
    text += " Naira"
    if kobo:
        text += f", {_below_thousand(kobo)} Kobo"
    return text + " Only"


def fmt(amount, style="symbol"):
    """Format naira three ways Nigerian bills commonly do."""
    num = f"{amount:,.2f}"
    return {"symbol": f"₦{num}", "code": f"NGN {num}", "letter": f"N{num}", "bare": num}[style]
