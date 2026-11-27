# Altherma ESP32 control

## Features

- ESP32 C3 for control.
    https://es.aliexpress.com/item/1005007785809540.html
    https://es.aliexpress.com/item/1005009157602185.html
- Uses [Analog Devices MAX22088](https://www.analog.com/en/products/max22088.html).
- Connects also on port X10A for extra information.

- 5 pin JST EH 2.5mm connector for X10A.
- 3 extra connectors for external relays for J1 wired thermostat and SG1 and SG2 contacts for smart grid.
- 3 extra DS18B20 temperature sensors in case you want to monitor an external inertia tank. (tank input, tank output, room).
- extra relay or PWM to handle external pump.

## Notes

- Serial port x10A is TTL 5V and ESP32 is 3V3, so a level shifter is needed.
- ESPHome might be an option for firmware.

## References

### P1P2

- [Greg Davill Daikin ESP32 WiFi controller](https://gregdavill.com/posts/daikin-esp-001/)
- [budulinek/arduino-altherma-controller](https://github.com/budulinek/arduino-altherma-controller)
- [Arnold-n/P1P2MQTT](https://github.com/Arnold-n/P1P2MQTT)

### X10A

- [raomin/ESPAltherma](https://github.com/raomin/ESPAltherma)
