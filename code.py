import board
import busio
import time
import adafruit_vl53l4cd
import usb_hid
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keycode import Keycode

class AlgoState:
    UNKNOWN = 0
    DOWN = 1
    UP = 2


class Algo:
    DEFAULT_WINDOW_SIZE = 100
    DEFAULT_DOWN_LIMIT = 25.0

    def __init__(self, window_size=None, down_limit=None):
        self.window_size = window_size or self.DEFAULT_WINDOW_SIZE
        self.down_limit = down_limit or self.DEFAULT_DOWN_LIMIT
        self.count = 0
        self.last_avg = None
        self.values = []
        self.state = AlgoState.UNKNOWN

    def predict(self, new_val):
        """Process a new value and return True if the state just changed."""
        previous_state = self.state
        self._add_value(new_val)
        self._update_state()
        return previous_state != self.state and previous_state != AlgoState.UNKNOWN

    def _add_value(self, value):
        """Add a new value to the sliding window."""
        self.values.append(value)
        if len(self.values) > self.window_size:
            self.values.pop(0)

        self.count += 1
        if self.count >= self.window_size:
            self.count = 0

    def _calculate_average(self):
        """Calculate the average of the current window."""
        return sum(self.values) / len(self.values)

    def _update_state(self):
        """Update the algorithm state based on current average."""
        if self.count != 0:
            return

        current_avg = self._calculate_average()

        print(current_avg, self.state)
        if self.last_avg is None:
            self.last_avg = current_avg
            return

        if current_avg < self.down_limit and self.last_avg < self.down_limit:
            self.state = AlgoState.DOWN
        elif current_avg > self.down_limit and self.last_avg > self.down_limit:
            self.state = AlgoState.UP

        self.last_avg = current_avg


#i2c = board.I2C()  # uses board.SCL and board.SDA
#i2c = board.STEMMA_I2C()  # For using the built-in STEMMA QT connector on a microcontroller
i2c = busio.I2C(board.GP9, board.GP8)

kbd = Keyboard(usb_hid.devices)

vl53 = adafruit_vl53l4cd.VL53L4CD(i2c)

vl53.inter_measurement = 0
vl53.timing_budget = 20

print("VL53L4CD Plotter.")
print("--------------------")
model_id, module_type = vl53.model_info
print(f"Model ID: 0x{model_id:0X}")
print(f"Module Type: 0x{module_type:0X}")
print(f"Timing Budget: {vl53.timing_budget}")
print(f"Inter-Measurement: {vl53.inter_measurement}")
print("--------------------")

vl53.start_ranging()
alg = Algo()
while True:
    while not vl53.data_ready:
        pass
    vl53.clear_interrupt()
    dist = vl53.distance

    if alg.predict(dist):
        if alg.state == AlgoState.DOWN:
            kbd.press(Keycode.ENTER)
            time.sleep(.09)
            kbd.release(Keycode.ENTER)
            print(f"State changed to {alg.state}")
