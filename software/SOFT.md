# SOFTWARE

## Libraries

- [analogdevicesinc/max22x88-driver/](https://github.com/analogdevicesinc/max22x88-driver/)

## HBS transmit control

GPIO3 (`P1P2_ENABLE`) connects directly to U15 pin 3. Configure the firmware
for active-low transmit enable: drive LOW to transmit and HIGH to disable the
transmitter. Initialize the output latch HIGH before enabling the GPIO output.
R11 (20 kΩ) pulls the input up to 3.3 V while the GPIO is high impedance during reset.
The previous Q6 inverter and its R54/R55 base resistors have been removed;
firmware written for the former HIGH-to-enable convention must invert its
control polarity. No firmware implementation is currently included here.

## Pump relay

GPIO22 HIGH energizes onboard K1 through Q4; LOW releases it. Set the latch
LOW before enabling the output. R50 holds the MOSFET gate LOW during reset.
WITA Delta MIDI 40 manual §2.9 requires **at least 60 seconds OFF before
reactivation**. Implement a monotonic restart lockout after every OFF edge
and a fresh 60-second lockout at boot/reset, when prior pump state is unknown.
Coil-supply interruptions at J11 are not sensed: GPIO22 remaining HIGH can
reclose K1 as 5 V returns. Ensure a full minute OFF after such interruptions;
a guaranteed automatic interlock would require additional supply sensing or
a hardware timer. No firmware implementation is currently included here.

See [pump relay hardware](../hardware/altherma/PUMP-RELAY.md) for connections,
power, external protection and remaining validation. J12's PWM circuit is
unchanged; confirm whether the pump has the optional WITA PWM module fitted.
