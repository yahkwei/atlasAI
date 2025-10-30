import speech_recognition as sr
import pyttsx3
import pyautogui
import logging
import os
from datetime import datetime
import json
from elevenlabs import generate, voices, set_api_key
import pygame
import time

class JarvisAssistant:
    def __init__(self):
        # Set up logging
        self.setup_logging()
        
        # Initialize speech recognition
        self.recognizer = sr.Recognizer()
        self.running = True
        
        # Initialize ElevenLabs
        try:
            self.logger.info("Initializing ElevenLabs...")
            set_api_key("sk_c8e4f6ddefb59cb8f5317ab1eec61e9b1690e0a79285255b")
            self.using_eleven = True
            self.generate = generate
            self.logger.info("ElevenLabs initialized")
        except Exception as e:
            self.logger.warning(f"Falling back to pyttsx3: {str(e)}")
            self.engine = pyttsx3.init()
            self.engine.setProperty('rate', 175)
            self.engine.setProperty('volume', 0.9)
            self.using_eleven = False
    
    def setup_logging(self):
        self.logger = logging.getLogger('Jarvis')
        self.logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
    
    def speak(self, text):
        try:
            if self.using_eleven:
                audio = self.generate(
                    text=text,
                    voice="7fbQ7yJuEo56rYjrYaEh",  # John Doe - Intimate
                    model="eleven_multilingual_v2"
                )
                import io
                pygame.mixer.init()
                pygame.mixer.music.load(io.BytesIO(audio))
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    pygame.time.Clock().tick(10)
                pygame.mixer.music.unload()
            else:
                self.engine.say(text)
                self.engine.runAndWait()
        except Exception as e:
            self.logger.error(f"Speech error: {str(e)}")
    
    def run(self):
        self.logger.info("Starting Jarvis")
        self.speak("Jarvis online")
        
        # Initialize microphone with optimal settings
        mic = sr.Microphone()
        self.recognizer.energy_threshold = 300  # Very sensitive
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.dynamic_energy_adjustment_damping = 0.05
        self.recognizer.pause_threshold = 1.0
        self.recognizer.non_speaking_duration = 0.5
        self.recognizer.phrase_threshold = 0.3
        
        print("Calibrating...")
        with mic as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
        print("Ready - Say 'Jarvis' to activate")
        
        while self.running:
            try:
                # Listen for wake word
                with mic as source:
                    print("Listening...")
                    audio = self.recognizer.listen(
                        source, 
                        phrase_time_limit=2,
                        timeout=None
                    )
                
                text = self.recognizer.recognize_google(audio).lower()
                
                if "jarvis" in text:
                    print(f"Detected: {text}")
                    self.speak("Yes sir?")
                    
                    # Listen for command in new context
                    with mic as source:
                        print("Listening for command...")
                        command_audio = self.recognizer.listen(
                            source,
                            timeout=5,
                            phrase_time_limit=10
                        )
                    
                    command = self.recognizer.recognize_google(command_audio)
                    print(f"Command: {command}")
                    # Process command here
                    
            except sr.UnknownValueError:
                pass
            except sr.RequestError:
                pass
            except Exception as e:
                if "connection failed" not in str(e).lower():
                    self.logger.error(f"Error: {str(e)}")
                time.sleep(0.1)

if __name__ == "__main__":
    jarvis = JarvisAssistant()
    jarvis.run() 