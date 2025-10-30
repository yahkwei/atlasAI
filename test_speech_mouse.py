import pyttsx3
import pyautogui
import time

# Initialize text-to-speech
engine = pyttsx3.init()

print("Testing combined speech and mouse movement...")

# Test 1: Speech then mouse
print("Test 1: Speech then mouse")
engine.say("Starting test one")
engine.runAndWait()
pyautogui.moveRel(100, 0, duration=1)
print("Moved right")

time.sleep(1)

# Test 2: Mouse then speech
print("Test 2: Mouse then speech")
pyautogui.moveRel(-100, 0, duration=1)
print("Moved left")
engine.say("Test complete")
engine.runAndWait()

print("Combined test complete") 