"""TBCD (Telephony Binary Coded Decimal) helpers for MAP / SS7 identifiers.

Pyro Internship Assignment - Part D, Q14.  Author: Harsha vardhan

TBCD packs two decimal digits per byte with the nibbles swapped:
the FIRST digit sits in the LOW nibble and the SECOND digit in the HIGH
nibble.  If the number has an odd count of digits, the high nibble of the
last byte is filled with 0xF.

    "001010123456789" -> 00 01 01 21 43 65 87 F9
"""

import re

FILLER = 0xF


def decode_tbcd(hex_string):
    """Decode TBCD hex (e.g. '00 01 01 21 43 65 87 F9') to a digit string.

    Accepts spaces/colons/dashes between bytes, upper or lower case, or raw
    bytes.  Raises ValueError on malformed input (non-hex text, odd number of
    hex characters, a nibble above 9, or a filler F anywhere except the high
    nibble of the last byte).
    """
    if isinstance(hex_string, (bytes, bytearray)):
        data = bytes(hex_string)
    else:
        cleaned = re.sub(r"[\s:\-]", "", str(hex_string))
        if cleaned[:2].lower() == "0x":
            cleaned = cleaned[2:]
        try:
            data = bytes.fromhex(cleaned)       # also rejects odd length
        except ValueError:
            raise ValueError(f"not a valid hex string: {hex_string!r}") from None
    if not data:
        raise ValueError("empty TBCD input")

    digits = []
    last = len(data) - 1
    for i, byte in enumerate(data):
        low, high = byte & 0x0F, byte >> 4       # low nibble is the FIRST digit
        if low > 9:
            raise ValueError(f"invalid TBCD nibble {low:X} in byte {i}")
        digits.append(str(low))
        if high == FILLER:
            if i != last:
                raise ValueError(f"filler F found before the last byte (byte {i})")
        elif high > 9:
            raise ValueError(f"invalid TBCD nibble {high:X} in byte {i}")
        else:
            digits.append(str(high))
    return "".join(digits)


def encode_tbcd(digits):
    """Encode a digit string as space separated TBCD hex.

    encode_tbcd("001010123456789") -> '00 01 01 21 43 65 87 F9'
    Raises ValueError for empty input or anything that is not 0-9.
    (Real IMSIs are at most 15 digits; this helper does not enforce that so it
    can be reused for other TBCD fields.)
    """
    digits = str(digits).strip()
    if not re.fullmatch(r"[0-9]+", digits):
        raise ValueError(f"digits only please (0-9), got {digits!r}")
    if len(digits) % 2:
        digits += "F"                            # filler for odd length
    out = []
    for first, second in zip(digits[0::2], digits[1::2]):
        # swap: first digit -> low nibble, second digit -> high nibble
        out.append(f"{int(second, 16):X}{int(first, 16):X}")
    return " ".join(out)


if __name__ == "__main__":
    imsi = "001010123456789"
    hex_form = "00 01 01 21 43 65 87 F9"

    assert decode_tbcd(hex_form) == imsi
    assert encode_tbcd(imsi) == hex_form
    assert decode_tbcd(encode_tbcd(imsi)) == imsi              # round trip, odd length
    assert decode_tbcd(encode_tbcd("12345678")) == "12345678"  # even length, no filler
    assert decode_tbcd("00010121436587f9") == imsi             # lower case, no spaces
    assert decode_tbcd(bytes.fromhex("00010121436587F9")) == imsi
    assert decode_tbcd("F1") == "1"                            # lone digit + filler

    for bad in ("00 0G", "0", "0A", "1F 21", "0F", ""):
        try:
            decode_tbcd(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {bad!r}")
    for bad in ("", "12a4", "12 34"):
        try:
            encode_tbcd(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {bad!r}")

    print("decode_tbcd :", decode_tbcd(hex_form))
    print("encode_tbcd :", encode_tbcd(imsi))
    print("all TBCD self-tests passed")
