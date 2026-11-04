# test_rumble.py
import pygame
from time import sleep

pygame.init()
pygame.joystick.init()

gamepad = pygame.joystick.Joystick(0)
gamepad.init()

print("Gamepad:", gamepad.get_name())

try:
    print("Vibration einschalten")

    result = gamepad.rumble(1.0, 1.0, 3000)

    print("Rumble unterstützt:", result)

    sleep(3)

    gamepad.stop_rumble()

except (pygame.error, AttributeError) as e:
    print("Fehler:", e)

finally:
    pygame.quit()
