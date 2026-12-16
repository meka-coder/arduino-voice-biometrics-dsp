import time
import serial
import numpy as np
from scipy.signal import windows

# 1. Setup Serial Connection with Arduino UNO on COM3
ser = serial.Serial('COM3', 115200, timeout=1)
time.sleep(2)
ser.reset_input_buffer()

Fs = 2000  # Sampling frequency (Hz) matching delayMicroseconds(500)
record_seconds = 4
total_samples = Fs * record_seconds

print("=========================================")
print("   VOICEPRINT EXTRACTION SYSTEM (MVP)    ")
print("=========================================")
input("Press ENTER and speak normally for 4 seconds...")

print("\n[Recording...] Speak now!")
raw_samples = []
start_time = time.time()

while len(raw_samples) < total_samples:
    if ser.in_waiting > 0:
        line = ser.readline().decode('utf-8', errors='ignore').strip()
        if line:
            try:
                raw_samples.append(float(line))
            except ValueError:
                pass

ser.close()
print("[Done!] Recording finished. Extracting your voiceprint...\n")

# 2. Pre-processing: Remove DC Offset & Silence
signal = np.array(raw_samples)
signal_ac = signal - np.mean(signal)  # Center wave around 0

# Filter out silent frames (keep only frames where you actually spoke)
frame_size = 256
hop_size = 128
energy_threshold = np.std(signal_ac) * 0.8  # Dynamic threshold for speech activity

f0_list = []
centroid_list = []
bandwidth_list = []
zcr_list = []

freqs = np.fft.rfftfreq(frame_size, d=1.0/Fs)
hanning_win = windows.hann(frame_size)

# 3. Frame-by-Frame Feature Extraction
for i in range(0, len(signal_ac) - frame_size, hop_size):
    frame = signal_ac[i : i + frame_size]
    
    # Check if this frame contains active voice (not silence)
    if np.std(frame) > energy_threshold:
        # Apply Hanning window to reduce spectral leakage
        windowed_frame = frame * hanning_win
        
        # Compute Magnitude Spectrum (FFT)
        mag = np.abs(np.fft.rfft(windowed_frame))
        mag_sum = np.sum(mag) + 1e-10
        
        # Feature 1: Fundamental Frequency (Pitch) in human voice range (75 Hz - 350 Hz)
        valid_idx = np.where((freqs >= 75) & (freqs <= 350))[0]
        peak_idx = valid_idx[np.argmax(mag[valid_idx])]
        f0_list.append(freqs[peak_idx])
        
        # Feature 2: Spectral Centroid (Brightness of voice)
        centroid = np.sum(freqs * mag) / mag_sum
        centroid_list.append(centroid)
        
        # Feature 3: Spectral Bandwidth (Spread of frequencies)
        bandwidth = np.sqrt(np.sum(((freqs - centroid) ** 2) * mag) / mag_sum)
        bandwidth_list.append(bandwidth)
        
        # Feature 4: Zero-Crossing Rate (ZCR)
        zcr = np.mean(np.abs(np.diff(np.sign(frame)))) / 2.0
        zcr_list.append(zcr)

# 4. Build & Save the Final Voiceprint Vector
if len(f0_list) == 0:
    print("Error: No clear voice detected! Try speaking louder or closer to the mic.")
else:
    voiceprint = np.array([
        np.median(f0_list),         # Pitch (Hz)
        np.mean(centroid_list),     # Spectral Centroid (Hz)
        np.mean(bandwidth_list),    # Spectral Bandwidth (Hz)
        np.mean(zcr_list)           # Zero-Crossing Rate
    ])
    
    # Save voiceprint to file
    np.save("my_voiceprint.npy", voiceprint)
    
    print("=========================================")
    print("   YOUR EXTRACTED VOICEPRINT SIGNATURE   ")
    print("=========================================")
    print(f"1. Fundamental Pitch (F0)   : {voiceprint[0]:.2f} Hz")
    print(f"2. Spectral Centroid        : {voiceprint[1]:.2f} Hz")
    print(f"3. Spectral Bandwidth       : {voiceprint[2]:.2f} Hz")
    print(f"4. Zero-Crossing Rate (ZCR) : {voiceprint[3]:.4f}")
    print("=========================================")
    print("Saved successfully to 'my_voiceprint.npy'!")

