import time
import serial
import math
from collections import deque
from pyqtgraph.Qt import QtCore, QtWidgets
import pyqtgraph as pg

N = 128

# حساب معاملات نافذة هانينغ مسبقاً
HANNING_WINDOW = [0.5 * (1 - math.cos((2 * math.pi * n) / (N - 1))) for n in range(N)]

# 1. إعداد التطبيق والألوان
app = QtWidgets.QApplication([])
pg.setConfigOption('background', 'w')
pg.setConfigOption('foreground', 'k')

# --- النافذة المنبثقة الأولى: الإشارة الزمنية ---
win_time = pg.GraphicsLayoutWidget(show=True, title="النافذة 1: الإشارة في نطاق الزمن")
win_time.resize(650, 450)
win_time.move(50, 100)
plot_time = win_time.addPlot(title="الإشارة الصوتية متمركزة حول الصفر (محور ثابت)")
plot_time.showGrid(x=True, y=True)

# تثبيت حدود المحاور لمنع اهتزاز الصفر وتغيير المقياس
plot_time.setXRange(0, N)
plot_time.setYRange(-50, 50)  # عدل هذا الرقم حسب قوة صوتك (مثلاً -512 إلى 512)

curve_time = plot_time.plot(pen=pg.mkPen(color='b', width=1.5))

# --- النافذة المنبثقة الثانية: الجزء الحقيقي من الترددات ---
win_real = pg.GraphicsLayoutWidget(show=True, title="النافذة 2: الجزء الحقيقي (Real Part)")
win_real.resize(650, 450)
win_real.move(730, 100)
plot_real = win_real.addPlot(title="الجزء الحقيقي (محور ثابت)")
plot_real.showGrid(x=True, y=True)

# تثبيت حدود المحاور للنافذة الثانية
plot_real.setXRange(0, N // 2)
plot_real.setYRange(-200, 200)  # عدل هذا الرقم إذا خرجت القمم خارج الشاشة

curve_real = plot_real.plot(pen=pg.mkPen(color='r', width=1.5))

# 2. إعداد الذاكرة المؤقتة ومنفذ السيريال
data_buffer = deque(maxlen=N)
ser = serial.Serial('COM3', 115200, timeout=0.1)
time.sleep(2)
ser.reset_input_buffer()

# دالة لحساب الجزء الحقيقي مع تطبيق نافذة هانينغ
def manual_dft_real_only(centered_signal):
    windowed_signal = [centered_signal[n] * HANNING_WINDOW[n] for n in range(N)]
    
    real_values = []
    for k in range(N // 2):
        real_part = 0.0
        for n in range(N):
            angle = (2 * math.pi * k * n) / N
            real_part += windowed_signal[n] * math.cos(angle)
        real_values.append(real_part)
    return real_values

# 3. دالة القراءة وتحديث الرسم
def update():
    try:
        while ser.in_waiting > 0:
            line = ser.readline().decode('utf-8', errors='ignore').rstrip()
            if line:
                try:
                    data_int = int(line)
                    data_buffer.append(data_int)
                except ValueError:
                    pass

        if len(data_buffer) == N:
            signal_list = list(data_buffer)
            
            # إزالة الإزاحة المستمرة
            mean_val = sum(signal_list) / N
            centered_signal = [x - mean_val for x in signal_list]
            
            # تحديث الرسومات
            curve_time.setData(centered_signal)
            real_fft_values = manual_dft_real_only(centered_signal)
            curve_real.setData(real_fft_values)
            
    except Exception as e:
        print(f"Error: {e}")

# 4. تشغيل المؤقت
timer = QtCore.QTimer()
timer.timeout.connect(update)
timer.start(20)

# 5. تشغيل التطبيق
try:
    app.exec()
finally:
    ser.close()
    print("تم إغلاق منفذ السيريال بنجاح.")
