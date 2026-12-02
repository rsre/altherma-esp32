# SOFTWARE

## Libraries

- [analogdevicesinc/max22x88-driver/](https://github.com/analogdevicesinc/max22x88-driver/)

## HBS pin assignment

Use ESP32 GPIO numbers in firmware: TX = GPIO1 (module pad 13),
RX = GPIO6 (module pad 15), enable = GPIO0 (module pad 12).

## HBS transmit control

GPIO0 (`P1P2_ENABLE`) connects directly to U5 pin 3. Configure the firmware
for active-low transmit enable: drive LOW to transmit and HIGH to disable the
transmitter. Initialize the output latch HIGH before enabling the GPIO output.
R11 (20 kΩ) pulls the input up to 3.3 V while the GPIO is high impedance during reset.
The previous Q6 inverter and its R54/R55 base resistors have been removed;
firmware written for the former HIGH-to-enable convention must invert its
control polarity. U5 directly drives U2 DIN/RST. The added hardware guard
has been removed; the active-low GPIO0 convention remains unchanged.
No firmware implementation is currently included here.

## Scope

Control and telemetry use the Daikin P1/P2 and X10A interfaces. GPIO20,
GPIO21 and GPIO22 are unused; external pump control and temperature sensor
support are removed. Firmware installation uses the J3 UART0 header.
