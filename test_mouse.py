import pyautogui
import time

print("Testing PyAutoGUI mouse control...")
print(f"Current mouse position: {pyautogui.position()}")

print("Moving mouse right...")
pyautogui.moveRel(100, 0, duration=1)

time.sleep(1)

print("Moving mouse left...")
pyautogui.moveRel(-100, 0, duration=1)

print("Test complete") 