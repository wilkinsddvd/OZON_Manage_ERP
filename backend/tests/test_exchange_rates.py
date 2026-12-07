from app.exchange_rates import parse_cbr_cny_rate


def test_parse_cbr_cny_rate() -> None:
    xml = """<?xml version="1.0" encoding="windows-1251"?>
    <ValCurs Date="07.12.2026" name="Foreign Currency Market">
      <Valute ID="R01235">
        <NumCode>840</NumCode>
        <CharCode>USD</CharCode>
        <Nominal>1</Nominal>
        <Name>US Dollar</Name>
        <Value>78,5000</Value>
      </Valute>
      <Valute ID="R01375">
        <NumCode>156</NumCode>
        <CharCode>CNY</CharCode>
        <Nominal>1</Nominal>
        <Name>Chinese Yuan</Name>
        <Value>11,7600</Value>
      </Valute>
    </ValCurs>
    """

    rate, date = parse_cbr_cny_rate(xml)

    assert rate == 11.76
    assert date == "07.12.2026"
