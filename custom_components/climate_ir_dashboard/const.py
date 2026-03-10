"""Constants for Climate IR Dashboard."""

DOMAIN = "climate_ir_dashboard"
PLATFORMS = []

# Storage
STORAGE_KEY = f"{DOMAIN}.rooms"
STORAGE_VERSION = 1

# Config entry keys
CONF_ROOMS = "rooms"

# Per-room keys
CONF_ROOM_ID = "room_id"
CONF_ROOM_NAME = "name"
CONF_ROOM_COLOR = "color"
CONF_ROOM_X = "x"
CONF_ROOM_Y = "y"
CONF_ROOM_W = "w"
CONF_ROOM_H = "h"

# Entity assignment keys (all optional — can be None)
CONF_TEMP_SENSOR = "temperature_sensor"
CONF_HUMIDITY_SENSOR = "humidity_sensor"
CONF_PRESENCE_SENSOR = "presence_sensor"
CONF_AC_STATE_ENTITY = "ac_state_entity"          # climate.x or input_boolean.x
CONF_IR_DEVICE = "ir_device"                       # esphome service prefix or broadlink entity
CONF_IR_TYPE = "ir_type"                           # esphome | broadlink | none
CONF_AUTO_OFF_ENABLED = "auto_off_enabled"
CONF_AUTO_OFF_DELAY = "auto_off_delay_minutes"

# IR types
IR_TYPE_ESPHOME = "esphome"
IR_TYPE_BROADLINK = "broadlink"
IR_TYPE_NONE = "none"

IR_TYPE_OPTIONS = [IR_TYPE_ESPHOME, IR_TYPE_BROADLINK, IR_TYPE_NONE]

# Helper entity ID patterns (created by this integration)
HELPER_AUTO_OFF_BOOL = "{domain}_{room_id}_ac_auto_off"
HELPER_AUTO_OFF_DELAY = "{domain}_{room_id}_ac_auto_off_delay"
HELPER_AC_STATE = "{domain}_{room_id}_ac_state"
HELPER_AC_INFERRED = "{domain}_{room_id}_ac_inferred"

# Automation ID patterns
AUTOMATION_AUTO_OFF = "{domain}_{room_id}_auto_off"

# Default values
DEFAULT_AUTO_OFF_DELAY = 30
DEFAULT_ROOM_W = 150
DEFAULT_ROOM_H = 110
ROOM_COLORS = [
    "#3b82f6", "#8b5cf6", "#10b981", "#f59e0b",
    "#ef4444", "#06b6d4", "#ec4899", "#84cc16",
]

# Services exposed by this integration
SERVICE_SEND_IR = "send_ir_command"
SERVICE_LEARN_IR = "learn_ir_command"

# Lovelace card resource path
CARD_RESOURCE_PATH = "/hacsfiles/climate_ir_dashboard/climate-ir-dashboard.js"
