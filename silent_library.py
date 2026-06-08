import sounddevice as sd
import numpy as np
import time
import threading
import customtkinter as ctk
from pycaw.pycaw import IAudioEndpointVolume, IMMDeviceEnumerator, AudioUtilities
from comtypes import CoCreateInstance, CLSCTX_ALL, GUID, CoInitialize
from ctypes import cast, POINTER, windll

# ---------------------------------------------------------
# 1. CORE ENGINE FUNCTIONS 
# ---------------------------------------------------------
CLSID_MMDeviceEnumerator = GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}")

def get_volume_control():
    CoInitialize()  
    device_enumerator = CoCreateInstance(CLSID_MMDeviceEnumerator, IMMDeviceEnumerator, CLSCTX_ALL)
    speakers = device_enumerator.GetDefaultAudioEndpoint(0, 1)
    interface = speakers.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(interface, POINTER(IAudioEndpointVolume))

def get_room_loudness():
    try:
        # Takes a tiny 0.2-second audio snapshot to calculate decibel levels
        recording = sd.rec(int(0.2 * 44100), samplerate=44100, channels=1, dtype='float32')
        sd.wait()
        return np.linalg.norm(recording) * 10
    except Exception:
        return 2.5 

def get_environment_profile(room_noise):
    if room_noise < 0.5: return 0, 0.10, "Deep Silence (Library)"
    elif room_noise < 1.5: return 1, 0.25, "Quiet Space"
    elif room_noise < 3.5: return 2, 0.45, "Normal (Corridor)"
    elif room_noise < 6.0: return 3, 0.65, "Loud (Canteen)"
    else: return 4, 0.85, "Heavy Market"

def ask_user_override(allowed_max, intended_vol):
    # Triggers a native Windows popup asking for permission
    response = windll.user32.MessageBoxW(0, 
        f"Quiet Zone Detected!\nSafe limit is {allowed_max}%.\n\nOverride to {intended_vol}%?", 
        "Override Request", 0x24)
    return response == 6  

# ---------------------------------------------------------
# 2. THE VISUAL DASHBOARD
# ---------------------------------------------------------
class SilentLibraryApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Silent Library Audio Engine")
        self.geometry("400x350")
        self.resizable(False, False)
        ctk.set_appearance_mode("dark")
        
        self.engine_running = False

        # --- UI Layout ---
        self.title_label = ctk.CTkLabel(self, text="SILENT LIBRARY", font=("Arial", 24, "bold"))
        self.title_label.pack(pady=(20, 10))

        self.status_label = ctk.CTkLabel(self, text="Engine Status: OFFLINE", text_color="gray", font=("Arial", 14))
        self.status_label.pack(pady=5)

        self.zone_label = ctk.CTkLabel(self, text="Current Zone: N/A", font=("Arial", 16))
        self.zone_label.pack(pady=10)

        self.vol_label = ctk.CTkLabel(self, text="Current Volume: N/A", font=("Arial", 16))
        self.vol_label.pack(pady=10)

        self.toggle_btn = ctk.CTkButton(self, text="START ENGINE", fg_color="green", hover_color="darkgreen", 
                                        font=("Arial", 16, "bold"), height=50, command=self.toggle_engine)
        self.toggle_btn.pack(pady=30)

    def toggle_engine(self):
        if not self.engine_running:
            # Turn ON the engine
            self.engine_running = True
            self.toggle_btn.configure(text="STOP ENGINE", fg_color="darkred", hover_color="red")
            self.status_label.configure(text="Engine Status: ACTIVE", text_color="green")
            threading.Thread(target=self.run_background_engine, daemon=True).start()
        else:
            # Turn OFF the engine
            self.engine_running = False
            self.toggle_btn.configure(text="START ENGINE", fg_color="green", hover_color="darkgreen")
            self.status_label.configure(text="Engine Status: OFFLINE", text_color="gray")
            self.zone_label.configure(text="Current Zone: N/A")
            self.vol_label.configure(text="Current Volume: N/A")

    def run_background_engine(self):
        CoInitialize() 
        volume_control = get_volume_control()
        last_volume = volume_control.GetMasterVolumeLevelScalar()
        
        initial_noise = get_room_loudness()
        current_zone, _, zone_name = get_environment_profile(initial_noise)
        
        iteration_count = 0 
        user_override_active = False 

        while self.engine_running:
            # EDGE CASE: Bluetooth Earbuds Bypass (Safe to keep, no logic loops)
            try:
                active_device = AudioUtilities.GetSpeakers()
                device_name = active_device.FriendlyName.lower()
                
                if any(x in device_name for x in ["bluetooth", "headphones", "headset", "wireless"]):
                    self.zone_label.configure(text="Zone: Private Listening Device")
                    self.vol_label.configure(text="Engine Paused (Safe)")
                    time.sleep(2)
                    continue 
            except Exception:
                pass 

            current_volume = volume_control.GetMasterVolumeLevelScalar()
            iteration_count += 1

            self.vol_label.configure(text=f"Current Volume: {int(current_volume * 100)}%")
            self.zone_label.configure(text=f"Zone: {zone_name}")

            rounded_current = round(current_volume, 2)
            rounded_last = round(last_volume, 2)

            # INTERACTION 1: Reactive Check (If you manually slide volume up)
            if rounded_current > rounded_last:
                intended_percent = int(current_volume * 100)
                room_noise = get_room_loudness()
                new_zone, max_allowed, zone_name = get_environment_profile(room_noise)

                if current_volume > max_allowed:
                    volume_control.SetMasterVolumeLevelScalar(max_allowed, None)
                    if ask_user_override(int(max_allowed * 100), intended_percent):
                        volume_control.SetMasterVolumeLevelScalar(current_volume, None)
                        user_override_active = True  
                        current_zone = new_zone 
                    else:
                        current_volume = max_allowed
                        user_override_active = False

            # INTERACTION 2: Proactive Check (Every 60 seconds)
            elif iteration_count >= 30:
                iteration_count = 0  
                room_noise = get_room_loudness()
                new_zone, target_volume, zone_name = get_environment_profile(room_noise)
                
                if new_zone != current_zone:
                    user_override_active = False
                    volume_control.SetMasterVolumeLevelScalar(target_volume, None)
                    current_volume = target_volume
                    current_zone = new_zone

                elif new_zone <= 1 and user_override_active:
                    if rounded_current <= 0.25:
                        user_override_active = False

            last_volume = current_volume
            time.sleep(2) # Sleeps for 2 seconds to keep CPU usage at 0%

if __name__ == "__main__":
    app = SilentLibraryApp()
    app.mainloop()