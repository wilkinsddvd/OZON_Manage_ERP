import pytest

from app.schemas import ShippingQuoteRequest
from app.shipping_quotes import normalize_upstream_rows


def test_normalize_shipping_quote_rows() -> None:
    carriers = normalize_upstream_rows(
        [
            {
                "carrierBrand": "CEL",
                "plans": [
                    {
                        "quoteId": 8,
                        "mode": "Economy",
                        "serviceType": "Economy",
                        "categoryEn": "Small",
                        "categoryCn": "小件",
                        "pickupPrice": 17.42,
                        "doorPrice": 21.2,
                        "actualWeightKg": 0.5,
                        "chargeBy": "实重计费",
                        "transitTime": "17-29",
                    },
                    {
                        "mode": "Unavailable",
                        "serviceType": "Unavailable",
                        "pickupPrice": None,
                        "doorPrice": None,
                    },
                ],
            }
        ]
    )

    assert len(carriers) == 1
    assert carriers[0].carrier_brand == "CEL"
    assert len(carriers[0].plans) == 1
    assert carriers[0].plans[0].pickup_price == 17.42
    assert carriers[0].plans[0].door_price == 21.2
    assert carriers[0].plans[0].transit_time == "17-29"


@pytest.mark.parametrize(
    (
        "category",
        "weight_g",
        "length_cm",
        "width_cm",
        "height_cm",
        "expected_price",
        "expected_billing_weight",
        "expected_volume_weight",
        "expected_charge_by",
    ),
    [
        ("Extra Small", 500, 20, 15, 10, 15.25, 0.5, None, "实重计费"),
        ("Budget", 600, 20, 15, 10, 32.09, 0.6, None, "实重计费"),
        ("Small", 600, 20, 15, 10, 30.00, 0.6, None, "实重计费"),
        ("Big", 2_100, 20, 15, 10, 69.26, 2.1, 0.25, "实重计费"),
        (
            "Premium Small",
            2_000,
            20,
            15,
            10,
            69.68,
            2.0,
            None,
            "实重计费",
        ),
        (
            "Premium Big",
            5_100,
            80,
            50,
            40,
            355.97,
            13.333333,
            13.333333,
            "体积重计费",
        ),
    ],
)
def test_ogl_rates_are_recalculated_from_rate_card(
    category: str,
    weight_g: int,
    length_cm: float,
    width_cm: float,
    height_cm: float,
    expected_price: float,
    expected_billing_weight: float,
    expected_volume_weight: float | None,
    expected_charge_by: str,
) -> None:
    payload = ShippingQuoteRequest(
        package_weight_g=weight_g,
        length_cm=length_cm,
        width_cm=width_cm,
        height_cm=height_cm,
        goods_value_cny=500,
        cny_per_rub=0.085,
    )
    carriers = normalize_upstream_rows(
        [
            {
                "carrierBrand": "OGL",
                "plans": [
                    {
                        "quoteId": 211,
                        "mode": "Economy",
                        "serviceType": "Economy",
                        "categoryEn": category,
                        "categoryCn": "测试类目",
                        "pickupPrice": 1,
                        "doorPrice": 1,
                        "chargeBy": "上游值会被本地规则复核",
                        "transitTime": "13-17",
                    }
                ],
            }
        ],
        payload,
    )

    plan = carriers[0].plans[0]
    assert plan.pickup_price == expected_price
    assert plan.door_price == expected_price
    assert plan.billing_weight_kg == pytest.approx(expected_billing_weight)
    assert plan.volume_weight_kg == (
        None
        if expected_volume_weight is None
        else pytest.approx(expected_volume_weight)
    )
    assert plan.charge_by == expected_charge_by
    assert plan.max_side_cm == 200
    assert plan.max_side_sum_cm == 600
