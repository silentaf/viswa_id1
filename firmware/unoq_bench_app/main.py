# The bench test runs entirely on the microcontroller; its results are on the serial monitor
# (App Lab monitor, or `arduino-app-cli monitor` over SSH). The Linux side only keeps the app alive.
import time

try:
    from arduino.app_utils import App
    App.run(user_loop=lambda: time.sleep(1))
except ImportError:
    while True:
        time.sleep(1)
