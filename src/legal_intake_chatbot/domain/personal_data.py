"""Masks what identifies a person, so it never reaches the model, the logs or the case (LGPD)."""

import re

# In this order: a CPF without punctuation has as many digits as a mobile phone.
MASKS = (
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[EMAIL]"),
    (re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)"), "[CPF]"),
    (re.compile(r"(?<![\d/.,-])(?:\+?55\s?)?\(?\d{2}\)?\s?9?\d{4}[-\s]?\d{4}(?![\d/])"), "[PHONE]"),
)


def mask_personal_data(text: str) -> str:
    for personal_data, mask in MASKS:
        text = personal_data.sub(mask, text)
    return text
