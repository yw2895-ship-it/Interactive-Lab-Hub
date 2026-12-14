"""Control one 9g servo with the vertical axis of a SparkFun Qwiic Joystick.

Servo signal: Raspberry Pi GPIO18 (physical pin 12)
Servo power: external regulated 5 V supply; share ground with the Pi.
"""

import time

from gpiozero import AngularServo
import qwiic_joystick


SERVO_GPIO = 18
MIN_ANGLE = 35
MAX_ANGLE = 145


def clamp(value, low, high):
    return max(low, min(high, value))


joystick = qwiic_joystick.QwiicJoystick()
if not joystick.connected or not joystick.begin():
    raise RuntimeError("Qwiic Joystick was not found at I2C address 0x20")

servo = AngularServo(
    SERVO_GPIO,
    min_angle=MIN_ANGLE,
    max_angle=MAX_ANGLE,
    min_pulse_width=0.0005,
    max_pulse_width=0.0025,
)

# Start centered. Mount the servo horn and cardboard star only after this point.
current_angle = 90.0
servo.angle = current_angle
print("Servo centered at 90 degrees. Move the joystick up/down; Ctrl+C stops.")
time.sleep(1)

try:
    while True:
        raw_y = clamp(float(joystick.vertical), 0.0, 1023.0)
        target_angle = MIN_ANGLE + (raw_y / 1023.0) * (MAX_ANGLE - MIN_ANGLE)

        # Smooth the movement to reduce shaking and sudden mechanical impacts.
        current_angle = current_angle * 0.82 + target_angle * 0.18
        servo.angle = current_angle
        time.sleep(0.02)
except KeyboardInterrupt:
    print("\nStopping servo test.")
finally:
    servo.angle = 90
    time.sleep(0.4)
    servo.detach()

