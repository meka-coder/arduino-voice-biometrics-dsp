# arduino-voice-biometrics-dsp
•  Real-time audio signal processing (FFT/DFT) and biometric voice authentication system using Arduino UNO and Python (NumPy, SciPy, PyQtGraph).
# Arduino Voice Biometrics & Real-Time Audio DSP

An embedded audio signal processing and speaker verification system built with **Arduino** and **Python**. It captures analog audio signals over Serial (`115200 bps`), performs real-time time-domain and frequency-domain visualization (DFT/FFT), and authenticates speakers using acoustic feature extraction.

---

## Project Modules

### 1. Biometric Voice Authentication (`voiceprint_register.py` & `voice_auth.py`)
* **Acoustic Feature Extraction:** Frames active speech (`256` samples, `50%` overlap) using a Hanning window and extracts a 4-dimensional voice signature:
  1. **Fundamental Frequency ($F_0$):** Pitch estimation within the human vocal range (`75 Hz – 350 Hz`).
  2. **Spectral Centroid:** Measures the brightness/center of mass of the spectrum.
  3. **Spectral Bandwidth:** Measures the spread of frequencies around the centroid.
  4. **Zero-Crossing Rate (ZCR):** Captures time-domain signal noisiness and fricatives.
* **Weighted Similarity Scoring:** Compares live recordings against a saved `.npy` voiceprint using weighted relative error (`40%` Pitch, `30%` Centroid, `20%` Bandwidth, `10%` ZCR) with a `75%` access threshold.

### 2. Real-Time Signal & Spectrum Visualization (`realtime_fft_visualizer.py` & `manual_dft_visualizer.py`)
* **Multi-Threaded Serial Acquisition:** Uses a background thread (`threading`) to read serial data at `115200 baud` without blocking the GUI.
* **Dual-Window PyQtGraph Interface:** Displays the DC-removed audio waveform in the time domain alongside its real frequency spectrum (`FFT` and manual `DFT` implementations).

---

## Hardware & Arduino Firmware (`audio_sampler.ino`)

* **Microcontroller:** Arduino UNO (or compatible).
* **Microphone Connection:** Analog output connected to pin **`A0`**.
* **Serial Baud Rate:** `115200 bps` (on `COM3`).
* **Sampling Rate:** Configured via `delayMicroseconds(500)` to achieve ~`2000 Hz` sampling frequency ($F_s$) for accurate vocal feature capture.

---

## Requirements & Usage

1. **Install dependencies:**
   ```bash
   pip install pyserial numpy scipy pyqtgraph PyQt5
   ```
2. **Register your voiceprint:**
   Run the enrollment script and speak for 4 seconds to generate your local `my_voiceprint.npy` file:
   ```bash
   python voiceprint_register.py
   ```
3. **Authenticate your voice:**
   Run the verification script to test speaker recognition:
   ```bash
   python voice_auth.py
   ```
4. **Launch real-time oscilloscope & spectrum analyzer:**
   ```bash
   python realtime_fft_visualizer.py
   ```
