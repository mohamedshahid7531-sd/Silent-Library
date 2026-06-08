from pycaw.pycaw import IAudioEndpointVolume, IMMDeviceEnumerator
from comtypes import CoCreateInstance, CLSCTX_ALL, GUID
from ctypes import cast, POINTER
import time

# Hardcoding the exact Windows Audio Engine ID to bypass library errors
CLSID_MMDeviceEnumerator = GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}")

def get_volume_control():
    # 1. Talk directly to the Windows Audio Engine
    device_enumerator = CoCreateInstance(
        CLSID_MMDeviceEnumerator, 
        IMMDeviceEnumerator, 
        CLSCTX_ALL
    )
    
    # 2. Get the default audio endpoint (0 = Speakers, 1 = Multimedia)
    speakers = device_enumerator.GetDefaultAudioEndpoint(0, 1)
    
    # 3. Activate the volume controller directly on the hardware level
    interface = speakers.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(interface, POINTER(IAudioEndpointVolume))

def monitor_volume_changes():
    volume_control = get_volume_control()
    
    # Get the current volume when the script starts (ranges from 0.0 to 1.0)
    last_volume = volume_control.GetMasterVolumeLevelScalar()
    
    print("--- Starting Volume Change Monitor ---")
    print(f"Initial System Volume: {int(last_volume * 100)}%")
    print("Go ahead and change your Windows volume slider using your keyboard buttons...\n")

    while True:
        # Read the current volume slider number
        current_volume = volume_control.GetMasterVolumeLevelScalar()

        # Check if the volume is HIGHER than it was 1.5 seconds ago
        if current_volume > last_volume:
            print(f"Detected DELIBERATE volume increase: {int(current_volume * 100)}%")
            print("Action: Forcing volume back down to safe level (10%) for testing...")
            
            # Snap it down to 10% (0.10)
            volume_control.SetMasterVolumeLevelScalar(0.10, None)
            current_volume = 0.10  # Reset our tracker

        # Update our history tracker for the next check
        last_volume = current_volume
        time.sleep(1.5)

if __name__ == "__main__":
    monitor_volume_changes()