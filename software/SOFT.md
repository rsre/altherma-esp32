# SOFTWARE

## Libraries

- [analogdevicesinc/max22x88-driver/](https://github.com/analogdevicesinc/max22x88-driver/)

## HBS pin assignment

The P1/P2 target bitrate is **57.6 kbit/s (57600 bit/s)**. Configure the HBS
driver for that target; UART0 firmware-installation baud is independent.

Use ESP32 GPIO numbers in firmware: TX = GPIO1 (module pad 13),
RX = GPIO6 (module pad 15), enable = GPIO0 (module pad 12).

## HBS transmit control

GPIO0 (`P1P2_ENABLE`) connects directly to U2 RST (pin 3). Configure the firmware
for active-low transmit enable: drive LOW to transmit and HIGH to disable the
transmitter. Initialize the output latch HIGH before enabling the GPIO output.
R11 (20 kΩ) pulls the input up to 3.3 V while +3V3 is valid and the GPIO is high impedance during reset.
GPIO1 directly drives U2 DIN (pin 2). GPIO6 reads U2 DOUT (pin 1),
with R10 (4.7 kΩ) pulling the open-drain output up to +3V3.
JP1 switches controller power; it does not disconnect these signal pins.
No firmware implementation is currently included here.
Hardware and firmware changes are recorded in [CHANGELOG.md](../CHANGELOG.md).

## Scope

Control and telemetry use the Daikin P1/P2 and X10A interfaces. Firmware installation uses the J3 UART header.
