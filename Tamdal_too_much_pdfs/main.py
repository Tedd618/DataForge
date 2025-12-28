import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import threading
import os
from processor import WorkbookProcessor

class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command=None, width=200, height=50, corner_radius=25, bg_color="#007AFF", fg_color="white", hover_color="#0062CC", parent_bg=None):
        # Allow explicit parent_bg or try to find it
        if parent_bg is None:
            try:
                # Try getting background from ttk style or widget
                parent_bg = parent.cget('background')
            except:
                parent_bg = "white" # Fallback
                
        super().__init__(parent, borderwidth=0, relief="flat", highlightthickness=0, bg=parent_bg)
        self.command = command
        self.text = text
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.fg_color = fg_color
        self.corner_radius = corner_radius
        
        self.configure(width=width, height=height)
        
        # State
        self._is_hovering = False
        
        # Bind events
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        
        self.draw()

    def draw(self):
        self.delete("all")
        width = int(self.cget("width"))
        height = int(self.cget("height"))
        color = self.hover_color if self._is_hovering else self.bg_color
        
        # Draw rounded rectangle
        self.create_polygon(
            self._rounded_rect_coords(0, 0, width, height, self.corner_radius),
            fill=color,
            outline="",
            smooth=True
        )
        
        # Draw text
        self.create_text(
            width/2, 
            height/2, 
            text=self.text, 
            fill=self.fg_color,
            font=(".AppleSystemUIFont", 13, "bold")
        )

    def _rounded_rect_coords(self, x1, y1, x2, y2, radius):
        points = [
            x1 + radius, y1,
            x2 - radius, y1,
            x2, y1,
            x2, y1 + radius,
            x2, y2 - radius,
            x2, y2,
            x2 - radius, y2,
            x1 + radius, y2,
            x1, y2,
            x1, y2 - radius,
            x1, y1 + radius,
            x1, y1
        ]
        return points

    def _on_enter(self, event):
        self._is_hovering = True
        self.draw() # Redraw with hover color
        self.config(cursor="pointinghand")

    def _on_leave(self, event):
        self._is_hovering = False
        self.draw() # Redraw with normal color
        self.config(cursor="")

    def _on_click(self, event):
        if self.command:
            self.command()
            
    def configure_color(self, bg_color, hover_color):
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.draw()

class WorkbookExtractorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Tamdal TOO much PDFs")
        self.root.geometry("600x700")
        
        # Soft Off-White Background
        self.bg_color = '#F2F2F7' 
        self.card_color = '#FFFFFF'
        self.root.configure(bg=self.bg_color)
        
        # Configure grid weight
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # Variables
        self.source_folder = tk.StringVar()
        self.api_key = tk.StringVar()
        self.provider_var = tk.StringVar(value="Gemini")
        self.is_processing = False
        
        self.setup_style()
        self.setup_ui()
        
    def setup_style(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        # Colors
        TEXT_MAIN = '#1D1D1F'
        TEXT_SEC = '#86868B'
        
        # Global defaults
        style.configure('.', background=self.bg_color, foreground=TEXT_MAIN, font=(".AppleSystemUIFont", 13))
        style.configure('TLabel', background=self.bg_color, foreground=TEXT_MAIN)
        style.configure('Card.TLabel', background=self.card_color, foreground=TEXT_MAIN)
        style.configure('Card.TFrame', background=self.card_color)
        
        # Headers
        style.configure('Header.TLabel', font=(".AppleSystemUIFont", 28, "bold"), foreground=TEXT_MAIN)
        style.configure('Subheader.TLabel', font=(".AppleSystemUIFont", 13), foreground=TEXT_SEC)
        
        # Section Header (Small caps style)
        style.configure('Section.TLabel', font=(".AppleSystemUIFont", 11, "bold"), foreground=TEXT_SEC)
        
        # Radio Buttons
        style.configure('TRadiobutton', background=self.card_color, font=(".AppleSystemUIFont", 13))
        
        # Entry in Card
        style.configure('Card.TEntry', fieldbackground='#F5F5F7', borderwidth=0)
        
        # Progress
        style.configure("Horizontal.TProgressbar", background="#007AFF", troughcolor="#E5E5EA", borderwidth=0)

    def setup_ui(self):
        # Main Container
        main_container = ttk.Frame(self.root, padding="40 40 40 40")
        main_container.grid(column=0, row=0, sticky="nsew")
        main_container.columnconfigure(0, weight=1)
        
        # --- Header ---
        ttk.Label(main_container, text="Tamdal TOO much PDFs", style="Header.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(main_container, text="Taehee is So cute", style="Subheader.TLabel").grid(row=1, column=0, sticky="w", pady=(5, 30))
        
        # --- Card 1: Configuration ---
        ttk.Label(main_container, text="CONFIGURATION", style="Section.TLabel").grid(row=2, column=0, sticky="w", pady=(0, 8), padx=5)
        
        # Card Frame (White rounded look simulated by frame)
        config_card = ttk.Frame(main_container, style="Card.TFrame", padding=20)
        config_card.grid(row=3, column=0, sticky="ew", pady=(0, 30))
        config_card.columnconfigure(1, weight=1)
        
        # Provider
        ttk.Label(config_card, text="AI Model", style="Card.TLabel").grid(row=0, column=0, sticky="w")
        prov_frame = ttk.Frame(config_card, style="Card.TFrame")
        prov_frame.grid(row=0, column=1, sticky="w", padx=20)
        
        for p in ["Gemini", "OpenAI", "Anthropic"]:
            ttk.Radiobutton(prov_frame, text=p, variable=self.provider_var, value=p).pack(side=tk.LEFT, padx=(0, 15))
            
        # Key
        ttk.Label(config_card, text="Secret Key", style="Card.TLabel").grid(row=1, column=0, sticky="w", pady=(20, 0))
        self.api_entry = ttk.Entry(config_card, textvariable=self.api_key, show="•", font=(".AppleSystemUIFont", 12), style="Card.TEntry")
        self.api_entry.grid(row=1, column=1, sticky="ew", padx=20, pady=(20, 0), ipady=6)
        
        # --- Card 2: Source ---
        ttk.Label(main_container, text="SOURCE", style="Section.TLabel").grid(row=4, column=0, sticky="w", pady=(0, 8), padx=5)
        
        source_card = ttk.Frame(main_container, style="Card.TFrame", padding=20)
        source_card.grid(row=5, column=0, sticky="ew", pady=(0, 30))
        source_card.columnconfigure(0, weight=1)
        
        path_entry = ttk.Entry(source_card, textvariable=self.source_folder, state="readonly", font=(".AppleSystemUIFont", 12), style="Card.TEntry")
        path_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10), ipady=6)
        
        # Custom Rounded Browse Button (Small)
        self.browse_btn = RoundedButton(
            source_card, 
            text="Choose", 
            command=self.browse_folder,
            width=80, height=30, 
            bg_color="#E5E5EA", fg_color="#007AFF", hover_color="#D1D1D6",
            parent_bg="#FFFFFF" # Match card color
        )
        self.browse_btn.grid(row=0, column=1)

        # --- Actions ---
        # Large Rounded Start Button
        action_frame = tk.Frame(main_container, bg=self.bg_color)
        action_frame.grid(row=6, column=0, sticky="ew", pady=(0, 20))
        action_frame.columnconfigure(0, weight=1)
        
        self.start_btn = RoundedButton(
            action_frame,
            text="Start Processing",
            command=self.start_processing_thread,
            width=200, height=50,
            bg_color="#007AFF", fg_color="white", hover_color="#0062CC",
            parent_bg=self.bg_color # Match main background
        )
        self.start_btn.pack(pady=10)
        
        # Secondary Action
        self.check_btn = RoundedButton(
            action_frame,
            text="Check Available Models",
            command=self.check_models,
            width=200, height=30,
            bg_color=self.bg_color, fg_color="#007AFF", hover_color="#E5E5EA",
            parent_bg=self.bg_color
        )
        self.check_btn.pack()
        
        # --- Progress ---
        self.progress_frame = ttk.Frame(main_container)
        self.progress_frame.grid(row=7, column=0, sticky="ew", pady=(20, 0))
        self.progress_frame.columnconfigure(0, weight=1)
        
        self.status_label = ttk.Label(self.progress_frame, text="Ready", font=(".AppleSystemUIFont", 11), foreground="#86868B")
        self.status_label.grid(row=0, column=0, sticky="w", pady=(0, 8))
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self.progress_frame, variable=self.progress_var, maximum=100, mode='determinate')
        self.progress_bar.grid(row=1, column=0, sticky="ew")

        # Hidden Log
        self.log_text = tk.Text(self.root) 

    def log(self, message):
        pass # minimalist - no logs visible for now, just status text

    def browse_folder(self):
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            self.source_folder.set(folder_selected)

    def start_processing_thread(self):
        if not self.source_folder.get():
            messagebox.showerror("Message", "Please select a source folder.")
            return
        key = self.api_key.get().strip()
        if not key:
            messagebox.showerror("Message", "Please enter an API Key.")
            return

        self.start_btn.configure_color("#D1D1D6", "#D1D1D6") # Disabled look
        self.progress_var.set(0)
        self.status_label.config(text="Processing...", foreground="#007AFF")
        
        self.is_processing = True
        threading.Thread(target=self.process_files, daemon=True).start()

    def process_files(self):
        try:
            folder = self.source_folder.get()
            key = self.api_key.get()
            provider = self.provider_var.get()
            
            # Create a simple logger adapter to update status
            def status_logger(msg):
                if "Processing" in msg or "Complete" in msg or "Error" in msg:
                    self.root.after(0, lambda: self.status_label.config(text=msg))

            processor = WorkbookProcessor(
                api_key=key,
                provider=provider,
                logger=status_logger,
                progress_callback=self.update_progress_thread_safe
            )
            
            processor.process_folder(folder)
            self.root.after(0, lambda: self.status_label.config(text="Done", foreground="#34C759"))
            
        except Exception as e:
            self.root.after(0, lambda: self.status_label.config(text="Error occurred", foreground="#FF3B30"))
            messagebox.showerror("Error", str(e))
        finally:
            self.root.after(0, lambda: self.start_btn.configure_color("#007AFF", "#0062CC")) # Re-enable
            self.is_processing = False

    def update_progress_thread_safe(self, value):
        self.root.after(0, lambda: self.progress_var.set(value))

    def check_models(self):
        key = self.api_key.get().strip()
        if not key:
            messagebox.showerror("Message", "Please enter an API Key first.")
            return

        def run_check():
            try:
                from google import genai
                client = genai.Client(api_key=key)
                models = client.models.list()
                
                msg = "Available Models:\n"
                for m in models:
                    if "generateContent" in m.supported_actions:
                        msg += f"- {m.name.split('/')[-1]}\n"
                
                self.root.after(0, lambda: messagebox.showinfo("Models", msg))
                
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", str(e)))

        threading.Thread(target=run_check, daemon=True).start()

if __name__ == "__main__":
    root = tk.Tk()
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass
    app = WorkbookExtractorApp(root)
    root.mainloop()
