# YDLIDAR T-Mini Pro Serial Communication Python Scripts

このプロジェクトは、YDLIDAR T-Mini Pro センサーとシリアル通信を行い、ヘルスステータスの取得やスキャンデータの読み取りを行うためのPythonスクリプト群です。コード構成の更新に伴い、半径指定でのフィルタリング機能が追加されました。

## 動作環境

* **Python**: 3.14 以上（`pyproject.toml` の指定に基づく）
* **デバイス**: YDLIDAR T-Mini Pro（PCとUSBシリアル変換器経由で接続されていること）
* **依存ライブラリ**: `pyserial` など

---

## セットアップ手順

プロジェクトの実行に必要なパッケージマネージャー `uv`、または標準の `pip` を使用してセットアップを行います。

### 方法 1: `uv` を使用する場合（推奨）

`uv` がインストールされている場合、以下のコマンドで環境構築と同期を自動で行えます。

```bash
# 依存関係の同期（仮想環境の構築）
uv sync
```

### 方法 2: `venv` と `pip` を使用する場合

標準のPython環境を使用する場合は、手動で仮想環境を作成し、必要なライブラリをインストールします。

```bash
# 仮想環境の作成
python -m venv .venv

# 仮想環境の有効化 (Windows PowerShell)
.venv\Scripts\Activate.ps1

# 仮想環境の有効化 (Mac/Linux)
source .venv/bin/activate

# 依存ライブラリのインストール
pip install pyserial
```

> [!NOTE]
> `pyproject.toml` には `serial` パッケージも記載されていますが、通常 `pyserial` のみで `import serial` が利用可能です。

---

## 事前準備：設定の変更（ポート・検出半径など）

各スクリプトに記述されている設定をご自身の環境に合わせて書き換えてください。

### 1. シリアルポートの設定
PCの接続環境に合わせてシリアルポート名を書き換えます。
* **Windows**: `"COM5"` などのCOMポート番号を指定します。
* **Mac / Linux**: `"/dev/ttyUSB0"` や `"/dev/tty.usbserial-..."` などのパスを指定します。

### 2. 検出対象半径・スキャン時間の設定（フィルタースキャン用）
`scan_filter_by_radius.py` および `scan_filter_by_radius_realtime.py` では、スクリプト上部の設定エリアで変更が可能です。
```python
PORT = "COM5"          # 接続するシリアルポート
BAUDRATE = 230400      # ボーレート
SCAN_TIME = 10         # スキャンを実行する秒数
RADIUS_CM = 10         # 検出対象とする半径（センチメートル単位）
```

---

## 各スクリプトの実行方法

### 1. ヘルスステータスの確認

センサーの各コンポーネント（エンコーダー、レーザーダイオード、ワイヤレス給電など）が正常に動作しているかを確認します。

* **uv を使用する場合:**
  ```bash
  uv run get_version.py
  ```
* **通常のPythonを使用する場合:**
  ```bash
  python get_version.py
  ```

### 2. 全データスキャン（基本）

センサーからスキャンを開始し、5秒間の生のスキャンデータ（距離、反射強度、フラグ）を取得して出力します。

* **uv を使用する場合:**
  ```bash
  uv run scan_all.py
  ```
* **通常のPythonを使用する場合:**
  ```bash
  python scan_all.py
  ```

### 3. 全データスキャン（角度・座標計算付き）

FSA（始点角度）とLSA（終点角度）から各サンプルの正確な角度を算出し、直交座標系 (X, Y) に変換して全点出力します。

* **uv を使用する場合:**
  ```bash
  uv run scan_all_with_angle.py
  ```
* **通常のPythonを使用する場合:**
  ```bash
  python scan_all_with_angle.py
  ```

### 4. 半径指定フィルタースキャン（一括出力）

指定した半径以内（デフォルト: 10cm）に存在する検出点のみを抽出し、スキャン終了時に一括して座標を出力します。

* **uv を使用する場合:**
  ```bash
  uv run scan_filter_by_radius.py
  ```
* **通常のPythonを使用する場合:**
  ```bash
  python scan_filter_by_radius.py
  ```

### 5. 半径指定フィルタースキャン（リアルタイム出力）

指定した半径以内（デフォルト: 10cm）に存在する検出点を、スキャン中にリアルタイムで出力し続けます。

* **uv を使用する場合:**
  ```bash
  uv run scan_filter_by_radius_realtime.py
  ```
* **通常のPythonを使用する場合:**
  ```bash
  python scan_filter_by_radius_realtime.py
  ```

---

## トラブルシューティング

* **シリアルポートが開けないエラー (`SerialException: Permission denied` 等)**
  * ポート名が正しいか、デバイスマネージャー（Windows）や `ls /dev/tty*`（Linux/Mac）で確認してください。
  * Linux環境では、実行ユーザーがシリアルポートへのアクセス権限（`dialout` グループなど）を持っている必要があります。
    ```bash
    sudo usermod -aG dialout $USER
    ```
    （※設定反映にはログアウトまたは再起動が必要です）
  * 別のプログラムやツールが同じシリアルポートをすでに占有していないか確認してください。
