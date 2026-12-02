# SOFTWARE

## Libraries

- [analogdevicesinc/max22x88-driver/](https://github.com/analogdevicesinc/max22x88-driver/)

## HBS transmit control

GPIO3 (`P1P2_ENABLE`) connects directly to U5 pin 3. Configure the firmware
for active-low transmit enable: drive LOW to transmit and HIGH to disable the
transmitter. Initialize the output latch HIGH before enabling the GPIO output.
R11 (20 kΩ) pulls the input up to 3.3 V while the GPIO is high impedance during reset.
The previous Q6 inverter and its R54/R55 base resistors have been removed;
firmware written for the former HIGH-to-enable convention must invert its
control polarity. U7/U8 gate DIN/RST until +3V3 is valid and ESP_EN is released; CT is open
for a 20 ms typical recovery delay. This hardware guard does not change the
active-low GPIO3 convention or replace the required safe initialization.
No firmware implementation is currently included here.

## Scope

Control and telemetry use the Daikin P1/P2 and X10A interfaces. GPIO20,
GPIO21 and GPIO22 are unused; external pump control and temperature sensor
support are removed. Firmware installation uses the J3 UART0 header.
