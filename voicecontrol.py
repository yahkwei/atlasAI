import tkinter as tk
from tkinter import ttk, scrolledtext
import threading
from assistant import VoiceAssistant
import sys
import os

class ModernTheme:
    # Colors
    BG_COLOR = "#f0f0f0"
    ACCENT_COLOR = "#2196F3"  # Material Blue
    ERROR_COLOR = "#f44336"   # Material Red
    SUCCESS_COLOR = "#4CAF50" # Material Green
    TEXT_COLOR = "#212121"    # Dark Gray
    SECONDARY_TEXT = "#757575"
    
    # Fonts
    TITLE_FONT = ("Segoe UI", 14, "bold")
    HEADER_FONT = ("Segoe UI", 12, "bold")
    NORMAL_FONT = ("Segoe UI", 10)
    MONO_FONT = ("Consolas", 10)

class VoiceAssistantApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Voice Control Assistant")
        self.root.geometry("700x600")
        self.root.configure(bg=ModernTheme.BG_COLOR)
        
        # Apply modern theme
        style = ttk.Style()
        style.configure("Modern.TFrame", background=ModernTheme.BG_COLOR)
        style.configure("Modern.TLabelframe", background=ModernTheme.BG_COLOR)
        style.configure("Modern.TLabelframe.Label", 
                       font=ModernTheme.HEADER_FONT, 
                       foreground=ModernTheme.ACCENT_COLOR)
        style.configure("Modern.TButton", 
                       font=ModernTheme.NORMAL_FONT,
                       padding=10)
        style.configure("Status.TLabel", 
                       font=ModernTheme.HEADER_FONT,
                       background=ModernTheme.BG_COLOR)
        
        # Create main frame with padding
        self.main_frame = ttk.Frame(root, padding="20", style="Modern.TFrame")
        self.main_frame.grid(row=0, column=0, sticky="nsew")
        
        # Title
        title_label = ttk.Label(
            self.main_frame,
            text="Voice Control Assistant",
            font=ModernTheme.TITLE_FONT,
            foreground=ModernTheme.ACCENT_COLOR,
            style="Status.TLabel"
        )
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # Status indicators frame
        self.status_frame = ttk.LabelFrame(
            self.main_frame,
            text="Status",
            padding="15",
            style="Modern.TLabelframe"
        )
        self.status_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 15))
        
        # Listening indicator with custom colors
        self.listening_var = tk.StringVar(value="⬤ Not Listening")
        self.listening_label = ttk.Label(
            self.status_frame,
            textvariable=self.listening_var,
            font=ModernTheme.HEADER_FONT,
            foreground=ModernTheme.ERROR_COLOR,
            style="Status.TLabel"
        )
        self.listening_label.grid(row=0, column=0, padx=20)
        
        # Assistant status
        self.status_var = tk.StringVar(value="Press Start to begin")
        self.status_label = ttk.Label(
            self.status_frame,
            textvariable=self.status_var,
            font=ModernTheme.NORMAL_FONT,
            style="Status.TLabel"
        )
        self.status_label.grid(row=0, column=1, padx=20)
        
        # Instructions frame with modern styling
        self.instructions_frame = ttk.LabelFrame(
            self.main_frame,
            text="Quick Guide",
            padding="15",
            style="Modern.TLabelframe"
        )
        self.instructions_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 15))
        
        instructions_text = (
            "① Click 'Start Assistant' to begin\n"
            "② Hold Ctrl key when you want to speak\n"
            "③ Release Ctrl when you're done speaking\n"
            "④ Watch the activity log for feedback"
        )
        ttk.Label(
            self.instructions_frame,
            text=instructions_text,
            font=ModernTheme.NORMAL_FONT,
            style="Status.TLabel"
        ).grid(row=0, column=0, sticky="w")
        
        # Activity Log with modern styling
        self.log_frame = ttk.LabelFrame(
            self.main_frame,
            text="Activity Log",
            padding="15",
            style="Modern.TLabelframe"
        )
        self.log_frame.grid(row=3, column=0, columnspan=2, sticky="nsew", pady=(0, 15))
        
        # Custom style for log text
        self.log_text = scrolledtext.ScrolledText(
            self.log_frame,
            height=15,
            width=70,
            font=ModernTheme.MONO_FONT,
            wrap=tk.WORD,
            bg="white",
            relief="flat"
        )
        self.log_text.grid(row=0, column=0, sticky="nsew")
        
        # Control buttons frame
        self.button_frame = ttk.Frame(self.main_frame, style="Modern.TFrame")
        self.button_frame.grid(row=4, column=0, columnspan=2, sticky="ew")
        
        # Modern styled buttons
        self.running = False
        self.button_var = tk.StringVar(value="Start Assistant")
        self.control_button = ttk.Button(
            self.button_frame,
            textvariable=self.button_var,
            command=self.toggle_assistant,
            width=25,
            style="Modern.TButton"
        )
        self.control_button.grid(row=0, column=0, padx=5)
        
        self.clear_button = ttk.Button(
            self.button_frame,
            text="Clear Log",
            command=self.clear_log,
            width=25,
            style="Modern.TButton"
        )
        self.clear_button.grid(row=0, column=1, padx=5)
        
        # Configure grid weights
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(1, weight=1)
        self.main_frame.grid_rowconfigure(3, weight=1)
        
        # Initialize assistant
        self.assistant = None
        self.assistant_thread = None
        
        # Set up periodic status check
        self.root.after(100, self.check_status)
        
    def log_message(self, message, level="INFO"):
        """Add message to log display with timestamp and level"""
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        
        # Color coding for different message levels
        colors = {
            "INFO": "black",
            "ERROR": "red",
            "COMMAND": "blue",
            "SPEECH": "green"
        }
        
        self.log_text.tag_config(level, foreground=colors.get(level, "black"))
        
        log_entry = f"[{timestamp}] {message}\n"
        self.log_text.insert(tk.END, log_entry, level)
        self.log_text.see(tk.END)
        
    def clear_log(self):
        """Clear the activity log"""
        self.log_text.delete(1.0, tk.END)
        self.log_message("Log cleared")
        
    def check_status(self):
        """Periodically check assistant status"""
        if self.assistant and hasattr(self.assistant, 'is_listening'):
            if self.assistant.is_listening:
                self.listening_var.set("⬤ Listening")
                self.listening_label.configure(foreground=ModernTheme.SUCCESS_COLOR)
            else:
                self.listening_var.set("⬤ Not Listening")
                self.listening_label.configure(foreground=ModernTheme.ERROR_COLOR)
        
        self.root.after(100, self.check_status)
        
    def update_status(self, status):
        """Update status label"""
        self.status_var.set(status)
        
    def toggle_assistant(self):
        """Start or stop the voice assistant"""
        if not self.running:
            # Start assistant
            self.running = True
            self.button_var.set("Stop Assistant")
            self.update_status("Starting...")
            self.log_message("Initializing voice assistant...")
            
            try:
                # Create and start assistant in separate thread
                self.assistant = VoiceAssistant()
                
                # Override assistant's logging
                def log_override(message):
                    self.log_message(message)
                self.assistant.log_message = log_override
                
                self.assistant_thread = threading.Thread(target=self.run_assistant)
                self.assistant_thread.daemon = True
                self.assistant_thread.start()
                
            except Exception as e:
                self.log_message(f"Failed to start assistant: {str(e)}", "ERROR")
                self.running = False
                self.button_var.set("Start Assistant")
                
        else:
            # Stop assistant
            self.running = False
            self.button_var.set("Start Assistant")
            self.update_status("Stopped")
            self.log_message("Voice assistant stopped")
            self.listening_var.set("⬤ Not Listening")
            
            if self.assistant:
                self.assistant.stop()
                self.assistant = None
    
    def run_assistant(self):
        """Run the assistant in a separate thread"""
        try:
            self.update_status("Ready - Hold Ctrl to speak")
            self.log_message("Voice assistant ready")
            self.assistant.run()
        except Exception as e:
            self.log_message(f"Error: {str(e)}", "ERROR")
            self.update_status("Error occurred")
            self.running = False
            self.button_var.set("Start Assistant")

def main():
    root = tk.Tk()
    app = VoiceAssistantApp(root)
    root.mainloop()

if __name__ == "__main__":
    main() 