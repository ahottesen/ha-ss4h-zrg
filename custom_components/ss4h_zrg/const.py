"""Constants for the SS4H Zigbee Rain Gauge integration."""

from datetime import timedelta

DOMAIN = "ss4h_zrg"
DEFAULT_TITLE = "SS4H Regnmåler"

CONF_TIP_ENTITY = "tip_entity"
CONF_CALIBRATED_ML = "calibrated_ml"
CONF_FUNNEL_RADIUS_MM = "funnel_radius_mm"

# Values from the SS4H-ZRG design: 55 mm inlet radius, tips at about 5 ml.
DEFAULT_CALIBRATED_ML = 5.0
DEFAULT_FUNNEL_RADIUS_MM = 55.0

STORAGE_VERSION = 1
STORAGE_SAVE_DELAY = 30  # seconds: batches writes of the totals
TICK_INTERVAL = timedelta(minutes=1)  # keeps "today" and "last hour" current
