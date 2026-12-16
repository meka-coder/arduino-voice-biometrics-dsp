import time
import threading
import serial
import numpy as np
from collections import deque
from pyqtgraph.Qt import QtCore, QtWidgets
import pyqtgraph as pg

# 1. Setup Non-Blocking Serial Communication on COM3
ser = serial.Serial('COM3', 115200, timeout=0)
time.sleep(2)
ser.reset_input_buffer()

# 2. Parameters & Thread-Safe Buffers
N = 128
Fs = 500
f_axis = np.arange(0, N // 2) * (Fs / N)

t_buf = deque(maxlen=1500)
y_time_buf = deque(maxlen=1500)
y_fft_buf = deque(maxlen=N)
data_lock = threading.Lock()
is_running = True

start_time = time.time()

# 3. Background Thread for Continuous Serial Reading
def read_serial_continuously():
    global is_running
    leftover = ""
    while is_running:
        try:
            raw_bytes = ser.read(ser.in_waiting or 1)
            if raw_bytes:
                raw_chunk = leftover + raw_bytes.decode('utf-8', errors='ignore')
                lines = raw_chunk.split('\n')
                leftover = lines[-1]
                complete_lines = lines[:-1]
                
                current_t = time.time() - start_time
                with data_lock:
                    num_lines = len(complete_lines)
                    for i, line in enumerate(complete_lines):
                        line = line.strip()
                        if line:
                            try:
                                val = float(line)
                                t_sample = current_t - (num_lines - 1 - i) * (1.0 / Fs)
                                t_buf.append(t_sample)
                                y_time_buf.append(val)
                                y_fft_buf.append(val)
                            except ValueError:
                                pass
            else:
                time.sleep(0.002)
        except Exception:
            break

reader_thread = threading.Thread(target=read_serial_continuously, daemon=True)
reader_thread.start()

# 4. Initialize PyQtGraph Application (Two Separate Windows)
app = QtWidgets.QApplication([])
pg.setConfigOption('background', 'w')
pg.setConfigOption('foreground', 'k')

# Window 1: Original Sound Wave in Time Domain
win1 = pg.PlotWidget(title="1. Continuous Sound Wave Over Time (40 - 60)")
win1.setWindowTitle("Window 1: Time Domain (40 - 60)")
win1.setYRange(40, 60)
win1.disableAutoRange()
win1.setLabel('left', 'Signal Level (40 - 60)')
win1.setLabel('bottom', 'Elapsed Time (seconds)')
win1.showGrid(x=True, y=True)
win1.resize(600, 400)
win1.move(50, 150)
curve_orig = win1.plot(pen=pg.mkPen('b', width=2), clipToView=True)
win1.show()

# Window 2: Signed Fourier Transform
win2 = pg.PlotWidget(title="2. Continuous Fourier Transform (Signed Real Amplitude)")
win2.setWindowTitle("Window 2: Signed FFT Amplitude")
win2.setXRange(0, Fs / 2)
win2.setYRange(-3, 3)
win2.disableAutoRange()
win2.setLabel('left', 'Amplitude Re{X(f)}')
win2.setLabel('bottom', 'Frequency (Hz)')
win2.showGrid(x=True, y=True)
win2.resize(600, 400)
win2.move(680, 150)
curve_fft = win2.plot(f_axis, np.zeros(N // 2), pen=pg.mkPen('r', width=2))
win2.show()

# 5. Fast GUI Update Loop
def update_plots():
    global is_running
    if not win1.isVisible() or not win2.isVisible():
        is_running = False
        timer.stop()
        if ser.is_open:
            ser.close()
        app.quit()
        return

    with data_lock:
        if len(t_buf) == 0:
            return
        t_arr = np.array(t_buf)
        y_arr_time = np.array(y_time_buf)
        fft_ready = (len(y_fft_buf) == N)
        if fft_ready:
            y_arr_fft = np.array(y_fft_buf)

    # Update Window 1
    curve_orig.setData(t_arr, y_arr_time)
    current_t = t_arr[-1]
    win1.setXRange(max(0, current_t - 3), max(3, current_t), padding=0)

    # Update Window 2
    if fft_ready:
        y_ac = y_arr_fft - np.mean(y_arr_fft)
        Y_real = np.real(np.fft.fft(y_ac)) / (N / 2)
        curve_fft.setData(f_axis, Y_real[:N // 2])

timer = QtCore.QTimer()
timer.timeout.connect(update_plots)
timer.start(20)

try:
    app.exec_()
finally:
    is_running = False
    if ser.is_open:
        ser.close()
                