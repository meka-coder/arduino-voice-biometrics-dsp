import os
import time
import serial
import numpy as np
from scipy.signal import windows

# 1. Check if the saved voiceprint file exists
if not os.path.exists("my_voiceprint.npy"):
    print("Error: 'my_voiceprint.npy' not found! Run 'voiceprint.py' first to register your voice.")
    exit()

saved_voiceprint = np.load("my_voiceprint.npy")

# 2. Setup Serial Connection with Arduino UNO on COM3
ser = serial.Serial('COM3', 115200, timeout=1)
time.sleep(2)
ser.reset_input_buffer()

Fs = 2000  # Sampling frequency (Hz) matching delayMicroseconds(500)
record_seconds = 4
total_samples = Fs * record_seconds

print("=========================================")
print("     VOICE AUTHENTICATION SYSTEM         ")
print("=========================================")
input("Press ENTER and speak for 4 seconds to verify identity...")

print("\n[Listening...] Speak now!")
raw_samples = []

while len(raw_samples) < total_samples:
    if ser.in_waiting > 0:
        line = ser.readline().decode('utf-8', errors='ignore').strip()
        if line:
            try:
                raw_samples.append(float(line))
            except ValueError:
                pass

ser.close()
print("[Done!] Analyzing voice signature...\n")

# 3. Extract Features from the New Recording
signal = np.array(raw_samples)
signal_ac = signal - np.mean(signal)

frame_size = 256
hop_size = 128
energy_threshold = np.std(signal_ac) * 0.8

f0_list, centroid_list, bandwidth_list, zcr_list = [], [], [], []
freqs = np.fft.rfftfreq(frame_size, d=1.0/Fs)
hanning_win = windows.hann(frame_size)

for i in range(0, len(signal_ac) - frame_size, hop_size):
    frame = signal_ac[i : i + frame_size]
    if np.std(frame) > energy_threshold:
        windowed_frame = frame * hanning_win
        mag = np.abs(np.fft.rfft(windowed_frame))
        mag_sum = np.sum(mag) + 1e-10
        
        valid_idx = np.where((freqs >= 75) & (freqs <= 350))[0]
        peak_idx = valid_idx[np.argmax(mag[valid_idx])]
        f0_list.append(freqs[peak_idx])
        
        centroid = np.sum(freqs * mag) / mag_sum
        centroid_list.append(centroid)
        
        bandwidth = np.sqrt(np.sum(((freqs - centroid) ** 2) * mag) / mag_sum)
        bandwidth_list.append(bandwidth)
        
        zcr = np.mean(np.abs(np.diff(np.sign(frame)))) / 2.0
        zcr_list.append(zcr)

if len(f0_list) == 0:
    print("Error: No clear voice detected! Please try again.")
    exit()

new_voiceprint = np.array([
    np.median(f0_list),
    np.mean(centroid_list),
    np.mean(bandwidth_list),
    np.mean(zcr_list)
])

# 4. Calculate Weighted Similarity Score (%)
# Normalize differences relative to the saved voiceprint values
relative_errors = np.abs(saved_voiceprint - new_voiceprint) / (saved_voiceprint + 1e-10)

# Weights: Pitch (40%), Centroid (30%), Bandwidth (20%), ZCR (10%)
weights = np.array([0.40, 0.30, 0.20, 0.10])
weighted_error = np.sum(relative_errors * weights)

# Convert error to a 0% - 100% similarity score
similarity_score = max(0.0, (1.0 - weighted_error) * 100.0)

# 5. Display Detailed Comparison & Decision
print("=========================================")
print("        AUTHENTICATION RESULTS           ")
print("=========================================")
print(f"Pitch (F0)   : Saved = {saved_voiceprint[0]:.1f} Hz | Current = {new_voiceprint[0]:.1f} Hz")
print(f"Centroid     : Saved = {saved_voiceprint[1]:.1f} Hz | Current = {new_voiceprint[1]:.1f} Hz")
print(f"Bandwidth    : Saved = {saved_voiceprint[2]:.1f} Hz | Current = {new_voiceprint[2]:.1f} Hz")
print(f"ZCR          : Saved = {saved_voiceprint[3]:.4f}  | Current = {new_voiceprint[3]:.4f}")
print("-----------------------------------------")
print(f"MATCH SCORE  : {similarity_score:.2f}%")
print("=========================================")

# Decision Threshold (75% or higher grants access)
if similarity_score >= 75.0:
    print(">> ACCESS GRANTED: Voice Verified! Welcome back.")
else:
    print(">> ACCESS DENIED: Voice does NOT match!")


