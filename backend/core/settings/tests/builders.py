from core.settings.registry import SettingKey, whole_number

OFFER_DAYS = SettingKey(
    key="offers.valid_days",
    description="Ile dni jest ważna oferta",
    start=14,
    read=whole_number(1, 365),
)
