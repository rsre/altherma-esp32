import esphome.codegen as cg
import esphome.config_validation as cv
from esphome import pins
from esphome.components import binary_sensor, esp32, number, sensor, switch, text_sensor
from esphome.const import CONF_ID

DEPENDENCIES = ["esp32"]
AUTO_LOAD = ["homebus", "sensor", "binary_sensor", "number", "switch", "text_sensor"]
ns = cg.esphome_ns.namespace("daikin_altherma")
Altherma = ns.class_("Altherma", cg.Component)
ParameterSwitch = ns.class_("ParameterSwitch", switch.Switch)
ParameterNumber = ns.class_("ParameterNumber", number.Number)

MEASUREMENTS = [
    "room_wall_temperature", "leaving_water_temperature", "dhw_temperature",
    "outdoor_temperature", "return_water_temperature", "mid_water_temperature",
    "refrigerant_temperature", "room_temperature", "filtered_outdoor_temperature",
    "water_flow",
]
STATUS = ["compressor_running", "circulation_pump_running", "defrost_active"]

PARAMETER_SCHEMA = cv.Schema({
    cv.Required("parameter_id"): cv.int_range(min=0, max=65534),
    cv.Required("feedback_parameter_id"): cv.int_range(min=0, max=65534),
})
SWITCH_SCHEMA = switch.switch_schema(ParameterSwitch).extend(PARAMETER_SCHEMA)
NUMBER_SCHEMA = number.number_schema(ParameterNumber, unit_of_measurement="°C").extend(PARAMETER_SCHEMA).extend({
    cv.Required("min_value"): cv.float_range(min=0, max=100),
    cv.Required("max_value"): cv.float_range(min=0, max=100),
    cv.Optional("step", default=0.5): cv.positive_float,
})


def validate_parameters(config):
    total = len(config["switches"]) + len(config["numbers"])
    if total > 16:
        raise cv.Invalid("At most 16 parameter controls are supported")
    for key in ("switches", "numbers"):
        for field in ("parameter_id", "feedback_parameter_id"):
            ids = [item[field] for item in config[key]]
            if len(ids) != len(set(ids)):
                raise cv.Invalid(f"Duplicate {field} in {key}")
    for item in config["numbers"]:
        if item["min_value"] >= item["max_value"]:
            raise cv.Invalid("Number min_value must be less than max_value")
        if item["step"] > item["max_value"] - item["min_value"]:
            raise cv.Invalid("Number step exceeds its range")
        for key in ("min_value", "max_value", "step"):
            if abs(item[key] * 10 - round(item[key] * 10)) > 1e-5:
                raise cv.Invalid("Parameter temperatures use tenths of a degree")
    return config


CONFIG_SCHEMA = cv.All(cv.Schema({
    cv.GenerateID(): cv.declare_id(Altherma),
    cv.Optional("model", default="EAVX16S23DJ6V7"): cv.string_strict,
    cv.Optional("rx_pin", default=6): pins.internal_gpio_input_pin_number,
    cv.Optional("tx_pin", default=1): pins.internal_gpio_output_pin_number,
    cv.Optional("enable_pin", default=0): pins.internal_gpio_output_pin_number,
    cv.Optional("bit_rate", default=9600): cv.one_of(9600, int=True),
    cv.Optional("enable_control", default=False): cv.boolean,
    cv.Optional("switches", default=[]): cv.ensure_list(SWITCH_SCHEMA),
    cv.Optional("numbers", default=[]): cv.ensure_list(NUMBER_SCHEMA),
    cv.Optional("control_ready"): binary_sensor.binary_sensor_schema(),
    cv.Optional("control_fault"): binary_sensor.binary_sensor_schema(device_class="problem"),
    cv.Optional("bus_status"): text_sensor.text_sensor_schema(),
    **{cv.Optional(key): sensor.sensor_schema(
        unit_of_measurement="°C", device_class="temperature", accuracy_decimals=2,
        state_class="measurement",
    ) for key in MEASUREMENTS[:-1]},
    cv.Optional("water_flow"): sensor.sensor_schema(
        unit_of_measurement="L/min", accuracy_decimals=1, state_class="measurement",
    ),
    **{cv.Optional(key): binary_sensor.binary_sensor_schema() for key in STATUS},
}).extend(cv.COMPONENT_SCHEMA), validate_parameters)


async def to_code(config):
    esp32.include_builtin_idf_component("esp_driver_rmt")
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    cg.add(var.set_model(config["model"]))
    for key in ("rx_pin", "tx_pin", "enable_pin", "bit_rate", "enable_control"):
        cg.add(getattr(var, f"set_{key}")(config[key]))
    for index, key in enumerate(MEASUREMENTS):
        if key in config:
            entity = await sensor.new_sensor(config[key])
            cg.add(var.set_measurement_sensor(index, entity))
    for index, key in enumerate(STATUS):
        if key in config:
            entity = await binary_sensor.new_binary_sensor(config[key])
            cg.add(var.set_status_sensor(index, entity))
    for key in ("control_ready", "control_fault"):
        if key in config:
            entity = await binary_sensor.new_binary_sensor(config[key])
            cg.add(getattr(var, f"set_{key}_sensor")(entity))
    if "bus_status" in config:
        entity = await text_sensor.new_text_sensor(config["bus_status"])
        cg.add(var.set_bus_status_sensor(entity))
    for item in config["switches"]:
        entity = await switch.new_switch(item)
        cg.add(var.add_switch(entity, item["parameter_id"], item["feedback_parameter_id"]))
    for item in config["numbers"]:
        entity = await number.new_number(item, min_value=item["min_value"],
                                         max_value=item["max_value"], step=item["step"])
        cg.add(var.add_number(entity, item["parameter_id"], item["feedback_parameter_id"],
                             round(item["min_value"] * 10), round(item["max_value"] * 10)))
