import speech_recognition as sr
import pyttsx3
import pyautogui
import threading
from PIL import Image
import pytesseract
import time
import logging
import os
from datetime import datetime
import traceback
from typing import Dict, Any
import spacy
from thefuzz import fuzz
import numpy as np
from PIL import ImageEnhance
import cv2
import re
import json
import pygame
import elevenlabs
import webbrowser
from spacy.matcher import Matcher
from screeninfo import get_monitors
import mss
import mss.tools
from gpt4all import GPT4All
import pyperclip
from pynput import mouse, keyboard

# Remove problematic imports
# from sentence_transformers import SentenceTransformer
# from transformers import pipeline

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'







class VoiceAssistant:



    def __init__(self):



        # Set up logging first



        self.setup_logging()



        



        # Initialize template directory and storage



        self.template_dir = 'templates'



        if not os.path.exists(self.template_dir):



            os.makedirs(self.template_dir)



        



        # Dictionary to store template filenames



        self.templates = {



            "chrome": "chrome_icon.png",



            "youtube": "youtube_icon.png",



            "discord": "discord_icon.png",



            "firefox": "firefox_icon.png",



            "taskbar": "taskbar_icon.png",



            "start": "start_button.png",



        }



        



        # Load saved templates



        try:



            saved_templates_file = os.path.join(self.template_dir, 'saved_templates.json')



            if os.path.exists(saved_templates_file):



                with open(saved_templates_file, 'r') as f:



                    saved_templates = json.load(f)



                    self.templates.update(saved_templates)



                    self.logger.info(f"Loaded templates: {list(self.templates.keys())}")



        except Exception as e:



            self.logger.error(f"Error loading saved templates: {str(e)}")



        



        # Initialize speech recognition



        self.recognizer = sr.Recognizer()



        



        # Initialize pyttsx3 first as fallback



        self.engine = pyttsx3.init()



        self.engine.setProperty('rate', 175)



        self.engine.setProperty('volume', 0.9)



        



        # Get available voices for pyttsx3



        voices = self.engine.getProperty('voices')

        



        # Try to set a better voice if available



        if len(voices) > 0:



            self.engine.setProperty('voice', voices[0].id)  # Use first available voice

            



        # Initialize ElevenLabs TTS with better error handling
        try:
            self.logger.info("Attempting to initialize ElevenLabs...")
            self.eleven_client = elevenlabs.ElevenLabs(
                api_key="sk_c8e4f6ddefb59cb8f5317ab1eec61e9b1690e0a79285255b"
            )
            
            # Test voice generation
            test_audio = self.eleven_client.text_to_speech.convert(
                text="Test",
                voice_id="7fbQ7yJuEo56rYjrYaEh",  # John Doe - Intimate
                model_id="eleven_multilingual_v2"
            )
            
            self.using_eleven = True
            self.logger.info("ElevenLabs initialization successful")
                
        except Exception as e:
            self.logger.error(f"Failed to initialize ElevenLabs: {str(e)}")
            self.logger.warning("Falling back to pyttsx3")
            self.engine = pyttsx3.init()
            self.engine.setProperty('rate', 175)
            self.engine.setProperty('volume', 0.9)
            self.using_eleven = False



        



        # Set the activation key (default to left Control)



        self.activation_key = 'ctrl'



        



        # Flag to track if we're currently listening



        self.is_listening = False



        



        # Initialize PyAutoGUI safely



        pyautogui.FAILSAFE = True



        



        # Test PyAutoGUI



        try:



            current_x, current_y = pyautogui.position()



            self.logger.info(f"PyAutoGUI initialized successfully. Current mouse position: ({current_x}, {current_y})")



        except Exception as e:



            self.logger.error(f"PyAutoGUI initialization failed: {str(e)}")



            raise Exception("Failed to initialize mouse control")



        



        # Load language models



        try:



            self.logger.info("Loading language models...")



            self.nlp = spacy.load("en_core_web_sm")



            self.logger.info("Language models loaded successfully")



        except Exception as e:



            self.logger.error(f"Failed to load language models: {str(e)}")



            raise Exception("Failed to initialize language models")



        



        self.logger.info("Voice Assistant initialized successfully")



        



        # Initialize matcher with more patterns



        self.matcher = Matcher(self.nlp.vocab)



        



        # Add comprehensive patterns



        self.matcher.add("MOUSE_MOVEMENT", [



            # Pattern for "move mouse to [location]"



            [{"LEMMA": {"IN": ["move", "put", "place", "drag"]}}, 



             {"LOWER": "mouse"}, 



             {"OP": "?"}, 



             {"LOWER": {"IN": ["top", "bottom", "left", "right", "center"]}}],



            # Pattern for "move to [location]"



            [{"LEMMA": {"IN": ["move", "put", "place", "drag"]}}, 



             {"LOWER": "to"}, 



             {"LOWER": {"IN": ["top", "bottom", "left", "right", "center"]}}],



        ])



        



        self.matcher.add("CLICK_ACTION", [



            # Pattern for "click [target]"



            [{"LEMMA": {"IN": ["click", "press", "select", "choose"]}},



             {"OP": "?"},  # Optional word (like "on" or "the")



             {"IS_ALPHA": True, "OP": "+"}],  # One or more alphabetic characters



        ])



        



        # Define action templates



        self.action_templates = [



            {



                "pattern": "play video",



                "actions": [



                    {"type": "find", "target": "play button"},



                    {"type": "click", "target": "play button"}



                ]



            },



            {



                "pattern": "click on",



                "actions": [



                    {"type": "find", "target": "{text}"},



                    {"type": "click", "target": "{text}"}



                ]



            },



            {



                "pattern": "scroll down",



                "actions": [



                    {"type": "scroll", "direction": "down", "amount": 300}



                ]



            }



        ]



        



        # Add typing-related templates



        self.action_templates.extend([



            {



                "pattern": "type",



                "actions": [



                    {"type": "type", "text": "{text}"}



                ]



            },



            {



                "pattern": "press",



                "actions": [



                    {"type": "press", "key": "{text}"}



                ]



            }



        ])



        



        # Define known templates



        self.templates = {



            "chrome": "chrome_icon.png",



            "youtube": "youtube_icon.png",



            "discord": "discord_icon.png",



            "firefox": "firefox_icon.png",



            "taskbar": "taskbar_icon.png",



            "start": "start_button.png",



        }



        



        # Define special key mappings



        self.special_keys = {



            "enter": "enter",



            "space": "space",



            "tab": "tab",



            "escape": "esc",



            "backspace": "backspace",



            "delete": "delete",



            "up": "up",



            "down": "down",



            "left": "left",



            "right": "right",



            "control": "ctrl",



            "alt": "alt",



            "shift": "shift",



            "windows": "win",



            "command": "command"



        }



        



        # Update compound command templates



        self.compound_templates = {



            "generic search": {



                "patterns": [



                    "search {query} on {platform}",



                    "{platform} search {query}",



                    "search {platform} for {query}",



                    "find {query} on {platform}",



                    "look up {query} on {platform}",



                    "search for {query} on {platform}"



                ],



                "actions": [



                    # Try to find platform in existing windows first



                    {"type": "find_and_focus", "target": "{platform}"},



                    # If not found, use Chrome



                    {"type": "find", "target": "chrome"},



                    {"type": "click", "target": "chrome"},



                    {"type": "wait", "time": 1},



                    # Focus URL bar



                    {"type": "hotkey", "keys": ["alt", "d"]},



                    {"type": "wait", "time": 0.2},



                    # Type URL based on platform



                    {"type": "type", "text": "{platform}.com"},



                    {"type": "press", "key": "enter"},



                    {"type": "wait", "time": 4.5},



                    # Platform-specific search action



                    {"type": "smart_search", "platform": "{platform}", "query": "{query}"}



                ]



            },



            



            "browser control": {



                "patterns": [



                    "close {browser}",



                    "exit {browser}",



                    "quit {browser}",



                    "shut down {browser}"



                ],



                "actions": [



                    # Click top-right corner for close button



                    {"type": "close_window", "target": "{browser}"}



                ]



            },



            



            "open program": {



                "patterns": [



                    "open {program}",



                    "start {program}",



                    "launch {program}",



                    "run {program}"



                ],



                "actions": [



                    {"type": "find", "target": "{program}"},



                    {"type": "click", "target": "{program}"}



                ]



            },



            



            "start menu search": {



                "patterns": [



                    "start menu search {query}",



                    "search start for {query}",



                    "search windows for {query}",



                    "windows search {query}",



                    "start search {query}"



                ],



                "actions": [



                    # Click Start button



                    {"type": "find", "target": "start"},



                    {"type": "click", "target": "start"},



                    {"type": "wait", "time": 0.5},  # Wait for menu to open



                    # Type the search query



                    {"type": "type", "text": "{query}"},



                    # Wait and press enter



                    {"type": "wait", "time": 2},



                    {"type": "press", "key": "enter"}



                ]



            },



            



            "learn command": {



                "patterns": [



                    "learn command {name}",



                    "add command {name}",



                    "create command {name}",



                    "teach command {name}"



                ],



                "actions": [



                    {"type": "learn_command", "name": "{name}"}



                ]



            }



        }



        



        # Add new command template for learning



        self.compound_templates["learn command"] = {



            "patterns": [



                "learn command {name}",



                "add command {name}",



                "create command {name}",



                "teach command {name}"



            ],



            "actions": [



                {"type": "learn_command", "name": "{name}"}



            ]



        }



        



        # Store default templates



        self.default_templates = set(self.compound_templates.keys())



        



        # Load custom commands if they exist



        try:



            if os.path.exists('custom_commands.json'):



                with open('custom_commands.json', 'r') as f:



                    custom_commands = json.load(f)



                self.compound_templates.update(custom_commands)



        except Exception as e:



            self.logger.error(f"Error loading custom commands: {str(e)}")



        



        self.running = True



        



        # Get info about all monitors
        try:
            self.monitors = get_monitors()
            total_width = sum(m.width for m in self.monitors)
            total_height = max(m.height for m in self.monitors)
            self.logger.info(f"Detected {len(self.monitors)} monitors. Total resolution: {total_width}x{total_height}")
        except Exception as e:
            self.logger.error(f"Error detecting monitors: {str(e)}")
            self.monitors = None



        



        # Add storage for macros
        self.macros_dir = "macros"
        if not os.path.exists(self.macros_dir):
            os.makedirs(self.macros_dir)
        self.macros = {}
        self.load_macros()  # Load existing macros
        self.recording = False
        self.current_recording = []
        self.recording_start_time = None
        self.current_macro_name = None  # Add this line
        
        self.logger.info(f"Available macros: {list(self.macros.keys())}")  # Debug line



        



        # Add game automation attributes
        self.game_actions = {}
        self.game_recording = False
        self.stop_game = False
        self.current_game = None
        
        # Load saved game actions
        self.game_actions_dir = "game_actions"
        if not os.path.exists(self.game_actions_dir):
            os.makedirs(self.game_actions_dir)
        self.load_game_actions()







    def setup_logging(self):



        """Set up logging configuration"""



        # Create logs directory if it doesn't exist



        if not os.path.exists('logs'):



            os.makedirs('logs')



            



        # Create a logger



        self.logger = logging.getLogger('VoiceAssistant')



        self.logger.setLevel(logging.DEBUG)



        



        # Create handlers



        # File handler for all logs



        log_filename = f'logs/voice_assistant_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'



        file_handler = logging.FileHandler(log_filename)



        file_handler.setLevel(logging.DEBUG)



        



        # Console handler for INFO and above



        console_handler = logging.StreamHandler()



        console_handler.setLevel(logging.INFO)



        



        # Create formatters and add it to handlers



        log_format = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')



        file_handler.setFormatter(log_format)



        console_handler.setFormatter(log_format)



        



        # Add handlers to the logger



        self.logger.addHandler(file_handler)



        self.logger.addHandler(console_handler)



        



    def speak(self, text):



        """Speak text using TTS"""



        try:

            if self.using_eleven:

                # Generate and play audio using ElevenLabs

                audio = b"".join(self.eleven_client.text_to_speech.convert(

                    text=text,

                    voice_id="7fbQ7yJuEo56rYjrYaEh",  # John Doe - Intimate

                    model_id="eleven_multilingual_v2"

                ))

                # Play the audio using pygame

                import io

                import pygame

                pygame.mixer.init()

                pygame.mixer.music.load(io.BytesIO(audio))

                pygame.mixer.music.play()

                while pygame.mixer.music.get_busy():

                    pygame.time.Clock().tick(10)

                pygame.mixer.music.unload()  # Clean up after playing

            else:

                self.engine.say(text)

                self.engine.runAndWait()

        except Exception as e:

            self.logger.error(f"Error in speech synthesis: {str(e)}")

            try:

                self.engine.say(text)

                self.engine.runAndWait()

            except:

                pass



        



    def listen(self, mic):



        """Listen for voice input and convert to text"""



        try:



            self.logger.info("Listening for voice input...")



            print("Listening...")



            



            # Create a recognizer



            with mic as source:



                print("Adjusting for background noise...")



                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)

                



                # Create and start the audio level display thread



                stop_event = threading.Event()



                audio_thread = threading.Thread(



                    target=self.show_audio_level,



                    args=(source, stop_event)



                )



                audio_thread.daemon = True



                audio_thread.start()

                



                # Listen for audio



                audio = self.recognizer.listen(source)

                



                # Stop the audio level display



                stop_event.set()



                audio_thread.join()

                



            # Convert speech to text



            text = self.recognizer.recognize_google(audio)



            self.logger.info(f"Recognized speech: {text}")



            print(f"You said: {text}")



            return text



            



        except sr.UnknownValueError:



            self.logger.info("Could not understand audio")



            print("Sorry, I didn't catch that")



            return None



        except sr.RequestError as e:



            self.logger.error(f"Could not request results: {str(e)}")



            print("Sorry, there was an error with the speech recognition service")



            return None



        except Exception as e:



            self.logger.error(f"Error during listening: {str(e)}")



            print("Sorry, there was an error while listening")



            return None







    def show_audio_level(self, source, stop_event):



        """Display real-time audio level"""



        try:



            while not stop_event.is_set():



                # Get audio level



                level = source.stream.read(1024)



                level = np.frombuffer(level, dtype=np.int16)



                level = np.abs(level).mean()



                



                # Convert to visual representation



                bars = int(level / 100)



                print(f"\rAudio Level: {'|' * bars}{' ' * (50-bars)}", end='')



                



                time.sleep(0.1)



        except Exception as e:



            self.logger.error(f"Error showing audio level: {str(e)}")



        finally:



            print("\r" + " " * 60 + "\r", end='')







    def find_and_click(self, text_to_find):



        """Find text on screen and click it"""



        self.logger.info(f"Searching for text on screen: {text_to_find}")



        



        # Take a screenshot



        screenshot = pyautogui.screenshot()



        



        # Convert to string using tesseract



        text_data = pytesseract.image_to_data(screenshot, output_type=pytesseract.Output.DICT)



        



        # Debug: Print all detected text



        self.logger.info("Detected text on screen:")



        for i, text in enumerate(text_data['text']):



            if text.strip():  # Only log non-empty text



                self.logger.info(f"Found text: '{text}' at position ({text_data['left'][i]}, {text_data['top'][i]})")



        



        # Search through the detected text



        found = False



        for i, text in enumerate(text_data['text']):



            # Debug: Print comparison



            if text.strip():



                self.logger.debug(f"Comparing '{text.lower().strip()}' with '{text_to_find.lower().strip()}'")



            



            # Case insensitive comparison



            if text.lower().strip() == text_to_find.lower().strip():



                found = True



                # Get the position of the text



                x = text_data['left'][i]



                y = text_data['top'][i]



                w = text_data['width'][i]



                h = text_data['height'][i]



                



                # Calculate center point



                click_x = x + w//2



                click_y = y + h//2



                



                self.logger.info(f"Found exact match '{text_to_find}' at coordinates ({click_x}, {click_y})")



                self.speak(f"Found '{text_to_find}', clicking now")



                



                # Move mouse and click



                try:



                    # Debug: Current mouse position



                    current_x, current_y = pyautogui.position()



                    self.logger.info(f"Current mouse position: ({current_x}, {current_y})")



                    self.logger.info(f"Moving mouse to: ({click_x}, {click_y})")



                    



                    # Move mouse smoothly to location



                    pyautogui.moveTo(click_x, click_y, duration=0.5)



                    



                    # Debug: New mouse position



                    new_x, new_y = pyautogui.position()



                    self.logger.info(f"New mouse position: ({new_x}, {new_y})")



                    



                    # Click



                    pyautogui.click()



                    self.logger.info(f"Clicked at coordinates ({click_x}, {click_y})")



                    return True



                except Exception as e:



                    self.logger.error(f"Failed to click: {str(e)}")



                    self.speak("Found the text but failed to click it")



                    return False



        



        if not found:



            self.logger.warning(f"Text not found: {text_to_find}")



            self.speak(f"Sorry, I couldn't find '{text_to_find}' on screen.")



            return False



            



    def type_text(self, text):



        """Type the specified text"""



        self.logger.info(f"Typing text: {text}")



        pyautogui.write(text)



        



    def test_mouse_movement(self):



        """Test mouse movement capabilities"""



        self.logger.info("Testing mouse movement...")



        print("\n=== Starting Mouse Test ===")



        



        try:



            # Test 1: Move right



            print("Test 1: Moving right")



            self.logger.info("Moving mouse right")



            



            # Get starting position



            start_x, start_y = pyautogui.position()



            print(f"Starting position: ({start_x}, {start_y})")



            



            # Move right first, then speak



            pyautogui.moveRel(100, 0, duration=1)



            print("Moved right")



            self.logger.info("Moved right")



            



            # Verify movement



            current_x, current_y = pyautogui.position()



            print(f"Current position: ({current_x}, {current_y})")



            



            # Speak after movement



            self.speak("Moved right")



            



            time.sleep(0.5)



            



            # Test 2: Move left



            print("Test 2: Moving left")



            self.logger.info("Moving mouse left")



            



            # Move left



            pyautogui.moveRel(-100, 0, duration=1)



            print("Moved left")



            self.logger.info("Moved left")



            



            # Verify final position



            end_x, end_y = pyautogui.position()



            print(f"Final position: ({end_x}, {end_y})")



            



            print("=== Mouse Test Complete ===\n")



            self.logger.info("Mouse test completed successfully")



            



            # Speak completion after all movements



            self.speak("Mouse test complete")



            



            # Ensure we return to listening state



            self.is_listening = False



            print("\nPress and hold ctrl to speak")



            return True



            



        except Exception as e:



            self.logger.error(f"Mouse movement failed: {str(e)}")



            print(f"Mouse movement error: {str(e)}")



            traceback.print_exc()  # Print the full error traceback



            self.speak("Mouse control is not working")



            



            # Ensure we return to listening state



            self.is_listening = False



            print("\nPress and hold ctrl to speak")



            return False







    def move_mouse_to_location(self, command):



        """Move mouse to specified location"""



        self.logger.info(f"Processing mouse movement command: {command}")



        



        # Parse location from command



        if "top" in command:



            x = pyautogui.size()[0] // 2  # Center X



            y = 0  # Top Y



            description = "top of the screen"



        elif "bottom" in command:



            x = pyautogui.size()[0] // 2  # Center X



            y = pyautogui.size()[1]  # Bottom Y



            description = "bottom of the screen"



        elif "left" in command:



            x = 0  # Left X



            y = pyautogui.size()[1] // 2  # Center Y



            description = "left side of the screen"



        elif "right" in command:



            x = pyautogui.size()[0]  # Right X



            y = pyautogui.size()[1] // 2  # Center Y



            description = "right side of the screen"



        elif "center" in command:



            x = pyautogui.size()[0] // 2  # Center X



            y = pyautogui.size()[1] // 2  # Center Y



            description = "center of the screen"



        else:



            self.speak("I'm not sure where you want me to move the mouse. Try saying top, bottom, left, right, or center.")



            return False



            



        try:



            self.logger.info(f"Moving mouse to {description} ({x}, {y})")



            self.speak(f"Moving mouse to {description}")



            pyautogui.moveTo(x, y, duration=1)



            return True



        except Exception as e:



            self.logger.error(f"Failed to move mouse: {str(e)}")



            self.speak("Failed to move the mouse")



            return False







    def click_target(self, target, location=None):



        """Click on a target on screen"""



        try:



            # Use provided location or find the target



            if location:



                x, y = location



            else:



                location = self.find_on_screen(target)



                if location:



                    x, y = location



                else:



                    return False



                    



            self.logger.info(f"Clicking at position ({x}, {y})")



            pyautogui.moveTo(x, y, duration=0.5)



            pyautogui.click()



            return True



            



        except Exception as e:



            self.logger.error(f"Error clicking target: {str(e)}")



            return False







    def interpret_command(self, command):



        """Interpret the command using sentence similarity"""



        try:



            command = command.lower().strip()



            



            # Check compound templates first



            for template_name, template in self.compound_templates.items():



                for pattern in template["patterns"]:



                    # Replace placeholders with regex patterns



                    regex_pattern = pattern



                    regex_pattern = regex_pattern.replace("{query}", "(?P<query>.+?)")



                    regex_pattern = regex_pattern.replace("{platform}", "(?P<platform>[\\w]+)")



                    regex_pattern = regex_pattern.replace("{program}", "(?P<program>[\\w]+)")



                    regex_pattern = regex_pattern.replace("{browser}", "(?P<browser>[\\w]+)")



                    regex_pattern = f"^{regex_pattern}$"  # Ensure full match



                    



                    match = re.match(regex_pattern, command)



                    if match:



                        # Extract variables from the command



                        variables = match.groupdict()



                        



                        # Create a copy of the actions and replace variables



                        actions = copy.deepcopy(template["actions"])



                        for action in actions:



                            for key, value in action.items():



                                if isinstance(value, str):



                                    for var_name, var_value in variables.items():



                                        value = value.replace(f"{{{var_name}}}", var_value)



                                    action[key] = value



                        



                        return {



                            "actions": actions,



                            "context": f"Executing: {command}"



                        }



            



            # Handle typing commands



            if command.startswith("type "):



                text = command[5:].strip()  # Remove "type " prefix



                if text:



                    return {



                        "actions": [



                            {"type": "type", "text": text}



                        ],



                        "context": f"Typing: {text}"



                    }



                else:



                    self.speak("What would you like me to type?")



                    return None



            



            # Handle key press commands



            if command.startswith("press "):



                key = command[6:].strip()  # Remove "press " prefix



                if key in self.special_keys:



                    return {



                        "actions": [



                            {"type": "press", "key": self.special_keys[key]}



                        ],



                        "context": f"Pressing {key} key"



                    }



                else:



                    self.speak(f"I don't know the {key} key")



                    return None



            



            # Add template creation command



            if "create template" in command or "save template" in command:



                # Extract template name



                name = command.replace("create template", "").replace("save template", "").strip()



                if name:



                    if name not in self.templates:



                        self.templates[name] = f"{name}_icon.png"



                    self.create_template(name, self.templates[name])



                    return None



                else:



                    self.speak("Please specify a name for the template. For example, 'create template chrome'")



                    return None



            



            # Add template list command



            if "list templates" in command or "show templates" in command:



                self.list_templates()



                return None



                



            # Add template deletion command



            if "delete template" in command or "remove template" in command:



                name = command.replace("delete template", "").replace("remove template", "").strip()



                if name:



                    self.delete_template(name)



                    return None



                else:



                    self.speak("Please specify which template to delete")



                    return None



            



            # Handle video playback commands



            if any(word in command for word in ["pause", "play", "stop"]):



                if "youtube" in command or "video" in command:



                    return {



                        "actions": [



                            {"type": "find", "target": "video player"},



                            {"type": "click", "target": "video player"},



                        ],



                        "context": "Controlling video playback"



                    }



            



            # Handle click commands with better context



            if "click" in command:



                target = command.replace("click", "").replace("on", "").replace("the", "").strip()



                # Add context for specific targets



                if "subscribe" in target:



                    return {



                        "actions": [



                            {"type": "find", "target": "subscribe button", "context": "youtube"},



                            {"type": "click", "target": "subscribe button"}



                        ],



                        "context": "Looking for YouTube subscribe button"



                    }



                return {



                    "actions": [



                        {"type": "find", "target": target},



                        {"type": "click", "target": target}



                    ],



                    "context": f"Looking for and clicking {target}"



                }



            



            # Handle play commands



            if "play" in command:



                if "youtube" in command:



                    return {



                        "actions": [



                            {"type": "find", "target": "play button"},



                            {"type": "click", "target": "play button"}



                        ],



                        "context": "Looking for the play button"



                    }



            



            # Use template matching for other commands



            command_embedding = self.model.encode(command)



            best_match = None



            best_score = -1



            



            for template in self.action_templates:



                template_embedding = self.model.encode(template["pattern"])



                score = np.dot(command_embedding, template_embedding)



                



                if score > best_score:



                    best_score = score



                    best_match = template



            



            if best_score > 0.7:



                actions = best_match["actions"].copy()



                if "{text}" in str(actions):



                    text = command.replace(best_match["pattern"], "").strip()



                    actions = [{k: v.replace("{text}", text) if isinstance(v, str) else v 



                              for k, v in action.items()} 



                             for action in actions]



                



                return {



                    "actions": actions,



                    "context": f"Executing: {command}"



                }



                



            # Mode commands
            if "mode" in command:
                try:
                    if "night" in command:
                        # Night mode
                        self.logger.info("Activating night mode")
                        self.speak("Activating night mode")
                        
                        # Lower system volume
                        pyautogui.press('volumedown', presses=10)
                        
                        # Dim screen (Windows 10/11)
                        pyautogui.hotkey('win', 'a')  # Open action center
                        time.sleep(0.5)
                        pyautogui.click(x=1800, y=500)  # Click brightness slider
                        time.sleep(0.2)
                        pyautogui.press('left', presses=10)  # Lower brightness
                        pyautogui.hotkey('win', 'a')  # Close action center
                        
                        # Enable night light
                        pyautogui.hotkey('win', 'a')
                        time.sleep(0.5)
                        pyautogui.click(x=1800, y=550)  # Click night light button
                        pyautogui.hotkey('win', 'a')
                        
                        self.speak("Night mode activated")
                        
                    elif "work" in command:
                        # Work mode
                        self.logger.info("Activating work mode")
                        self.speak("Activating work mode")
                        
                        # Open necessary applications
                        discord_pos = self.find_template("discord")
                        if discord_pos:
                            x, y = discord_pos
                            pyautogui.click(x, y)
                            time.sleep(1)
                        
                        chrome_pos = self.find_template("chrome")
                        if chrome_pos:
                            x, y = chrome_pos
                            pyautogui.click(x, y)
                            time.sleep(1)
                        
                        # Arrange windows
                        pyautogui.hotkey('win', 'up')  # Maximize current window
                        
                        self.speak("Work mode activated")
                        
                    elif "gaming" in command or "game" in command:
                        # Gaming mode
                        self.logger.info("Activating gaming mode")
                        self.speak("Activating gaming mode")
                        
                        # Increase system volume
                        pyautogui.press('volumeup', presses=10)
                        
                        # Close unnecessary applications
                        pyautogui.hotkey('win', 'd')  # Show desktop
                        
                        # Set high performance power plan
                        os.system("powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c")
                        
                        self.speak("Gaming mode activated. Systems optimized for gaming")
                        
                    else:
                        self.speak("Unknown mode specified")
                        
                except Exception as e:
                    self.logger.error(f"Error activating mode: {str(e)}")
                    self.speak("Mode activation failed")
                return

            # Quick search/research command
            if "lookup" in command or "research" in command:
                try:
                    # Extract query based on which keyword was used
                    if "lookup" in command:
                        query = command.split("lookup", 1)[1].strip()
                    else:
                        query = command.split("research", 1)[1].strip()
                    
                    self.logger.info(f"Searching Google for: {query}")
                    self.speak(f"Looking up {query}")
                    
                    # Format query for URL
                    formatted_query = query.replace(" ", "+")
                    
                    # Open Google search in new tab
                    url = f"https://www.google.com/search?q={formatted_query}"
                    webbrowser.open_new_tab(url)
                    
                    self.speak("I've opened the search results")
                    
                except Exception as e:
                    self.logger.error(f"Error performing search: {str(e)}")
                    self.speak("Error performing search")
                return

            # Answer all questions command
            if any(x in command for x in ["answer all questions", "answer questions", "answer all"]):
                try:
                    self.logger.info("Starting question answering mode")
                    self.answer_questions_interactive()
                except Exception as e:
                    self.logger.error(f"Error in question answering mode: {str(e)}")
                    self.speak("Error processing questions")
                return

            # New question command
            if any(x in command for x in ["i have a question", "ask a question"]):
                try:
                    self.logger.info("Starting question mode")
                    self.speak("What's your question?")
                    
                    # Use the recognizer directly
                    try:
                        with sr.Microphone() as source:
                            self.logger.info("Listening for question...")
                            audio = self.recognizer.listen(source)
                            question = self.recognizer.recognize_google(audio)
                            self.logger.info(f"Heard: '{question}'")
                    except sr.UnknownValueError:
                        self.speak("Sorry, I didn't catch that")
                        return
                    except sr.RequestError:
                        self.speak("Sorry, there was an error processing your question")
                        return
                        
                    self.logger.info(f"Received question: {question}")
                    
                    # Open ChatGPT
                    self.logger.info("Opening ChatGPT...")
                    webbrowser.open('https://chat.openai.com/')
                    time.sleep(5)  # Increased wait time for page load
                    
                    # Type the question
                    pyautogui.typewrite(question)
                    pyautogui.press('enter')
                    
                except Exception as e:
                    self.logger.error(f"Error in question mode: {str(e)}")
                    self.speak("Error processing question")
                return

            # Record macro command
            if "record" in command:
                try:
                    name = command.split("record")[-1].strip()
                    if name:
                        self.current_macro_name = name
                        self.start_recording(name)
                    else:
                        self.speak("Please specify a name for the macro")
                except Exception as e:
                    self.logger.error(f"Error starting macro recording: {str(e)}")
                    self.speak("Error starting recording")
                return

            # Stop recording command
            if any(x in command for x in ["i'm done", "im done", "stop recording"]):
                try:
                    if self.recording:
                        self.stop_recording()
                    else:
                        self.speak("No recording in progress")
                except Exception as e:
                    self.logger.error(f"Error stopping recording: {str(e)}")
                    self.speak("Error stopping recording")
                return

            # Play macro command
            if "play" in command:
                try:
                    name = command.split("play")[-1].strip()
                    if name:
                        self.play_macro(name)
                    else:
                        self.speak("Please specify which macro to play")
                except Exception as e:
                    self.logger.error(f"Error playing macro: {str(e)}")
                    self.speak("Error playing macro")
                return

            # Game automation command
            if any(x in command for x in ["play game", "start game"]):
                try:
                    game = command.split("game")[-1].strip()
                    if game:
                        self.play_game(game)
                    else:
                        self.speak("Please specify which game to play")
                except Exception as e:
                    self.logger.error(f"Error starting game automation: {str(e)}")
                    self.speak("Error starting game")
                return
                
            # Stop game command
            if any(x in command for x in ["stop playing", "stop game"]):
                try:
                    self.stop_game = True
                    self.speak("Stopping game automation")
                except Exception as e:
                    self.logger.error(f"Error stopping game: {str(e)}")
                    self.speak("Error stopping game")
                return

            # Record game action command
            if "record game action" in command:
                try:
                    parts = command.split("record game action")[-1].strip().split("for")
                    if len(parts) == 2:
                        action_name = parts[0].strip()
                        game_name = parts[1].strip()
                        self.record_game_action(game_name, action_name)
                    else:
                        self.speak("Please specify action name and game")
                except Exception as e:
                    self.logger.error(f"Error starting game recording: {str(e)}")
                    self.speak("Error starting recording")
                return

            # Play game action command
            if "play game action" in command:
                try:
                    parts = command.split("play game action")[-1].strip().split("for")
                    if len(parts) == 2:
                        action_name = parts[0].strip()
                        game_name = parts[1].strip()
                        repeat = 1
                        if "repeat" in command:
                            try:
                                repeat = int(command.split("repeat")[-1].strip().split()[0])
                            except:
                                pass
                        self.play_game_action(game_name, action_name, repeat)
                    else:
                        self.speak("Please specify action name and game")
                except Exception as e:
                    self.logger.error(f"Error playing game action: {str(e)}")
                    self.speak("Error playing action")
                return

            # Game control commands
            if any(x in command.replace("-", " ") for x in ["in game", "end game", "endgame", "ingame"]):
                try:
                    # Check for mines navigation
                    if any(x in command for x in ["go to mines", "goto mines", "go mines"]):
                        self.speak("Navigating to mines")
                        self.navigate_to_mines()
                        return
                        
                    # Movement commands
                    if "walk" in command or "move" in command:
                        direction = None
                        duration = 1.0  # default duration
                        
                        # Extract duration if specified
                        if "for" in command:
                            try:
                                duration = float(command.split("for")[1].split()[0])
                            except:
                                pass
                        
                        # Determine direction
                        if "right" in command:
                            self.game_action("stardew valley", "move_right", duration)
                        elif "left" in command:
                            self.game_action("stardew valley", "move_left", duration)
                        elif "up" in command:
                            self.game_action("stardew valley", "move_up", duration)
                        elif "down" in command:
                            self.game_action("stardew valley", "move_down", duration)
                        return
                            
                    # Action commands
                    elif "use tool" in command or "click" in command:
                        self.game_action("stardew valley", "use_tool")
                        return
                    elif "action" in command or "interact" in command:
                        self.game_action("stardew valley", "action")
                        return
                    elif "inventory" in command:
                        self.game_action("stardew valley", "inventory")
                        return
                    elif "menu" in command:
                        self.game_action("stardew valley", "menu")
                        return
                        
                except Exception as e:
                    self.logger.error(f"Error executing game command: {str(e)}")
                    self.speak("Error executing game command")
                return

            self.speak("Command not recognized")
            
        except Exception as e:
            self.logger.error(f"Failed to interpret command: {str(e)}")
            return None







    def execute_actions(self, actions):
        """Execute a list of actions"""
        try:
            for action in actions:
                action_type = action.get('type')
                
                if action_type == 'type':
                    text = action.get('text', '')
                    pyautogui.typewrite(text)
                    pyautogui.press('enter')  # Always press enter after typing
                    time.sleep(0.5)  # Small delay after typing
                
                elif action_type == 'press':
                    key = action.get('key', '')
                    pyautogui.press(key)
                    time.sleep(0.2)
                
                elif action_type == 'find':
                    target = action.get('target')
                    location = self.find_on_screen(target)
                    if not location:
                        self.speak(f"Could not find {target}")
                        return False
                    
                elif action_type == 'click':
                    target = action.get('target')
                    location = self.find_on_screen(target, context='click')
                    if location:
                        x, y = location
                        pyautogui.moveTo(x, y, duration=0.2)
                        pyautogui.click()
                        time.sleep(0.2)
                    else:
                        self.speak(f"Could not find {target}")
                        return False
                
                elif action_type == 'hotkey':
                    keys = action.get('keys', [])
                    pyautogui.hotkey(*keys)
                    time.sleep(0.2)
                
                elif action_type == 'wait':
                    time.sleep(action.get('time', 1))
                
                elif action_type == 'find_and_focus':
                    target = action.get('target')
                    target_location = self.find_on_screen(target)
                    if target_location:
                        x, y = target_location
                        pyautogui.moveTo(x, y, duration=0.2)
                        pyautogui.click()
                        time.sleep(0.2)
                        return True
                    continue
                
                elif action_type == 'smart_search':
                    platform = action.get('platform')
                    query = action.get('query')
                    
                    # Wait for page to load
                    time.sleep(2)
                    
                    # Look for search box
                    search_location = self.scan_for_search()
                    if search_location:
                        x, y = search_location
                        pyautogui.moveTo(x, y, duration=0.2)
                        pyautogui.click()
                    else:
                        self.speak("Could not find search box")
                        return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error executing actions: {str(e)}")
            return False







    def quick_find(self, target, timeout=1):



        """Quickly check for a target with short timeout"""



        try:



            # First try template matching (fastest)



            if target.lower() in self.templates:



                location = self.find_template(self.templates[target.lower()])



                if location:



                    return location



            



            # Quick OCR check



            screenshot = pyautogui.screenshot()



            text_data = pytesseract.image_to_data(



                screenshot,



                output_type=pytesseract.Output.DICT,



                config='--psm 11 --oem 3'  # Fast mode



            )



            



            # Quick text search



            target_lower = target.lower()



            for i, text in enumerate(text_data['text']):



                if text.strip() and text.lower() == target_lower:



                    x = text_data['left'][i] + text_data['width'][i]//2



                    y = text_data['top'][i] + text_data['height'][i]//2



                    return (x, y)



            



            return None



            



        except Exception as e:



            self.logger.error(f"Error in quick find: {str(e)}")



            return None







    def create_template(self, app, filename):



        """Create a template for an application icon"""



        try:



            # Get current mouse position



            x, y = pyautogui.position()

            

            # Find which monitor the cursor is on



            with mss.mss() as sct:



                # Get all monitors



                monitors = sct.monitors[1:]  # Skip the "all monitors" monitor at index 0
                



                # Find current monitor



                current_monitor = None



                for mon in monitors:



                    if (mon["left"] <= x < mon["left"] + mon["width"] and 



                        mon["top"] <= y < mon["top"] + mon["height"]):



                        current_monitor = mon



                        break
                



                if not current_monitor:



                    self.logger.error(f"Mouse position ({x}, {y}) not on any monitor")



                    self.speak("Mouse position invalid")



                    return
                



                # Calculate region relative to the monitor



                region = {



                    "left": max(current_monitor["left"], x - 24),



                    "top": max(current_monitor["top"], y - 24),



                    "width": 48,



                    "height": 48



                }
                



                # Capture the region



                screenshot = sct.grab(region)
                



                # Convert to PIL Image



                from PIL import Image



                screenshot = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
            



            # Enhance the template



            try:



                screenshot = ImageEnhance.Contrast(screenshot).enhance(1.5)



                screenshot = ImageEnhance.Sharpness(screenshot).enhance(1.5)



            except Exception as e:



                self.logger.error(f"Image enhancement failed: {str(e)}")



                self.speak("Failed to process image")



                return

            

            # Save template and update dictionary



            try:



                filepath = os.path.join(self.template_dir, filename)



                screenshot.save(filepath)



                self.templates[app.lower()] = filename
                

                # Save templates to file



                saved_templates_file = os.path.join(self.template_dir, 'saved_templates.json')



                with open(saved_templates_file, 'w') as f:



                    json.dump(self.templates, f, indent=4)
                



                self.logger.info(f"Created template: {filepath}")



                self.speak(f"Template saved for {app}")
                



            except Exception as e:



                self.logger.error(f"Failed to save template: {str(e)}")



                self.speak("Failed to save template")



                return

                

        except Exception as e:



            self.logger.error(f"Error creating template: {str(e)}")



            self.speak("Error creating template")







    def list_templates(self):



        """List all available templates"""



        existing_templates = []



        missing_templates = []



        



        for app, filename in self.templates.items():



            if os.path.exists(os.path.join(self.template_dir, filename)):



                existing_templates.append(app)



            else:



                missing_templates.append(app)



        



        if existing_templates:



            self.speak("Available templates: " + ", ".join(existing_templates))



        if missing_templates:



            self.speak("Missing templates: " + ", ".join(missing_templates))



        if not existing_templates and not missing_templates:



            self.speak("No templates defined")







    def delete_template(self, app):



        """Delete a template"""



        if app in self.templates:



            filepath = os.path.join(self.template_dir, self.templates[app])



            if os.path.exists(filepath):



                try:



                    os.remove(filepath)



                    self.speak(f"Deleted template for {app}")



                    self.logger.info(f"Deleted template: {filepath}")



                except Exception as e:



                    self.speak(f"Failed to delete template for {app}")



                    self.logger.error(f"Error deleting template: {str(e)}")



            else:



                self.speak(f"Template for {app} doesn't exist")



        else:



            self.speak(f"No template defined for {app}")







    def find_on_screen(self, target, context=None):
        """Find something on screen using multiple methods"""
        try:
            self.logger.info(f"Looking for '{target}' on screen")
            
            # Always check templates first
            target_lower = target.lower().strip()
            if target_lower in self.templates:
                self.logger.info(f"Checking template for {target_lower}")
                location = self.find_template(self.templates[target_lower])
                if location:
                    self.logger.info(f"Found template match for {target_lower}")
                    return location
            
            # Fall back to text detection if template not found
            if context == "click":
                self.logger.info("Template not found, trying text detection...")
                screenshot = pyautogui.screenshot()
                
                # Enhanced image preprocessing
                gray = screenshot.convert('L')
                enhanced = ImageEnhance.Contrast(gray).enhance(3.0)  # Increased contrast
                enhanced = ImageEnhance.Sharpness(enhanced).enhance(2.0)
                enhanced = ImageEnhance.Brightness(enhanced).enhance(1.2)
                
                # Try multiple OCR configurations
                configs = [
                    '--psm 3 --oem 3',   # Fully automatic page segmentation
                    '--psm 6 --oem 3',   # Uniform block of text
                    '--psm 11 --oem 3',  # Sparse text
                    '--psm 4 --oem 3',   # Column detection
                ]
                
                for config in configs:
                    text_data = pytesseract.image_to_data(
                        enhanced,
                        output_type=pytesseract.Output.DICT,
                        config=config
                    )
                    
                    # Log found text for debugging
                    self.logger.info(f"=== Found Text (Config: {config}) ===")
                    for i, text in enumerate(text_data['text']):
                        if text.strip():
                            self.logger.info(f"Found text: '{text}' at ({text_data['left'][i]}, {text_data['top'][i]})")
                            
                            # More flexible text matching
                            found_text = text.strip().lower()
                            target_variations = [
                                target_lower,
                                target_lower.replace(" ", ""),
                                ''.join(c for c in target_lower if c.isalnum())
                            ]
                            
                            # Check for exact match, contains, or fuzzy match
                            if (any(var in found_text or found_text in var for var in target_variations) or
                                any(fuzz.ratio(var, found_text) > 80 for var in target_variations)):
                                
                                x = text_data['left'][i]
                                y = text_data['top'][i]
                                w = text_data['width'][i]
                                h = text_data['height'][i]
                                
                                click_x = x + w//2
                                click_y = y + h//2
                                
                                self.logger.info(f"Found text match '{text}' at ({click_x}, {click_y})")
                                return (click_x, click_y)
            
            self.logger.info("No matches found")
            return None
            
        except Exception as e:
            self.logger.error(f"Error finding target: {str(e)}")
            return None







    def find_template(self, name):
        """Find template on screen across all monitors"""
        try:
            name = name.lower()
            if name not in self.templates:
                self.logger.error(f"No template found for: {name}")
                return None
                
            template_path = os.path.join(self.template_dir, self.templates[name])
            if not os.path.exists(template_path):
                self.logger.error(f"Template file not found: {template_path}")
                return None
                
            self.logger.info(f"Looking for template: {template_path}")
            
            # Take screenshot of all monitors using MSS
            with mss.mss() as sct:
                # Get the "all monitors" screenshot
                full_monitor = sct.monitors[0]  # This is the combined view of all monitors
                screenshot = sct.grab(full_monitor)
                
                # Convert to format needed for template matching
                screenshot_np = np.array(screenshot)
                screenshot_bgr = cv2.cvtColor(screenshot_np, cv2.COLOR_BGRA2BGR)
                
                # Load and find template
                template = cv2.imread(template_path)
                result = cv2.matchTemplate(screenshot_bgr, template, cv2.TM_CCOEFF_NORMED)
                _, max_val, _, max_loc = cv2.minMaxLoc(result)
                
                if max_val > 0.8:  # 80% confidence threshold
                    x = max_loc[0] + template.shape[1] // 2
                    y = max_loc[1] + template.shape[0] // 2
                    self.logger.info(f"Found template at ({x}, {y}) with confidence {max_val:.2f}")
                    return (x, y)
                
                self.logger.info(f"Template not found (best match: {max_val:.2f})")
                return None
                
        except Exception as e:
            self.logger.error(f"Error finding template: {str(e)}")
            return None







    def process_word(self, word, bbox, matches, target):



        """Process a complete word and add to matches if relevant"""



        if len(word) >= 2:  # Minimum word length



            # Calculate match ratios



            exact_ratio = fuzz.ratio(target.lower(), word.lower())



            partial_ratio = fuzz.partial_ratio(target.lower(), word.lower())



            token_ratio = fuzz.token_sort_ratio(target.lower(), word.lower())



            



            best_ratio = max(exact_ratio, partial_ratio, token_ratio)



            



            if best_ratio > 75:  # Threshold for matching



                x = bbox[0] + bbox[2]//2



                y = bbox[1] + bbox[3]//2



                



                matches.append({



                    'text': word,



                    'ratio': best_ratio,



                    'x': x,



                    'y': y,



                    'conf': best_ratio,  # Use match ratio as confidence



                    'description': self.get_location_description(x, y, pyautogui.size()[0], pyautogui.size()[1])



                })







    def filter_matches(self, matches):



        """Filter and deduplicate matches"""



        unique_matches = []



        for match in matches:



            is_duplicate = False



            for unique in unique_matches:



                if (abs(match['x'] - unique['x']) < 20 and 



                    abs(match['y'] - unique['y']) < 20):



                    is_duplicate = True



                    if match['ratio'] > unique['ratio']:



                        unique_matches.remove(unique)



                        unique_matches.append(match)



                    break



            if not is_duplicate:



                unique_matches.append(match)



        



        return sorted(unique_matches, key=lambda x: (-x['ratio'], -x['conf']))







    def get_location_description(self, x, y, screen_width, screen_height):



        """Get a human-readable description of a screen location"""



        # Horizontal position



        if x < screen_width * 0.33:



            h_pos = "on the left side"



        elif x > screen_width * 0.66:



            h_pos = "on the right side"



        else:



            h_pos = "in the middle"



            



        # Vertical position



        if y < screen_height * 0.33:



            v_pos = "at the top"



        elif y > screen_height * 0.66:



            v_pos = "at the bottom"



        else:



            v_pos = "in the middle"



            



        return f"{h_pos} {v_pos} of the screen"







    def verify_action(self, condition):



        """Verify that an action was successful"""



        try:



            if "playing" in condition:



                # Could check for video playing indicators



                return True



            elif "opened" in condition:



                # Could check if window/tab is active



                return True



            return False



        except Exception as e:



            self.logger.error(f"Error verifying action: {str(e)}")



            return False







    def process_command(self, command):
        """Process voice commands"""
        command = command.lower()
        self.logger.info(f"Processing command: {command}")
        
        try:
            # Create template command
            if command.startswith("create template"):
                try:
                    _, app = command.split("create template ", 1)
                    filename = f"{app.lower()}_icon.png"
                    self.create_template(app, filename)
                except Exception as e:
                    self.logger.error(f"Error in create template: {str(e)}")
                    self.speak("Error creating template")
                return
            
            # Message command
            if command.startswith("message "):
                try:
                    # Extract recipient and message
                    _, rest = command.split("message ", 1)
                    recipient, message = rest.split(" ", 1)
                    self.logger.info(f"Messaging {recipient}: {message}")
                    
                    # First try to find recipient template directly
                    self.logger.info(f"Looking for {recipient} template...")
                    recipient_pos = self.find_template(recipient)
                    
                    # If not found, try Discord
                    if not recipient_pos:
                        self.logger.info(f"{recipient} not found, trying Discord...")
                        discord_pos = self.find_template("discord")
                        
                        if discord_pos:
                            x, y = discord_pos
                            self.logger.info("Found Discord, clicking...")
                            pyautogui.click(x, y)
                            time.sleep(1)  # Wait for Discord to focus
                            
                            # Now look for recipient template again
                            self.logger.info(f"Looking for {recipient} template in Discord...")
                            recipient_pos = self.find_template(recipient)
                    
                    # If recipient found (either directly or in Discord)
                    if recipient_pos:
                        x, y = recipient_pos
                        self.logger.info(f"Found {recipient}, clicking...")
                        pyautogui.click(x, y)
                        time.sleep(0.5)  # Wait for chat to focus
                        
                        self.logger.info(f"Typing message: {message}")
                        pyautogui.typewrite(message)
                        pyautogui.press('enter')
                        
                        self.speak(f"Message sent to {recipient}")
                    else:
                        self.speak(f"Could not find {recipient}")
                        
                except Exception as e:
                    self.logger.error(f"Error in message command: {str(e)}")
                    self.speak("Error sending message")
                return
            
            # Click command
            if command.startswith("click"):
                try:
                    _, target = command.split("click ", 1)
                    self.logger.info(f"Looking for {target} to click")
                    
                    # Try template first
                    pos = self.find_template(target)
                    if pos:
                        x, y = pos
                        pyautogui.click(x, y)
                        self.speak(f"Clicked {target}")
                        return
                    
                    # Try exact text with high confidence if template not found
                    self.logger.info(f"Template not found, looking for exact text: {target}")
                    screenshot = pyautogui.screenshot()
                    gray = screenshot.convert('L')
                    enhanced = ImageEnhance.Contrast(gray).enhance(2.0)
                    
                    text_data = pytesseract.image_to_data(
                        enhanced,
                        output_type=pytesseract.Output.DICT,
                        config='--psm 11 --oem 3'
                    )
                    
                    best_match = None
                    best_ratio = 0
                    
                    for i, text in enumerate(text_data['text']):
                        if len(text.strip()) < 2:
                            continue
                            
                        ratio = fuzz.ratio(text.lower(), target.lower())
                        if ratio > 95:  # Very high confidence threshold
                            conf = int(text_data['conf'][i])
                            if conf > 60:  # Reasonable OCR confidence
                                x = text_data['left'][i] + text_data['width'][i] // 2
                                y = text_data['top'][i] + text_data['height'][i] // 2
                                best_match = (x, y)
                                best_ratio = ratio
                                self.logger.info(f"Found text match: '{text}' with {ratio}% similarity")
                    
                    if best_match:
                        x, y = best_match
                        pyautogui.click(x, y)
                        self.speak(f"Clicked {target}")
                    else:
                        self.speak(f"Could not find {target}")
                        
                except Exception as e:
                    self.logger.error(f"Error in click command: {str(e)}")
                    self.speak("Error executing click command")
                return
            
            # Search command
            if any(command.startswith(x) for x in ["search", "look up", "find"]):
                try:
                    # Handle both formats:
                    # "search [website] for [query]"
                    # "search for [query] on [website]"
                    
                    if " for " in command:
                        if command.startswith("search for"):
                            # Format: "search for [query] on [website]"
                            search_text = command.replace("search for", "", 1).strip()
                            if " on " in search_text:
                                parts = search_text.split(" on ")
                                query = parts[0].strip()
                                website = parts[1].strip()
                            else:
                                self.speak("Please specify a website using 'on'")
                                return
                        else:
                            # Format: "search [website] for [query]"
                            search_text = command.replace("search", "", 1).strip()
                            parts = search_text.split(" for ")
                            website = parts[0].strip()
                            query = parts[1].strip()
                        
                        self.logger.info(f"Searching {website} for {query}")
                        
                        # First try to find specific website
                        website_pos = self.find_template(website)
                        
                        # If website not found, try Chrome as fallback
                        if not website_pos:
                            self.logger.info(f"{website} not found, trying Chrome...")
                            website_pos = self.find_template("chrome")
                            if website_pos:
                                x, y = website_pos
                                pyautogui.click(x, y)
                                time.sleep(1)  # Wait for Chrome
                                
                                # Type website URL
                                pyautogui.typewrite(f"{website}.com")
                                pyautogui.press('enter')
                                self.logger.info("Waiting for website to load...")
                                time.sleep(5)  # Longer wait for website to load
                        else:
                            x, y = website_pos
                            pyautogui.click(x, y)
                            self.logger.info("Waiting for website to load...")
                            time.sleep(5)  # Wait for website to load
                        
                        # Look for search box
                        self.logger.info("Looking for search box...")
                        search_pos = self.find_text_on_screen("search")
                        if search_pos:
                            x, y = search_pos
                            pyautogui.click(x, y)
                            time.sleep(0.2)  # Wait for cursor
                            pyautogui.typewrite(query)
                            pyautogui.press('enter')
                            self.speak(f"Searching {website} for {query}")
                        else:
                            self.speak("Could not find search box")
                    else:
                        self.speak("Please specify what to search for using 'for'")
                        
                except Exception as e:
                    self.logger.error(f"Error in search command: {str(e)}")
                    self.speak("Error executing search command")
                return
            
            # Type command
            if command.startswith("type "):
                try:
                    text = command.split("type ", 1)[1]
                    self.logger.info(f"Typing: {text}")
                    pyautogui.typewrite(text)
                    time.sleep(0.2)  # Small pause before enter
                    pyautogui.press('enter')
                    self.speak("Text typed")
                except Exception as e:
                    self.logger.error(f"Error in type command: {str(e)}")
                    self.speak("Error typing text")
                return
            
            # Open command
            if command.startswith("open "):
                try:
                    target = command.split("open ", 1)[1]
                    self.logger.info(f"Looking for {target} to open")
                    
                    # Try template first
                    pos = self.find_template(target)
                    if pos:
                        x, y = pos
                        pyautogui.doubleClick(x, y)
                        self.speak(f"Opening {target}")
                        return
                    
                    # Try text if template not found
                    pos = self.find_text_on_screen(target)
                    if pos:
                        x, y = pos
                        pyautogui.doubleClick(x, y)
                        self.speak(f"Opening {target}")
                        return
                    
                    self.speak(f"Could not find {target}")
                except Exception as e:
                    self.logger.error(f"Error in open command: {str(e)}")
                    self.speak("Error opening target")
                return
            
            # Quick YouTube search command
            if command.startswith("quickly search"):
                try:
                    # Extract search query
                    query = command.replace("quickly search", "", 1).strip()
                    self.logger.info(f"Quick searching YouTube for: {query}")
                    
                    # Format the search URL (replace spaces with +)
                    formatted_query = query.replace(" ", "+")
                    url = f"https://www.youtube.com/results?search_query={formatted_query}"
                    
                    # Open URL in default browser
                    webbrowser.open(url)
                    
                    self.speak(f"Searching YouTube for {query}")
                except Exception as e:
                    self.logger.error(f"Error in quick search command: {str(e)}")
                    self.speak("Error performing quick search")
                return

            # Close tab command
            if any(x in command for x in ["close tab", "closed tab"]):
                try:
                    self.logger.info("Closing current tab")
                    pyautogui.hotkey('ctrl', 'w')
                    self.speak("Tab closed")
                except Exception as e:
                    self.logger.error(f"Error closing tab: {str(e)}")
                    self.speak("Error closing tab")
                return
            
            # Clip that command (Windows Game Bar)
            if command.startswith("clip that"):
                try:
                    self.logger.info("Clipping with Windows Game Bar")
                    pyautogui.hotkey('win', 'alt', 'g')
                    self.speak("Clip saved")
                except Exception as e:
                    self.logger.error(f"Error saving clip: {str(e)}")
                    self.speak("Error saving clip")
                return

            # Volume control commands
            if "volume" in command:
                try:
                    # Volume up/down by 10%
                    if "up" in command:
                        self.logger.info("Increasing volume by 10%")
                        pyautogui.press('volumeup', presses=5)  # Each press is ~2%
                        self.speak("Volume increased")
                        return
                        
                    if "down" in command:
                        self.logger.info("Decreasing volume by 10%")
                        pyautogui.press('volumedown', presses=5)  # Each press is ~2%
                        self.speak("Volume decreased")
                        return
                    
                    # Set volume to specific percentage
                    if "%" in command:
                        # Extract number before %
                        try:
                            volume = int(''.join(filter(str.isdigit, command)))
                            if 0 <= volume <= 100:
                                self.logger.info(f"Setting volume to {volume}%")
                                # First mute to get to 0
                                pyautogui.press('volumemute')
                                # Then increase by 2% steps
                                presses = volume // 2
                                if presses > 0:
                                    pyautogui.press('volumeup', presses=presses)
                                self.speak(f"Volume set to {volume} percent")
                            else:
                                self.speak("Volume must be between 0 and 100 percent")
                        except ValueError:
                            self.speak("Invalid volume percentage")
                        return
                        
                except Exception as e:
                    self.logger.error(f"Error controlling volume: {str(e)}")
                    self.speak("Error controlling volume")
                return

            # Mode commands
            if "mode" in command:
                try:
                    if "night" in command:
                        # Night mode
                        self.logger.info("Activating night mode")
                        self.speak("Activating night mode")
                        
                        # Lower system volume
                        pyautogui.press('volumedown', presses=10)
                        
                        # Dim screen (Windows 10/11)
                        pyautogui.hotkey('win', 'a')  # Open action center
                        time.sleep(0.5)
                        pyautogui.click(x=1800, y=500)  # Click brightness slider
                        time.sleep(0.2)
                        pyautogui.press('left', presses=10)  # Lower brightness
                        pyautogui.hotkey('win', 'a')  # Close action center
                        
                        # Enable night light
                        pyautogui.hotkey('win', 'a')
                        time.sleep(0.5)
                        pyautogui.click(x=1800, y=550)  # Click night light button
                        pyautogui.hotkey('win', 'a')
                        
                        self.speak("Night mode activated")
                        
                    elif "work" in command:
                        # Work mode
                        self.logger.info("Activating work mode")
                        self.speak("Activating work mode")
                        
                        # Open necessary applications
                        discord_pos = self.find_template("discord")
                        if discord_pos:
                            x, y = discord_pos
                            pyautogui.click(x, y)
                            time.sleep(1)
                        
                        chrome_pos = self.find_template("chrome")
                        if chrome_pos:
                            x, y = chrome_pos
                            pyautogui.click(x, y)
                            time.sleep(1)
                        
                        # Arrange windows
                        pyautogui.hotkey('win', 'up')  # Maximize current window
                        
                        self.speak("Work mode activated")
                        
                    elif "gaming" in command or "game" in command:
                        # Gaming mode
                        self.logger.info("Activating gaming mode")
                        self.speak("Activating gaming mode")
                        
                        # Increase system volume
                        pyautogui.press('volumeup', presses=10)
                        
                        # Close unnecessary applications
                        pyautogui.hotkey('win', 'd')  # Show desktop
                        
                        # Set high performance power plan
                        os.system("powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c")
                        
                        self.speak("Gaming mode activated. Systems optimized for gaming")
                        
                    else:
                        self.speak("Unknown mode specified")
                        
                except Exception as e:
                    self.logger.error(f"Error activating mode: {str(e)}")
                    self.speak("Mode activation failed")
                return

            # Quick search/research command
            if "lookup" in command or "research" in command:
                try:
                    # Extract query based on which keyword was used
                    if "lookup" in command:
                        query = command.split("lookup", 1)[1].strip()
                    else:
                        query = command.split("research", 1)[1].strip()
                    
                    self.logger.info(f"Searching Google for: {query}")
                    self.speak(f"Looking up {query}")
                    
                    # Format query for URL
                    formatted_query = query.replace(" ", "+")
                    
                    # Open Google search in new tab
                    url = f"https://www.google.com/search?q={formatted_query}"
                    webbrowser.open_new_tab(url)
                    
                    self.speak("I've opened the search results")
                    
                except Exception as e:
                    self.logger.error(f"Error performing search: {str(e)}")
                    self.speak("Error performing search")
                return

            # Answer all questions command
            if any(x in command for x in ["answer all questions", "answer questions", "answer all"]):
                try:
                    self.logger.info("Starting question answering mode")
                    self.answer_questions_interactive()
                except Exception as e:
                    self.logger.error(f"Error in question answering mode: {str(e)}")
                    self.speak("Error processing questions")
                return

            # New question command
            if any(x in command for x in ["i have a question", "ask a question"]):
                try:
                    self.logger.info("Starting question mode")
                    self.speak("What's your question?")
                    
                    # Use the recognizer directly
                    try:
                        with sr.Microphone() as source:
                            self.logger.info("Listening for question...")
                            audio = self.recognizer.listen(source)
                            question = self.recognizer.recognize_google(audio)
                            self.logger.info(f"Heard: '{question}'")
                    except sr.UnknownValueError:
                        self.speak("Sorry, I didn't catch that")
                        return
                    except sr.RequestError:
                        self.speak("Sorry, there was an error processing your question")
                        return
                        
                    self.logger.info(f"Received question: {question}")
                    
                    # Open ChatGPT
                    self.logger.info("Opening ChatGPT...")
                    webbrowser.open('https://chat.openai.com/')
                    time.sleep(5)  # Increased wait time for page load
                    
                    # Type the question
                    pyautogui.typewrite(question)
                    pyautogui.press('enter')
                    
                except Exception as e:
                    self.logger.error(f"Error in question mode: {str(e)}")
                    self.speak("Error processing question")
                return

            # Record macro command
            if "record" in command:
                try:
                    name = command.split("record")[-1].strip()
                    if name:
                        self.current_macro_name = name
                        self.start_recording(name)
                    else:
                        self.speak("Please specify a name for the macro")
                except Exception as e:
                    self.logger.error(f"Error starting macro recording: {str(e)}")
                    self.speak("Error starting recording")
                return

            # Stop recording command
            if any(x in command for x in ["i'm done", "im done", "stop recording"]):
                try:
                    if self.recording:
                        self.stop_recording()
                    else:
                        self.speak("No recording in progress")
                except Exception as e:
                    self.logger.error(f"Error stopping recording: {str(e)}")
                    self.speak("Error stopping recording")
                return

            # Play macro command
            if "play" in command:
                try:
                    name = command.split("play")[-1].strip()
                    if name:
                        self.play_macro(name)
                    else:
                        self.speak("Please specify which macro to play")
                except Exception as e:
                    self.logger.error(f"Error playing macro: {str(e)}")
                    self.speak("Error playing macro")
                return

            # Game automation command
            if any(x in command for x in ["play game", "start game"]):
                try:
                    game = command.split("game")[-1].strip()
                    if game:
                        self.play_game(game)
                    else:
                        self.speak("Please specify which game to play")
                except Exception as e:
                    self.logger.error(f"Error starting game automation: {str(e)}")
                    self.speak("Error starting game")
                return
                
            # Stop game command
            if any(x in command for x in ["stop playing", "stop game"]):
                try:
                    self.stop_game = True
                    self.speak("Stopping game automation")
                except Exception as e:
                    self.logger.error(f"Error stopping game: {str(e)}")
                    self.speak("Error stopping game")
                return

            # Record game action command
            if "record game action" in command:
                try:
                    parts = command.split("record game action")[-1].strip().split("for")
                    if len(parts) == 2:
                        action_name = parts[0].strip()
                        game_name = parts[1].strip()
                        self.record_game_action(game_name, action_name)
                    else:
                        self.speak("Please specify action name and game")
                except Exception as e:
                    self.logger.error(f"Error starting game recording: {str(e)}")
                    self.speak("Error starting recording")
                return

            # Play game action command
            if "play game action" in command:
                try:
                    parts = command.split("play game action")[-1].strip().split("for")
                    if len(parts) == 2:
                        action_name = parts[0].strip()
                        game_name = parts[1].strip()
                        repeat = 1
                        if "repeat" in command:
                            try:
                                repeat = int(command.split("repeat")[-1].strip().split()[0])
                            except:
                                pass
                        self.play_game_action(game_name, action_name, repeat)
                    else:
                        self.speak("Please specify action name and game")
                except Exception as e:
                    self.logger.error(f"Error playing game action: {str(e)}")
                    self.speak("Error playing action")
                return

            # Game control commands
            if any(x in command.replace("-", " ") for x in ["in game", "end game", "endgame", "ingame"]):
                try:
                    # Check for mines navigation
                    if any(x in command for x in ["go to mines", "goto mines", "go mines"]):
                        self.speak("Navigating to mines")
                        self.navigate_to_mines()
                        return
                        
                    # Movement commands
                    if "walk" in command or "move" in command:
                        direction = None
                        duration = 1.0  # default duration
                        
                        # Extract duration if specified
                        if "for" in command:
                            try:
                                duration = float(command.split("for")[1].split()[0])
                            except:
                                pass
                        
                        # Determine direction
                        if "right" in command:
                            self.game_action("stardew valley", "move_right", duration)
                        elif "left" in command:
                            self.game_action("stardew valley", "move_left", duration)
                        elif "up" in command:
                            self.game_action("stardew valley", "move_up", duration)
                        elif "down" in command:
                            self.game_action("stardew valley", "move_down", duration)
                        return
                            
                    # Action commands
                    elif "use tool" in command or "click" in command:
                        self.game_action("stardew valley", "use_tool")
                        return
                    elif "action" in command or "interact" in command:
                        self.game_action("stardew valley", "action")
                        return
                    elif "inventory" in command:
                        self.game_action("stardew valley", "inventory")
                        return
                    elif "menu" in command:
                        self.game_action("stardew valley", "menu")
                        return
                        
                except Exception as e:
                    self.logger.error(f"Error executing game command: {str(e)}")
                    self.speak("Error executing game command")
                return

            self.speak("Command not recognized")
            
        except Exception as e:
            self.logger.error(f"Error processing command: {str(e)}")
            self.speak("Error processing command")







    def find_text_on_screen(self, target_text):
        """Find text on screen across all monitors"""
        try:
            # Take screenshot of all monitors using MSS
            with mss.mss() as sct:
                # Get the "all monitors" screenshot
                full_monitor = sct.monitors[0]  # This is the combined view of all monitors
                screenshot = sct.grab(full_monitor)
                
                # Convert to PIL Image for text detection
                from PIL import Image
                screenshot = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
            
            # Convert to grayscale and enhance
            gray = screenshot.convert('L')
            enhanced = ImageEnhance.Contrast(gray).enhance(2.0)
            
            # Get text data
            text_data = pytesseract.image_to_data(
                enhanced,
                output_type=pytesseract.Output.DICT,
                config='--psm 11 --oem 3'
            )
            
            # Process results
            matches = []
            target_text = target_text.lower()
            
            for i, text in enumerate(text_data['text']):
                if len(text.strip()) < 2:
                    continue
                    
                ratio = fuzz.ratio(text.lower(), target_text)
                if ratio > 80:  # 80% similarity threshold
                    conf = int(text_data['conf'][i])
                    if conf > 60:  # 60% confidence threshold
                        x = text_data['left'][i] + text_data['width'][i] // 2
                        y = text_data['top'][i] + text_data['height'][i] // 2
                        matches.append({
                            'text': text,
                            'x': x,
                            'y': y,
                            'conf': conf,
                            'ratio': ratio
                        })
            
            if matches:
                # Sort by confidence and similarity
                best_match = max(matches, key=lambda x: (x['conf'], x['ratio']))
                self.logger.info(f"Found text match: '{best_match['text']}' at ({best_match['x']}, {best_match['y']})")
                return best_match['x'], best_match['y']
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error in text detection: {str(e)}")
            return None







    def run(self):
        """Main loop of the assistant"""
        self.logger.info("Starting Voice Assistant")
        self.speak("Jarvis online")
        self.logger.info("Listening for wake word 'Jarvis'")
        print("\nSay 'Jarvis' or 'Jarvis, command' to activate")
        
        # Initialize microphone with more lenient settings
        mic = sr.Microphone()
        self.recognizer.energy_threshold = 500  # Lower threshold for easier detection
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.dynamic_energy_adjustment_damping = 0.25
        self.recognizer.dynamic_energy_ratio = 1.2
        self.recognizer.pause_threshold = 1.0
        self.recognizer.non_speaking_duration = 0.5
        self.recognizer.phrase_threshold = 0.3
        
        # Initial calibration
        print("Calibrating microphone...")
        with mic as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
        print("Microphone calibrated")
        
        # Define wake words
        wake_words = ["jarvis", "jar", "travis", "javis"]
        
        try:
            while True:
                try:
                    # Listen for wake word or full command
                    with mic as source:
                        print("Listening...")
                        audio = self.recognizer.listen(
                            source, 
                            phrase_time_limit=5,  # Longer to catch full command
                            timeout=None
                        )
                    
                    try:
                        text = self.recognizer.recognize_google(audio, language="en-US")
                        print(f"\nHeard: '{text}'")
                        self.logger.info(f"Recognized: '{text}'")
                        
                        # Check for wake word in text
                        text_lower = text.lower()
                        if any(word in text_lower for word in wake_words):
                            # Check if there's a command after the wake word
                            for wake_word in wake_words:
                                if wake_word in text_lower:
                                    # Split at wake word and check for command
                                    parts = text_lower.split(wake_word, 1)
                                    if len(parts) > 1 and parts[1].strip():
                                        # Process command directly
                                        command = parts[1].strip(' ,.?!')
                                        print(f"Command: '{command}'")
                                        self.logger.info(f"Command received: '{command}'")
                                        self.process_command(command)
                                    else:
                                        # No command found, wait for one
                                        self.speak("Yes sir?")
                                        with mic as source:
                                            print("\nListening for command...")
                                            command_audio = self.recognizer.listen(
                                                source,
                                                timeout=5,
                                                phrase_time_limit=10
                                            )
                                            command = self.recognizer.recognize_google(command_audio)
                                            print(f"Command: '{command}'")
                                            self.logger.info(f"Command received: '{command}'")
                                            self.process_command(command)
                                    break
                            print("\nSay 'Jarvis' or 'Jarvis, command' to activate")
                            
                    except sr.UnknownValueError:
                        print(".", end="", flush=True)
                        continue
                    except sr.RequestError:
                        print("x", end="", flush=True)
                        continue
                        
                except Exception as e:
                    if "connection failed" not in str(e).lower():
                        self.logger.error(f"Error in main loop: {str(e)}")
                    time.sleep(0.1)
                    continue
                    
        except KeyboardInterrupt:
            self.logger.info("Shutting down Voice Assistant (Ctrl+C detected)")
            print("\nShutting down Voice Assistant...")
        finally:
            self.logger.info("Voice Assistant shutdown complete")







    def answer_all_questions(self):
        try:
            self.logger.info("Starting to scan for questions")
            questions_answered = set()
            
            # Initialize GPT4All
            try:
                self.logger.info("Initializing GPT4All model...")
                model_name = 'mistral-7b-instruct-v0.1.Q4_0.gguf'
                model = GPT4All(model_name, allow_download=True, n_threads=8)
                self.logger.info(f"Model loaded: {model_name}")
            except Exception as e:
                self.logger.error(f"Error initializing GPT4All: {str(e)}")
                self.speak("Error initializing AI model")
                return

            # Take screenshot
            with mss.mss() as sct:
                full_monitor = sct.monitors[0]
                screenshot = sct.grab(full_monitor)
                screenshot = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
            
            # Convert to grayscale for better OCR
            screenshot = screenshot.convert('L')
            
            # Get text with simpler settings
            text_data = pytesseract.image_to_data(
                screenshot,
                output_type=pytesseract.Output.DICT,
                config='--psm 6'
            )
            
            # Find all questions first
            questions = []
            for i, text in enumerate(text_data['text']):
                text = text.strip()
                if not text:
                    continue
                
                # Look for question patterns
                if (text.endswith('?') or 
                    text.lower().startswith(('what', 'when', 'where', 'why', 'how'))):
                    
                    # Get full line
                    line_num = text_data['line_num'][i]
                    full_question = []
                    
                    # Look backwards
                    j = i
                    while j >= 0 and text_data['line_num'][j] == line_num:
                        if text_data['text'][j].strip():
                            full_question.insert(0, text_data['text'][j].strip())
                        j -= 1
                    
                    # Look forwards
                    j = i + 1
                    while j < len(text_data['text']) and text_data['line_num'][j] == line_num:
                        if text_data['text'][j].strip():
                            full_question.append(text_data['text'][j].strip())
                        j += 1
                    
                    question_text = ' '.join(full_question)
                    if len(question_text) > 10:  # Minimum length check
                        self.logger.info(f"Found question: {question_text}")
                        questions.append({
                            'text': question_text,
                            'x': text_data['left'][i],
                            'y': text_data['top'][i],
                            'width': text_data['width'][i],
                            'height': text_data['height'][i]
                        })
            
            if not questions:
                self.logger.error("No questions found")
                return
            
            self.logger.info(f"Found {len(questions)} questions")
            
            # Calculate answer column offset (fixed distance from question)
            answer_offset = 400  # Pixels to the right of question start
            
            # Process questions
            for question in questions:
                if question['text'] in questions_answered:
                    continue
                
                try:
                    prompt = f"Question: {question['text']}\nAnswer:"
                    response = model.generate(
                        prompt,
                        max_tokens=200,
                        temp=0.7,
                        streaming=False
                    )
                    
                    # Click in answer area
                    click_x = question['x'] + answer_offset
                    click_y = question['y'] + question['height'] // 2
                    
                    self.logger.info(f"Clicking at ({click_x}, {click_y})")
                    pyautogui.click(click_x, click_y)
                    time.sleep(0.5)
                    
                    pyautogui.typewrite(response.strip())
                    pyautogui.press('enter')
                    
                    questions_answered.add(question['text'])
                    time.sleep(1)
                    
                except Exception as e:
                    self.logger.error(f"Error answering question: {str(e)}")
                    continue
            
            self.speak(f"Finished answering {len(questions)} questions")
            
        except Exception as e:
            self.logger.error(f"Error in answer all questions: {str(e)}")
            self.speak("Error processing questions")







    def answer_questions_interactive(self):
        try:
            self.logger.info("Starting interactive question answering mode")
            questions_answered = set()
            last_clipboard = ""
            waiting_for_first = True
            
            # Initialize GPT4All
            try:
                self.logger.info("Initializing GPT4All model...")
                model_name = 'mistral-7b-instruct-v0.1.Q4_0.gguf'
                model = GPT4All(model_name, allow_download=True, n_threads=8)
                self.logger.info(f"Model loaded: {model_name}")
            except Exception as e:
                self.logger.error(f"Error initializing GPT4All: {str(e)}")
                self.speak("Error initializing AI model")
                return

            self.speak("Copy first question to begin")
            
            # Wait for first Ctrl+C
            while waiting_for_first:
                current_clipboard = pyperclip.paste().strip()
                if current_clipboard:
                    waiting_for_first = False
                    last_clipboard = current_clipboard
                    self.logger.info("First question copied, starting monitoring")
                    break
                time.sleep(0.1)
            
            last_copy_time = time.time()
            
            # Monitor for subsequent clipboard changes
            while True:
                try:
                    current_clipboard = pyperclip.paste().strip()
                    
                    # If we got new clipboard content
                    if current_clipboard and current_clipboard != last_clipboard:
                        current_time = time.time()
                        last_clipboard = current_clipboard
                        last_copy_time = current_time
                        
                        self.logger.info(f"Got question: {current_clipboard}")
                        
                        # Generate answer with better prompt
                        prompt = (
                            "You are a knowledgeable assistant who gives accurate, concise answers. "
                            "If you're not sure about something, say so rather than making up information.\n\n"
                            f"Question: {current_clipboard}\n"
                            "Answer:"
                        )
                        
                        response = model.generate(
                            prompt,
                            max_tokens=200,
                            temp=0.3,  # Lower temperature for more focused answers
                            streaming=False
                        )
                        
                        # Longer pause for cursor positioning
                        time.sleep(2)
                        
                        # Type the answer
                        pyautogui.typewrite(response.strip())
                        pyautogui.press('enter')
                        
                        questions_answered.add(current_clipboard)
                        time.sleep(0.2)
                    
                    # Check if we've been idle too long
                    if time.time() - last_copy_time > 10:
                        self.logger.info("No new questions for 10 seconds, stopping")
                        break
                    
                    time.sleep(0.1)
                    
                except Exception as e:
                    self.logger.error(f"Error processing question: {str(e)}")
                    continue
            
            self.speak(f"Finished answering {len(questions_answered)} questions")
            
        except Exception as e:
            self.logger.error(f"Error in interactive question answering: {str(e)}")
            self.speak("Error processing questions")







    def load_macros(self):
        """Load saved macros from files"""
        try:
            for filename in os.listdir(self.macros_dir):
                if filename.endswith('.json'):
                    with open(os.path.join(self.macros_dir, filename), 'r') as f:
                        macro_name = filename[:-5]  # Remove .json
                        self.macros[macro_name] = json.load(f)
            self.logger.info(f"Loaded {len(self.macros)} macros")
        except Exception as e:
            self.logger.error(f"Error loading macros: {str(e)}")







    def start_recording(self, name):
        """Start recording a new macro"""
        try:
            self.recording = True
            self.current_recording = []
            self.recording_start_time = time.time()
            
            # Start listener threads for mouse and keyboard
            from pynput import mouse, keyboard
            
            def on_move(x, y):
                if self.recording:
                    self.current_recording.append({
                        'type': 'move',
                        'x': x,
                        'y': y,
                        'time': time.time() - self.recording_start_time
                    })
            
            def on_click(x, y, button, pressed):
                if self.recording:
                    self.current_recording.append({
                        'type': 'click',
                        'x': x,
                        'y': y,
                        'button': str(button),
                        'pressed': pressed,
                        'time': time.time() - self.recording_start_time
                    })
            
            def on_scroll(x, y, dx, dy):
                if self.recording:
                    self.current_recording.append({
                        'type': 'scroll',
                        'x': x,
                        'y': y,
                        'dx': dx,
                        'dy': dy,
                        'time': time.time() - self.recording_start_time
                    })
            
            def on_press(key):
                if self.recording:
                    self.current_recording.append({
                        'type': 'keypress',
                        'key': str(key),
                        'time': time.time() - self.recording_start_time
                    })
            
            def on_release(key):
                if self.recording:
                    self.current_recording.append({
                        'type': 'keyrelease',
                        'key': str(key),
                        'time': time.time() - self.recording_start_time
                    })
            
            # Start listeners
            self.mouse_listener = mouse.Listener(
                on_move=on_move,
                on_click=on_click,
                on_scroll=on_scroll
            )
            self.keyboard_listener = keyboard.Listener(
                on_press=on_press,
                on_release=on_release
            )
            
            self.mouse_listener.start()
            self.keyboard_listener.start()
            
            self.logger.info(f"Started recording macro: {name}")
            self.speak(f"Recording macro {name}")
            
        except Exception as e:
            self.logger.error(f"Error starting recording: {str(e)}")
            self.speak("Error starting recording")
            self.recording = False







    def stop_recording(self):
        """Stop recording and save the macro"""
        try:
            if not self.recording:
                return
                
            self.recording = False
            name = self.current_macro_name
            
            # Stop listeners
            if hasattr(self, 'mouse_listener'):
                self.mouse_listener.stop()
            if hasattr(self, 'keyboard_listener'):
                self.keyboard_listener.stop()
            
            # Save macro
            if self.current_recording:
                self.macros[name] = self.current_recording
                filepath = os.path.join(self.macros_dir, f"{name}.json")
                with open(filepath, 'w') as f:
                    json.dump(self.current_recording, f)
                self.logger.info(f"Saved macro: {name}")
                self.speak(f"Macro {name} saved")
            else:
                self.logger.info("No actions recorded")
                self.speak("No actions were recorded")
                
        except Exception as e:
            self.logger.error(f"Error saving macro: {str(e)}")
            self.speak("Error saving macro")







    def play_macro(self, name):
        """Play back a recorded macro"""
        try:
            if name not in self.macros:
                self.logger.error(f"Macro '{name}' not found")
                self.speak(f"Macro {name} not found")
                return
                
            self.logger.info(f"Playing macro: {name}")
            self.speak(f"Playing macro {name}")
            
            # Initialize keyboard controller for game inputs
            kb_controller = keyboard.Controller()
            
            actions = self.macros[name]
            start_time = time.time()
            
            for action in actions:
                # Calculate exact time this action should occur
                target_time = start_time + action['time']
                current_time = time.time()
                
                # If we're ahead of schedule, wait precisely
                if current_time < target_time:
                    time.sleep(target_time - current_time)
                
                # Perform action without any artificial delays
                if action['type'] == 'move':
                    pyautogui.moveTo(action['x'], action['y'], _pause=False)
                elif action['type'] == 'click':
                    if action['pressed']:
                        pyautogui.click(x=action['x'], y=action['y'], _pause=False)
                elif action['type'] == 'scroll':
                    pyautogui.scroll(int(action['dy'] * 100), _pause=False)
                elif action['type'] == 'keypress':
                    # Use pynput for keyboard input instead of pyautogui
                    key = action['key'].replace("'", "")
                    try:
                        # Handle special keys
                        if len(key) > 1:  # Special key
                            key = getattr(keyboard.Key, key.lower(), key)
                        kb_controller.press(key)
                    except Exception as e:
                        self.logger.error(f"Key press error: {str(e)}")
                elif action['type'] == 'keyrelease':
                    key = action['key'].replace("'", "")
                    try:
                        if len(key) > 1:  # Special key
                            key = getattr(keyboard.Key, key.lower(), key)
                        kb_controller.release(key)
                    except Exception as e:
                        self.logger.error(f"Key release error: {str(e)}")
            
            self.logger.info(f"Finished playing macro: {name}")
            self.speak("Macro complete")
            
        except Exception as e:
            self.logger.error(f"Error playing macro: {str(e)}")
            self.speak("Error playing macro")







    def play_game(self, game_name):
        """Play a game with automated controls"""
        try:
            self.logger.info(f"Starting game automation for: {game_name}")
            self.speak(f"Starting {game_name} automation")
            
            kb_controller = keyboard.Controller()
            mouse_controller = mouse.Controller()
            
            if game_name.lower() == "stardew valley":
                # Basic Stardew Valley automation
                while True:  # Can be stopped with "Jarvis stop playing"
                    try:
                        # Example automation:
                        # Walk right
                        kb_controller.press('d')
                        time.sleep(2)
                        kb_controller.release('d')
                        
                        # Use tool
                        mouse_controller.click(mouse.Button.left)
                        time.sleep(0.5)
                        
                        # Walk down
                        kb_controller.press('s')
                        time.sleep(1)
                        kb_controller.release('s')
                        
                    except Exception as e:
                        self.logger.error(f"Game action error: {str(e)}")
                        continue
            
            else:
                self.speak(f"No automation profile for {game_name}")
                return
                
        except Exception as e:
            self.logger.error(f"Error in game automation: {str(e)}")
            self.speak("Error controlling game")







    def load_game_actions(self):
        """Load saved game actions and patterns"""
        try:
            for filename in os.listdir(self.game_actions_dir):
                if filename.endswith('.json'):
                    with open(os.path.join(self.game_actions_dir, filename), 'r') as f:
                        game_name = filename[:-5]
                        self.game_actions[game_name] = json.load(f)
            self.logger.info(f"Loaded actions for games: {list(self.game_actions.keys())}")
        except Exception as e:
            self.logger.error(f"Error loading game actions: {str(e)}")







    def record_game_action(self, game_name, action_name):
        """Record a specific game action or pattern"""
        try:
            self.logger.info(f"Recording game action '{action_name}' for {game_name}")
            self.speak(f"Recording {action_name}. Press Ctrl+C when done")
            
            self.game_recording = True
            current_recording = []
            start_time = time.time()
            
            # Initialize controllers
            kb_controller = keyboard.Controller()
            mouse_controller = mouse.Controller()
            
            # Start listeners
            def on_move(x, y):
                if self.game_recording:
                    current_recording.append({
                        'type': 'move',
                        'x': x,
                        'y': y,
                        'time': time.time() - start_time
                    })
            
            def on_click(x, y, button, pressed):
                if self.game_recording:
                    current_recording.append({
                        'type': 'click',
                        'x': x,
                        'y': y,
                        'button': str(button),
                        'pressed': pressed,
                        'time': time.time() - start_time
                    })
            
            def on_press(key):
                if self.game_recording:
                    current_recording.append({
                        'type': 'keypress',
                        'key': str(key),
                        'time': time.time() - start_time
                    })
            
            def on_release(key):
                if self.game_recording:
                    current_recording.append({
                        'type': 'keyrelease',
                        'key': str(key),
                        'time': time.time() - start_time
                    })
                    # Stop recording on Ctrl+C
                    if key == keyboard.Key.ctrl and keyboard.Key.c:
                        return False
            
            # Start listeners
            with mouse.Listener(on_move=on_move, on_click=on_click) as m_listener:
                with keyboard.Listener(on_press=on_press, on_release=on_release) as k_listener:
                    k_listener.join()
            
            # Save the recorded action
            if game_name not in self.game_actions:
                self.game_actions[game_name] = {}
            
            self.game_actions[game_name][action_name] = current_recording
            
            # Save to file
            with open(os.path.join(self.game_actions_dir, f"{game_name}.json"), 'w') as f:
                json.dump(self.game_actions[game_name], f)
            
            self.game_recording = False
            self.speak(f"Action {action_name} recorded")
            
        except Exception as e:
            self.logger.error(f"Error recording game action: {str(e)}")
            self.speak("Error recording action")
            self.game_recording = False







    def play_game_action(self, game_name, action_name, repeat=1):
        """Play a recorded game action"""
        try:
            if game_name not in self.game_actions or action_name not in self.game_actions[game_name]:
                self.speak(f"Action {action_name} not found")
                return
            
            self.logger.info(f"Playing game action: {action_name}")
            actions = self.game_actions[game_name][action_name]
            
            kb_controller = keyboard.Controller()
            mouse_controller = mouse.Controller()
            
            for _ in range(repeat):
                if self.stop_game:
                    break
                    
                start_time = time.time()
                for action in actions:
                    if self.stop_game:
                        break
                        
                    # Wait for correct timing
                    target_time = start_time + action['time']
                    current_time = time.time()
                    if current_time < target_time:
                        time.sleep(target_time - current_time)
                    
                    # Execute action
                    if action['type'] == 'move':
                        mouse_controller.position = (action['x'], action['y'])
                    elif action['type'] == 'click':
                        button = getattr(mouse.Button, action['button'].split('.')[-1])
                        if action['pressed']:
                            mouse_controller.press(button)
                        else:
                            mouse_controller.release(button)
                    elif action['type'] == 'keypress':
                        key = action['key'].replace("'", "")
                        if len(key) > 1:
                            key = getattr(keyboard.Key, key.lower(), key)
                        kb_controller.press(key)
                    elif action['type'] == 'keyrelease':
                        key = action['key'].replace("'", "")
                        if len(key) > 1:
                            key = getattr(keyboard.Key, key.lower(), key)
                        kb_controller.release(key)
            
            self.speak("Action complete")
            
        except Exception as e:
            self.logger.error(f"Error playing game action: {str(e)}")
            self.speak("Error playing action")

    def navigate_to_mines(self):
        """Navigate to mines using basic movement pattern"""
        try:
            self.logger.info("Starting navigation to mines")
            
            # Basic movement sequence for farm to mines
            movements = [
                ('move_up', 3),     # Move up through farm
                ('move_right', 2),  # To bus stop
                ('move_up', 2),     # To mountain path
                ('move_right', 3),  # To mines entrance
            ]
            
            for direction, duration in movements:
                self.logger.info(f"Moving {direction} for {duration} seconds")
                self.game_action("stardew valley", direction, duration)
                time.sleep(0.5)  # Brief pause between movements
            
            self.speak("Movement sequence complete")
            
        except Exception as e:
            self.logger.error(f"Navigation error: {str(e)}")
            self.speak("Error during navigation")







if __name__ == "__main__":



    try:



        assistant = VoiceAssistant()



        assistant.run()



    except Exception as e:



        print(f"Failed to start Voice Assistant: {str(e)}")
