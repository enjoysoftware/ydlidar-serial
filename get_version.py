import serial
import struct

from config import load_serial_config


class TMiniPlus:

    HEADER = b"\xA5\x5A"

    def __init__(self, port, baudrate=230400):
        self.ser = serial.Serial(
            port=port,
            baudrate=baudrate,
            timeout=1
        )

    def send_command(self, cmd):
        self.ser.write(bytes([0xA5, cmd]))

    def read_response(self):

        # ヘッダ探索
        while True:
            if self.ser.read(2) == self.HEADER:
                break

        # Length + Mode
        length_mode = struct.unpack("<I", self.ser.read(4))[0]

        length = length_mode & 0x3FFFFFFF
        mode = (length_mode >> 30) & 0x03

        type_code = self.ser.read(1)[0]

        payload = self.ser.read(length)

        return {
            "length": length,
            "mode": mode,
            "type": type_code,
            "payload": payload
        }

    def get_health(self):

        self.send_command(0x92)

        packet = self.read_response()

        if packet["type"] != 0x06:
            raise RuntimeError("Health Statusではありません")

        payload = packet["payload"]

        status = payload[0]
        error_code = struct.unpack("<H", payload[1:3])[0]

        return status, error_code


def decode_status(status):

    items = {
        "Sensor": bool(status & (1 << 0)),
        "Encoder": bool(status & (1 << 1)),
        "Wireless Power": bool(status & (1 << 2)),
        "PD": bool(status & (1 << 3)),
        "LD": bool(status & (1 << 4)),
        "Data": bool(status & (1 << 5)),
    }

    return items


if __name__ == "__main__":

    port, baudrate = load_serial_config()
    lidar = TMiniPlus(port, baudrate)

    status, error = lidar.get_health()

    print("===== T-Mini Plus Status =====")
    print(f"Status Code : 0x{status:02X}")
    print(f"Error Code  : 0x{error:04X}")
    print()

    decoded = decode_status(status)

    for name, abnormal in decoded.items():
        print(f"{name:15}: {'ERROR' if abnormal else 'OK'}")