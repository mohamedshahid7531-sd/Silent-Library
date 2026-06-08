import sounddevice as sd
import numpy as np
import time

def monitor_microphone():
    print("--- Starting Live Mic Test ---")
    print("Speak or clap near your mic to see the numbers change.")
    print("Press Ctrl + C in the terminal to stop the program.\n")
    
    # We will run an infinite loop to constantly check the audio
    while True:
        # 1. Record a tiny 200-millisecond snippet of sound
        duration = 0.2  
        sample_rate = 44100
        
        recording = sd.rec(int(duration * sample_rate), samplerate=sample_rate, channels=1, dtype='float32')
        sd.wait()  # Wait until the 200ms recording is finished
        
        # 2. Calculate the mathematical "energy" (RMS) of the sound wave
        volume_norm = np.linalg.norm(recording) * 10
        
        # 3. Print the volume reading, formatted neatly
        print(f"Current Room Loudness: {volume_norm:.2f}")
        
        # Pause for a split second before sampling again so your CPU can rest
        time.sleep(0.1)

# This line tells Python to actually run the function above
if __name__ == "__main__":
    monitor_microphone()


