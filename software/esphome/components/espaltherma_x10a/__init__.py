import json
from pathlib import Path
from collections import Counter

import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.components import binary_sensor, sensor, text_sensor, time, uart
from esphome.const import CONF_ID

DEPENDENCIES = ["uart", "esp32"]
AUTO_LOAD = ["sensor", "binary_sensor", "text_sensor", "time"]
ns = cg.esphome_ns.namespace("espaltherma_x10a")
X10A = ns.class_("X10A", cg.Component, uart.UARTDevice)
PROFILE = json.loads((Path(__file__).parent / "profile.json").read_text())
TEXT_CONVERTERS = {203, 204, 214, 215, 217, 219, 315, 316}


def default_values():
    duplicates = Counter(row["label"] for row in PROFILE["fields"])
    values = []
    for row in PROFILE["fields"]:
        conv = row["converter"]
        kind = "binary" if 300 <= conv <= 307 else "text" if conv in TEXT_CONVERTERS else "numeric"
        # Match ESPHome's URL-safe display spelling; keep the exact decode label below.
        name = "X10A " + row["label"].replace("/", "⁄")
        if duplicates[row["label"]] > 1:
            name += f" (0x{row['reg']:02X})"
        item = {"type": kind, "name": name, "registry": row["reg"], "label": row["label"],
                "disabled_by_default": not (row["recommended"] and row["primary"])}
        if kind == "numeric":
            item["accuracy_decimals"] = 2 if conv in {118, 119} else 1 if conv in {105, 114, 405, 112} else 0
            item["state_class"] = "measurement"
            if row["type"] == 1:
                item.update(unit_of_measurement="°C", device_class="temperature")
            elif row["type"] == 2:
                item.update(unit_of_measurement="bar", device_class="pressure")
            elif "(A)" in row["label"]:
                item.update(unit_of_measurement="A", device_class="current")
            elif "l/min" in row["label"]:
                item.update(unit_of_measurement="L/min", device_class="volume_flow_rate")
            elif "rps" in row["label"]:
                item.update(unit_of_measurement="Hz", device_class="frequency")
            elif "capacity (kW)" in row["label"]:
                item.update(unit_of_measurement="kW", device_class="power")
        if not (row["recommended"] and row["primary"]):
            item["entity_category"] = "diagnostic"
        values.append(item)
    return values


STAT_NAMES = [
    "Heat Output", "Estimated Input Power", "Estimated COP", "Estimated Heating COP Today", "Estimated DHW COP Today",
    "Heating Heat Today", "DHW Heat Today", "Cooling Heat Today", "Estimated Heating Electricity Today",
    "Estimated DHW Electricity Today", "Estimated Cooling Electricity Today", "Compressor Starts Today",
    "Compressor Starts Last Hour", "Defrosts Today", "Compressor Runtime Today", "Backup Heater Runtime Today",
    "Last Run Duration", "Last Pause Duration",
]
METER_NAMES = ["Heat Produced", "Compressor Hours Heating", "Compressor Hours Cooling", "Compressor Hours DHW",
               "Pump Hours", "Compressor Starts", "Heat Produced Heating", "Heat Produced DHW", "Heat Produced Cooling",
               "Electricity Used", "Electricity Used Heating", "Electricity Used DHW", "Electricity Used Cooling",
               "Electricity Used Backup Heater", "Boiler Hours Heating", "Boiler Hours DHW"]


def default_statistics():
    rows = []
    for i, label in enumerate(STAT_NAMES):
        row = {"index": i, "name": "X10A " + label, "accuracy_decimals": 2, "state_class": "measurement"}
        if i < 2:
            row.update(unit_of_measurement="kW", device_class="power")
        elif 5 <= i <= 10:
            row.update(unit_of_measurement="kWh", device_class="energy", state_class="total_increasing")
        elif 11 <= i <= 13:
            row.update(accuracy_decimals=0, state_class="total_increasing" if i != 12 else "measurement")
        elif i >= 14:
            row.update(unit_of_measurement="min", device_class="duration")
        rows.append(row)
    return rows


def default_meters():
    rows = []
    for i, label in enumerate(METER_NAMES):
        energy = i == 0 or 6 <= i <= 13
        row = {"index": i, "name": "X10A Unit " + label, "accuracy_decimals": 3 if energy else 0,
               "state_class": "total_increasing", "disabled_by_default": i >= 10}
        if energy:
            row.update(unit_of_measurement="kWh", device_class="energy")
        elif i != 5:
            row.update(unit_of_measurement="h", device_class="duration")
        rows.append(row)
    return rows


FIELD = {cv.Required("registry"): cv.hex_uint8_t, cv.Required("label"): cv.string_strict}
VALUE_SCHEMA = cv.typed_schema({
    "numeric": sensor.sensor_schema().extend(FIELD),
    "binary": binary_sensor.binary_sensor_schema().extend(FIELD),
    "text": text_sensor.text_sensor_schema().extend(FIELD),
}, lower=True)


def validate(config):
    known = {(row["reg"], row["label"]): row for row in PROFILE["fields"]}
    seen = set()
    for item in config["values"]:
        key = item["registry"], item["label"]
        if key not in known:
            raise cv.Invalid(f"Value {key} is absent from the pinned beta profile/layout candidates")
        if key in seen:
            raise cv.Invalid(f"Duplicate X10A value {key}")
        seen.add(key)
        conv = known[key]["converter"]
        expected = "binary" if 300 <= conv <= 307 else "text" if conv in TEXT_CONVERTERS else "numeric"
        if item["type"] != expected:
            raise cv.Invalid(f"{key} requires type {expected}")
    if config["stale_after"].total_milliseconds < config["update_interval"].total_milliseconds:
        raise cv.Invalid("stale_after must be at least update_interval")
    for key in ("statistics", "meters"):
        indexes = [row["index"] for row in config[key]]
        if len(set(indexes)) != len(indexes):
            raise cv.Invalid(f"Duplicate {key} index")
    return config


CONFIG_SCHEMA = cv.All(cv.Schema({
    cv.GenerateID(): cv.declare_id(X10A),
    cv.Optional("time_id"): cv.use_id(time.RealTimeClock),
    cv.Optional("enabled", default=True): cv.boolean,
    cv.Optional("automatic_layout", default=True): cv.boolean,
    cv.Optional("power_estimates", default=False): cv.boolean,
    cv.Optional("update_interval", default="30s"): cv.positive_time_period_milliseconds,
    cv.Optional("request_interval", default="500ms"): cv.positive_time_period_milliseconds,
    cv.Optional("timeout", default="300ms"): cv.positive_time_period_milliseconds,
    cv.Optional("stale_after", default="120s"): cv.positive_time_period_milliseconds,
    cv.Optional("voltage", default=230): cv.float_range(min=100, max=300),
    cv.Optional("phases", default=1): cv.one_of(1, 3, int=True),
    cv.Optional("power_factor", default=1): cv.float_range(min=0.1, max=1),
    cv.Optional("auxiliary_watts", default=100): cv.float_range(min=0, max=2000),
    cv.Optional("heater_step_1_kw", default=3): cv.float_range(min=0, max=12),
    cv.Optional("heater_step_2_kw", default=3): cv.float_range(min=0, max=12),
    cv.Optional("values", default=default_values()): cv.All(cv.ensure_list(VALUE_SCHEMA), cv.Length(max=256)),
    cv.Optional("statistics", default=default_statistics()): cv.ensure_list(sensor.sensor_schema().extend({cv.Required("index"): cv.int_range(min=0, max=17)})),
    cv.Optional("meters", default=default_meters()): cv.ensure_list(sensor.sensor_schema().extend({cv.Required("index"): cv.int_range(min=0, max=15)})),
    cv.Optional("online"): binary_sensor.binary_sensor_schema(),
    **{cv.Optional(key): text_sensor.text_sensor_schema() for key in ("status", "identification", "detected_definition", "layout_corrections", "meter_status")},
    **{cv.Optional(key): sensor.sensor_schema(accuracy_decimals=0, state_class="total_increasing") for key in ("failures", "stray_bytes", "echoes", "cycles")},
}).extend(cv.COMPONENT_SCHEMA).extend(uart.UART_DEVICE_SCHEMA), validate)
FINAL_VALIDATE_SCHEMA = uart.final_validate_device_schema(
    "espaltherma_x10a", baud_rate=9600, require_rx=True, require_tx=True,
    data_bits=8, parity="EVEN", stop_bits=1,
)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await uart.register_uart_device(var, config)
    if "time_id" in config:
        clock = await cg.get_variable(config["time_id"])
        cg.add(var.set_clock(clock))
    for key in ("enabled", "automatic_layout", "power_estimates", "voltage", "phases", "power_factor", "auxiliary_watts", "heater_step_1_kw", "heater_step_2_kw"):
        cg.add(getattr(var, f"set_{key}")(config[key]))
    for key in ("update_interval", "request_interval", "timeout", "stale_after"):
        cg.add(getattr(var, f"set_{key}")(config[key].total_milliseconds))
    for item in config["values"]:
        kind = item["type"]
        entity = await {"numeric": sensor.new_sensor, "binary": binary_sensor.new_binary_sensor, "text": text_sensor.new_text_sensor}[kind](item)
        cg.add(getattr(var, f"add_{kind}")(item["registry"], item["label"], entity))
    for key in ("statistics", "meters"):
        for item in config[key]:
            entity = await sensor.new_sensor(item)
            cg.add(getattr(var, f"set_{key}_sensor")(item["index"], entity))
    for key in ("status", "identification", "detected_definition", "layout_corrections", "meter_status"):
        if key in config:
            entity = await text_sensor.new_text_sensor(config[key])
            cg.add(getattr(var, f"set_{key}_sensor")(entity))
    for index, key in enumerate(("failures", "stray_bytes", "echoes", "cycles")):
        if key in config:
            entity = await sensor.new_sensor(config[key])
            cg.add(var.set_diagnostic_sensor(index, entity))
    if "online" in config:
        entity = await binary_sensor.new_binary_sensor(config["online"])
        cg.add(var.set_online_sensor(entity))
