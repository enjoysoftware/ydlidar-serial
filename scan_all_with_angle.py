import math
import struct
import time

import serial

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

        header = self.ser.read(7)

        if len(header) != 7:
            raise RuntimeError("Scan start failed")

        if header[:2] != b"\xA5\x5A":
            raise RuntimeError("Invalid response")

        print("Scan Started")

    def stop_scan(self):

        self.send_command(0x65)
        print("Scan Stopped")

    @staticmethod
    def calculate_angles(fsa, lsa, lsn):

        start_angle = (fsa >> 1) / 64.0
        end_angle = (lsa >> 1) / 64.0

        diff = end_angle - start_angle

        if diff < 0:
            diff += 360.0

        if lsn == 1:
            return [start_angle]

        step = diff / (lsn - 1)

        return [
            (start_angle + step * i) % 360.0
            for i in range(lsn)
        ]

    def read_packet(self):

        while True:

            if self.ser.read(2) == b"\xAA\x55":
                break

        ct = self.ser.read(1)[0]
        lsn = self.ser.read(1)[0]

        fsa = struct.unpack("<H", self.ser.read(2))[0]
        lsa = struct.unpack("<H", self.ser.read(2))[0]

        checksum = struct.unpack("<H", self.ser.read(2))[0]

        angles = self.calculate_angles(fsa, lsa, lsn)

        samples = []

        for i in range(lsn):

            data = self.ser.read(3)

            intensity = data[0]

            flag = data[1] & 0x03

            distance = (data[2] << 6) | (data[1] >> 2)

            angle = angles[i]

            x = distance * math.cos(math.radians(angle))
            y = distance * math.sin(math.radians(angle))

            samples.append({
                "angle": angle,
                "distance": distance,
                "intensity": intensity,
                "flag": flag,
                "x": x,
                "y": y
            })

        return {
            "ct": ct,
            "lsn": lsn,
            "start_angle": angles[0],
            "end_angle": angles[-1],
            "checksum": checksum,
            "samples": samples
        }


def main():

    port, baudrate = load_serial_config()
    lidar = TMiniPlus(port, baudrate)

    lidar.start_scan()

    start_time = time.time()

    while time.time() - start_time < 5:

        packet = lidar.read_packet()

        print("=" * 70)

        if packet["ct"] & 0x01:
            print("Start Packet")
        else:
            print("Normal Packet")

        print(f"Start Angle : {packet['start_angle']:.2f}°")
        print(f"End Angle   : {packet['end_angle']:.2f}°")
        print(f"Point Count : {packet['lsn']}")

        print()

        print(
            f"{'Angle':>8} "
            f"{'Dist(mm)':>10} "
            f"{'Intensity':>10} "
            f"{'Flag':>6} "
            f"{'X(mm)':>12} "
            f"{'Y(mm)':>12}"
        )

        for p in packet["samples"]:

            print(
                f"{p['angle']:8.2f} "
                f"{p['distance']:10d} "
                f"{p['intensity']:10d} "
                f"{p['flag']:6d} "
                f"{p['x']:12.1f} "
                f"{p['y']:12.1f}"
            )

    lidar.stop_scan()


if __name__ == "__main__":
    main()