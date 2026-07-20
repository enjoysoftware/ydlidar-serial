import math
import struct
import time

import serial

from config import load_serial_config
# 指定した半径内に遮った物体の直交座標を求める
# 現在、鏡面反射の判定をノイズとはみなさず判定に入れています。必要であれば除去してちょうだい

#=============================
# 設定
#=============================

# シリアルポート・ボーレートは config.toml から読み込む
PORT, BAUDRATE = load_serial_config()

SCAN_TIME = 100             # [s]これだけの長さの間スキャンを行う

RADIUS_CM = 40             # ←検出対象半径です。ここを書き換える
RADIUS_MM = RADIUS_CM * 10


class TMiniPlus:

    def __init__(self, port, baudrate):
        self.ser = serial.Serial(
            port=port,
            baudrate=baudrate,
            timeout=1
        )

    def send_command(self, cmd):
        self.ser.write(bytes([0xA5, cmd]))

    def start_scan(self):

        # 前回の実行が強制終了していると本体はスキャン中のまま。
        # 停止させてから溜まったデータを捨てないと応答ヘッダを読み違える
        self.send_command(0x65)
        time.sleep(0.1)
        self.ser.reset_input_buffer()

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

    def close(self):

        self.ser.close()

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
            (start_angle + step * i) % 360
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

            s = self.ser.read(3)

            intensity = s[0]

            flag = s[1] & 0x03

            distance = (s[2] << 6) | (s[1] >> 2)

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

        return samples


def main():

    lidar = TMiniPlus(PORT, BAUDRATE)

    lidar.start_scan()

    detected_points = []

    start = time.time()

    try:

        while time.time() - start < SCAN_TIME:

            samples = lidar.read_packet()

            for p in samples:

                # 無効データ除去
                if p["distance"] == 0:
                    continue

                # ノイズ除去
                if p["flag"] == 3: # 鏡面反射を無効にするには2,外乱光を無効にするには3をifに入れる
                    continue

                # 半径以内のみ保存
                if p["distance"] <= RADIUS_MM:
                    # 出力
                    print(f"angle={p['angle']:7.2f}°  x={p['x']:8.1f} mm  y={p['y']:8.1f} mm")
                    detected_points.append(
                        (
                            p["x"],
                            p["y"]
                        )
                    )

    except KeyboardInterrupt:
        print()
        print("Interrupted")

    finally:
        lidar.stop_scan()
        lidar.close()

    print()
    print("===================================")
    print(f"Radius : {RADIUS_CM} cm")
    print(f"Detected Points : {len(detected_points)}")
    print("===================================")


if __name__ == "__main__":
    main()