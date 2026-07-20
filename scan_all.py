import serial
import struct
import time

from config import load_serial_config


class TMiniPlus:

    def __init__(self, port="/dev/ttyUSB0", baudrate=230400):
        self.ser = serial.Serial(
            port=port,
            baudrate=baudrate,
            timeout=1
        )

    def send_command(self, cmd):
        self.ser.write(bytes([0xA5, cmd]))

    def start_scan(self):

        self.send_command(0x60)

        # Scan Response Header
        header = self.ser.read(7)

        if len(header) != 7:
            raise RuntimeError("Scan start failed")

        if header[:2] != b"\xA5\x5A":
            raise RuntimeError("Invalid response")

        print("Scan Started")

    def stop_scan(self):

        self.send_command(0x65)
        print("Scan Stopped")

    def read_packet(self):

        while True:

            if self.ser.read(2) == b"\xAA\x55":
                break

        ct = self.ser.read(1)[0]
        lsn = self.ser.read(1)[0]

        fsa = struct.unpack("<H", self.ser.read(2))[0]
        lsa = struct.unpack("<H", self.ser.read(2))[0]
        cs = struct.unpack("<H", self.ser.read(2))[0]

        samples = []

        for _ in range(lsn):

            s = self.ser.read(3)

            intensity = s[0]

            flag = s[1] & 0x03

            distance = ((s[2] << 6) | (s[1] >> 2))

            samples.append({
                "distance": distance,
                "intensity": intensity,
                "flag": flag
            })

        return {
            "ct": ct,
            "lsn": lsn,
            "samples": samples
        }


if __name__ == "__main__":

    port, baudrate = load_serial_config()
    lidar = TMiniPlus(port, baudrate)

    lidar.start_scan()

    start = time.time()

    while time.time() - start < 5:

        packet = lidar.read_packet()

        print("--------------------------------")

        print("Packet Type :", "Start" if packet["ct"] & 0x01 else "Normal")
        print("Points      :", packet["lsn"])

        for p in packet["samples"][:5]:

            print(
                f"Distance={p['distance']:5d} mm   "
                f"Intensity={p['intensity']:3d}   "
                f"Flag={p['flag']}"
            )

    lidar.stop_scan()