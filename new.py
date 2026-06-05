import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, Listbox, Menu
from PIL import Image, ImageTk, ImageGrab
import pyautogui
import time
import os
import json
import shutil
import tempfile

class CenteredToplevel(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.transient(parent)
        self.grab_set()
        parent.update_idletasks()
        px = parent.winfo_x()
        py = parent.winfo_y()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        mw = self.winfo_reqwidth()
        mh = self.winfo_reqheight()
        x = px + (pw // 2) - (mw // 2)
        y = py + (ph // 2) - (mh // 2)
        self.geometry(f"+{x}+{y}")
        self.lift()
        self.focus_set()

class ShortcutDialog(CenteredToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Capture Shortcut")
        self.geometry("350x150")
        self.result = None
        self.pressed_keys = set()
        self.key_map = {
            'Control_L': 'ctrl', 'Control_R': 'ctrl',
            'Shift_L': 'shift', 'Shift_R': 'shift',
            'Alt_L': 'alt', 'Alt_R': 'alt',
            'Super_L': 'win', 'Super_R': 'win',
            'Command_L': 'command', 'Command_R': 'command'
        }
        tk.Label(self, text="Press the desired key combination.", font=("Helvetica", 12)).pack(pady=10)
        self.shortcut_label = tk.Label(self, text="...", font=("Helvetica", 14, "bold"), fg="blue")
        self.shortcut_label.pack(pady=5)
        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=10)
        self.ok_button = tk.Button(btn_frame, text="OK", command=self.on_ok, state=tk.DISABLED)
        self.ok_button.pack(side=tk.LEFT, padx=10)
        tk.Button(btn_frame, text="Cancel", command=self.on_cancel).pack(side=tk.LEFT, padx=10)
        self.bind("<KeyPress>", self.on_key_press)
    def on_key_press(self,event): key=event.keysym; nk=self.key_map.get(key,key.lower()); self.pressed_keys.add(nk); self.update_label(); self.ok_button.config(state=tk.NORMAL)
    def update_label(self): mods=['ctrl','alt','shift','win','command']; sk=sorted(list(self.pressed_keys),key=lambda k:mods.index(k) if k in mods else 100); self.shortcut_label.config(text=" + ".join(sk).title())
    def on_ok(self): mods=['ctrl','alt','shift','win','command']; self.result=sorted(list(self.pressed_keys),key=lambda k:mods.index(k) if k in mods else 100); self.destroy()
    def on_cancel(self): self.result=None; self.destroy()

class ImageManagerDialog(CenteredToplevel):
    def __init__(self, parent, source_path_list, redraw_callback):
        super().__init__(parent); self.title("Live Image Manager"); self.geometry("400x300"); self.source_paths=source_path_list; self.redraw_parent=redraw_callback; list_frame=tk.Frame(self,bd=1,relief=tk.SUNKEN); list_frame.pack(pady=10,padx=10,fill=tk.BOTH,expand=True); self.listbox=Listbox(list_frame); self.listbox.pack(fill=tk.BOTH,expand=True); self.repopulate_listbox(); btn_frame=tk.Frame(self); btn_frame.pack(pady=10); tk.Button(btn_frame,text="Add Image",command=self.add_image).pack(side=tk.LEFT,padx=5); tk.Button(btn_frame,text="Remove Selected",command=self.remove_image).pack(side=tk.LEFT,padx=5)
    def repopulate_listbox(self):
        self.listbox.delete(0, tk.END)
        for path in self.source_paths:
            self.listbox.insert(tk.END, os.path.basename(path))
        if len(self.source_paths) <= 1:
            self.listbox.config(selectbackground="#d3d3d3", selectforeground="black")
        else:
            self.listbox.config(selectbackground="#0078d7", selectforeground="white")
    def add_image(self):
        filepath = filedialog.askopenfilename(title="Select an alternative image", filetypes=[("Image Files", "*.png *.jpg")])
        if filepath and filepath not in self.source_paths:
            self.source_paths.append(filepath)
            self.repopulate_listbox()
            self.redraw_parent()
    def remove_image(self):
        if len(self.source_paths) <= 1:
            messagebox.showwarning("Cannot Remove", "A step must have at least one image.", parent=self)
            return
        selected_indices = self.listbox.curselection()
        if not selected_indices:
            return
        for index in reversed(selected_indices):
            del self.source_paths[index]
        self.repopulate_listbox()
        self.redraw_parent()

class AutomationGUI:
    def __init__(self, root):
        self.root = root; self.root.title("GUI Sequence Automator v15.0"); self.root.geometry("900x600")
        self.sequence = []; self.photo_references = []
        self.image_action_options = ["Click", "Double Click", "Right Click"]
        self.anchor_action_options = ["Click", "Double Click", "Type Text"]
        self.current_working_dir = None
        self.create_menu()
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        top_frame = tk.Frame(root, pady=10)
        top_frame.pack(fill=tk.X)

        self.add_snip_btn = tk.Button(top_frame, text="Add from Snip", command=self.add_from_snip, bg="#C8E6C9", relief=tk.RAISED)
        self.add_snip_btn.pack(side=tk.LEFT, padx=(10, 15))
        self.add_image_btn = tk.Button(top_frame, text="Add Image File", command=self.add_image_step)
        self.add_image_btn.pack(side=tk.LEFT, padx=5)
        self.add_anchor_btn = tk.Button(top_frame, text="Add Anchor", command=self.add_anchor_step, bg="#FFDDC1")
        self.add_anchor_btn.pack(side=tk.LEFT, padx=5)
        self.add_text_btn = tk.Button(top_frame, text="Add Text", command=self.add_text_step)
        self.add_text_btn.pack(side=tk.LEFT, padx=5)
        self.add_shortcut_btn = tk.Button(top_frame, text="Add Shortcut", command=self.add_shortcut_step)
        self.add_shortcut_btn.pack(side=tk.LEFT, padx=5)
        self.run_btn = tk.Button(top_frame, text="Run Sequence", command=self.run_sequence, bg="#4CAF50", fg="white")
        self.run_btn.pack(side=tk.LEFT, padx=5)
        self.clear_btn = tk.Button(top_frame, text="Clear All", command=self.clear_sequence)
        self.clear_btn.pack(side=tk.LEFT, padx=5)

        canvas_frame = tk.Frame(root)
        canvas_frame.pack(fill=tk.BOTH, expand=True, padx=10)
        self.canvas = tk.Canvas(canvas_frame)
        scrollbar = tk.Scrollbar(canvas_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas)
        self.scrollable_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        bottom_frame = tk.Frame(root, pady=10)
        bottom_frame.pack(fill=tk.X)
        self.status_label = tk.Label(bottom_frame, text="Status: Ready", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.status_label.pack(fill=tk.X, expand=True, padx=10)

    def on_closing(self):
        self._cleanup_working_dir()
        self.root.destroy()
        
    def create_menu(self):
        menubar = Menu(self.root)
        file_menu = Menu(menubar, tearoff=0)
        file_menu.add_command(label="Load Packaged Sequence", command=self.load_sequence_packaged)
        file_menu.add_command(label="Save Packaged Sequence", command=self.save_sequence_packaged)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_closing)
        menubar.add_cascade(label="File", menu=file_menu)
        self.root.config(menu=menubar)

    def save_sequence_packaged(self):
        if not self.sequence: messagebox.showwarning("Empty Sequence", "There is nothing to save.", parent=self.root); return
        filepath = filedialog.asksaveasfilename(title="Save Packaged Sequence", defaultextension=".gsa_pack", filetypes=[("GSA Packaged Files", "*.gsa_pack"), ("All Files", "*.*")])
        if not filepath: return
        
        staging_dir = tempfile.mkdtemp()
        try:
            images_dir = os.path.join(staging_dir, 'images')
            os.makedirs(images_dir)
            
            sequence_for_saving = []
            unique_images = {} # To avoid duplicate copies
            
            for step in self.sequence:
                new_step = step.copy()
                if 'paths' in new_step:
                    new_paths = []
                    for img_path in new_step['paths']:
                        img_basename = os.path.basename(img_path)
                        # Create a unique name in case of name collisions
                        if img_basename not in unique_images:
                            unique_images[img_basename] = img_path
                            shutil.copy(img_path, os.path.join(images_dir, img_basename))
                        # The path stored in JSON is always relative
                        new_paths.append(os.path.join('images', img_basename))
                    new_step['paths'] = new_paths
                sequence_for_saving.append(new_step)
            
            with open(os.path.join(staging_dir, 'sequence.json'), 'w') as f:
                json.dump(sequence_for_saving, f, indent=4)
                
            # Create the zip file from the staging directory
            shutil.make_archive(filepath, 'zip', staging_dir)
            # The .gsa_pack extension is automatically removed by make_archive, so we rename it.
            if os.path.exists(filepath): os.remove(filepath) # Remove if it exists
            os.rename(f"{filepath}.zip", filepath)
            
            self.update_status(f"Sequence packaged to {os.path.basename(filepath)}")
        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save package:\n{e}", parent=self.root)
        finally:
            shutil.rmtree(staging_dir) # Clean up the temp staging directory

    def load_sequence_packaged(self):
        if self.sequence and not messagebox.askyesno("Confirm Load", "This will replace your current sequence. Continue?"): return
        filepath = filedialog.askopenfilename(title="Load Packaged Sequence", filetypes=[("GSA Packaged Files", "*.gsa_pack"), ("All Files", "*.*")])
        if not filepath: return
        self._cleanup_working_dir() # Clean up any previously loaded package
        self.current_working_dir = tempfile.mkdtemp()
        try:
            shutil.unpack_archive(filepath, self.current_working_dir, 'zip')
            json_path = os.path.join(self.current_working_dir, 'sequence.json')
            with open(json_path, 'r') as f:
                loaded_data = json.load(f)
            # Convert relative paths back to absolute paths pointing to our temp dir
            for step in loaded_data:
                if 'paths' in step:
                    step['paths'] = [os.path.join(self.current_working_dir, p) for p in step['paths']]
            self.sequence = loaded_data
            self._redraw_sequence_list()
            self.update_status(f"Successfully loaded {os.path.basename(filepath)}")
        except Exception as e:
            messagebox.showerror("Load Error", f"Failed to load package. Is it a valid .gsa_pack file?\n\nError: {e}", parent=self.root)
            self._cleanup_working_dir() # Clean up failed extraction

    def _cleanup_working_dir(self):
        if self.current_working_dir and os.path.exists(self.current_working_dir):
            shutil.rmtree(self.current_working_dir, ignore_errors=True)
        self.current_working_dir = None

    def _on_mousewheel(self, event): self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    def update_status(self, message): self.status_label.config(text=f"Status: {message}"); self.root.update_idletasks()
    def _add_step(self, step_data):
        step_data['delay_enabled'] = False; step_data['delay_seconds'] = 1.0; self.sequence.append(step_data); self._redraw_sequence_list()
    def add_from_snip(self):
        messagebox.showinfo("Snip an Image", "The screen will be hidden. Use your OS snipping tool:\n\n- Windows: Win + Shift + S\n- macOS: Cmd + Shift + 4\n\nReturn to this window after taking the snip.",parent=self.root)
        self.root.iconify(); time.sleep(0.5)
        try:
            clipboard_image = ImageGrab.grabclipboard()
            if not isinstance(clipboard_image, Image.Image): messagebox.showwarning("No Image Found", "No valid image was found on the clipboard.", parent=self.root); self.root.deiconify(); return
        except Exception: messagebox.showwarning("Clipboard Error", "Could not read an image from the clipboard.", parent=self.root); self.root.deiconify(); return
        self.root.deiconify()
        temp_dir = "_temp_snips"; os.makedirs(temp_dir, exist_ok=True); timestamp = int(time.time()); filepath = os.path.join(temp_dir, f"snip_{timestamp}.png"); clipboard_image.save(filepath)
        use_as = self.ask_for_simple_choice("How to use this snip?", ["As Direct Image Step", "As Anchor"])
        if not use_as: return
        if use_as == "As Direct Image Step":
            self._add_step({"type": "image", "paths": [filepath], "action": self.image_action_options[0]})
        elif use_as == "As Anchor":
            action = self.ask_for_simple_choice("Choose action for this anchor", self.anchor_action_options)
            if not action: return
            offset_x = simpledialog.askinteger("Offset X", "Horizontal offset:", parent=self.root, initialvalue=80)
            if offset_x is None: return
            offset_y = simpledialog.askinteger("Offset Y", "Vertical offset:", parent=self.root, initialvalue=0)
            if offset_y is None: return
            step_data = {"type": "anchor", "paths": [filepath], "action": action, "offsetX": offset_x, "offsetY": offset_y, "text": ""}
            if action == "Type Text":
                text = simpledialog.askstring("Text to Type", "Enter text:", parent=self.root)
                if text is None: return
                step_data["text"] = text
            self._add_step(step_data)
    def add_image_step(self):
        filepath = filedialog.askopenfilename(title="Select Target Image", filetypes=[("Image Files", "*.png *.jpg")]);
        if filepath: self._add_step({"type": "image", "paths": [filepath], "action": self.image_action_options[0]})
    def add_anchor_step(self):
        anchor_path = filedialog.askopenfilename(title="STEP 1: Select ANCHOR image", filetypes=[("Image Files", "*.png *.jpg")]);
        if not anchor_path: return
        action = self.ask_for_simple_choice("STEP 2: Choose action", self.anchor_action_options)
        if not action: return
        offset_x = simpledialog.askinteger("STEP 3: Offset X", "Horizontal offset (pixels):", parent=self.root, initialvalue=80);
        if offset_x is None: return
        offset_y = simpledialog.askinteger("STEP 4: Offset Y", "Vertical offset (pixels):", parent=self.root, initialvalue=0);
        if offset_y is None: return
        step_data = {"type": "anchor", "paths": [anchor_path], "action": action, "offsetX": offset_x, "offsetY": offset_y, "text": ""}
        if action == "Type Text":
            text = simpledialog.askstring("STEP 5: Text to Type", "Enter text:", parent=self.root)
            if text is None:
                return
            step_data["text"] = text
        self._add_step(step_data)
    def add_text_step(self):
        text = simpledialog.askstring("Input", "Enter text to type:", parent=self.root)
        if text is not None:
            self._add_step({"type": "text", "text": text})
    def add_shortcut_step(self):
        dialog = ShortcutDialog(self.root)
        self.root.wait_window(dialog)
        if dialog.result:
            self._add_step({"type": "shortcut", "keys": dialog.result})
    def ask_for_simple_choice(self, title, options):
        dialog = CenteredToplevel(self.root)
        dialog.title(title)
        var = tk.StringVar(value=options[0])
        for option in options:
            tk.Radiobutton(dialog, text=option, variable=var, value=option).pack(anchor="w", padx=20, pady=2)
        result = None
        def on_ok():
            nonlocal result
            result = var.get()
            dialog.destroy()
        tk.Button(dialog, text="OK", command=on_ok).pack(pady=10)
        self.root.wait_window(dialog)
        return result
    def edit_text_step(self, index):
        step_data = self.sequence[index]
        new_text = simpledialog.askstring("Edit Text", "Enter new text:", parent=self.root, initialvalue=step_data.get('text', ''));
        if new_text is not None: step_data['text'] = new_text; self._redraw_sequence_list()
    def edit_image_list(self, index):
        step_data = self.sequence[index]; dialog = ImageManagerDialog(self.root, step_data['paths'], self._redraw_sequence_list); self.root.wait_window(dialog)
        self.update_status(f"Finished editing images for step {index + 1}.")
    def _redraw_sequence_list(self):
        for widget in self.scrollable_frame.winfo_children(): widget.destroy()
        self.photo_references.clear()
        for i, step_data in enumerate(self.sequence):
            row_frame=tk.Frame(self.scrollable_frame,bd=2,relief=tk.GROOVE); row_frame.pack(fill=tk.X,padx=5,pady=3)
            up_btn=tk.Button(row_frame,text="↑",command=lambda index=i:self._move_step(index,-1)); up_btn.pack(side=tk.LEFT,padx=(5,2))
            down_btn=tk.Button(row_frame,text="↓",command=lambda index=i:self._move_step(index,1)); down_btn.pack(side=tk.LEFT,padx=(0,5))
            if i==0:up_btn.config(state=tk.DISABLED)
            if i==len(self.sequence)-1:down_btn.config(state=tk.DISABLED)
            if step_data['type'] in ('image', 'anchor'):
                try: img=Image.open(step_data['paths'][0]);img.thumbnail((40,40));photo=ImageTk.PhotoImage(img);self.photo_references.append(photo);tk.Label(row_frame,image=photo).pack(side=tk.LEFT,padx=5)
                except Exception: tk.Label(row_frame,text="[Bad Img]",fg="red").pack(side=tk.LEFT,padx=5)
                label_frame = tk.Frame(row_frame); label_frame.pack(side=tk.LEFT, expand=True, fill=tk.X)
                if step_data['type'] == 'image':
                    action_var=tk.StringVar(value=step_data["action"]);action_var.trace_add("write",lambda *args,index=i,var=action_var:self._update_action(index,var));tk.OptionMenu(row_frame,action_var,*self.image_action_options).pack(side=tk.LEFT,padx=5)
                    tk.Label(label_frame,text=f"on '{os.path.basename(step_data['paths'][0])}'",anchor="w").pack(side=tk.TOP,anchor="w")
                else: # Anchor
                    tk.Label(row_frame,text=f"{step_data['action']}",font=("Helvetica",10,"bold")).pack(side=tk.LEFT,padx=5)
                    tk.Label(label_frame,text=f"from anchor (X:{step_data['offsetX']}, Y:{step_data['offsetY']})",font=("Helvetica",10)).pack(side=tk.TOP,anchor="w")
                    if step_data['action']=="Type Text": tk.Label(label_frame,text=f"'{step_data['text'][:20]}...'",fg="purple",anchor="w").pack(side=tk.TOP,anchor="w")
                if len(step_data['paths']) > 1: tk.Label(label_frame, text=f"(+ {len(step_data['paths']) - 1} more)", fg="gray", anchor="w").pack(side=tk.TOP, anchor="w")
                tk.Button(row_frame,text="Edit Images",command=lambda index=i:self.edit_image_list(index)).pack(side=tk.LEFT,padx=5)
            elif step_data['type']=='text':
                tk.Label(row_frame,text="Type Text:",font=("Helvetica",10,"bold")).pack(side=tk.LEFT,padx=5)
                entry=tk.Entry(row_frame);entry.insert(0,step_data['text']);entry.config(state="readonly");entry.pack(side=tk.LEFT,fill=tk.X,expand=True,padx=5)
                tk.Button(row_frame, text="Edit", command=lambda index=i: self.edit_text_step(index)).pack(side=tk.LEFT, padx=5)
            elif step_data['type']=='shortcut':
                tk.Label(row_frame,text="Press Shortcut:",font=("Helvetica",10,"bold")).pack(side=tk.LEFT,padx=5);tk.Label(row_frame,text=" + ".join(step_data['keys']).title(),fg="blue",anchor="w").pack(side=tk.LEFT,fill=tk.X,expand=True,padx=5)
            delay_frame=tk.Frame(row_frame);delay_frame.pack(side=tk.RIGHT,padx=5);delay_var=tk.BooleanVar(value=step_data.get('delay_enabled',False));delay_var.trace_add("write",lambda *args,index=i,var=delay_var:self._toggle_delay(index,var));tk.Checkbutton(delay_frame,text="Delay (s):",variable=delay_var).pack(side=tk.LEFT)
            delay_entry=tk.Entry(delay_frame,width=5);delay_entry.insert(0,str(step_data.get('delay_seconds',1.0)));delay_entry.bind("<KeyRelease>",lambda event,index=i:self._update_delay_seconds(event,index));delay_entry.pack(side=tk.LEFT)
            if not delay_var.get():delay_entry.config(state=tk.DISABLED)
            tk.Button(row_frame, text="X", fg="red", command=lambda index=i: self._remove_step_at(index)).pack(side=tk.RIGHT)
        self.root.update_idletasks();self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    def _update_action(self, index, var): self.sequence[index]['action'] = var.get()
    def _move_step(self, index, direction): self.sequence.insert(index + direction, self.sequence.pop(index)); self._redraw_sequence_list()
    def _remove_step_at(self, index): del self.sequence[index]; self._redraw_sequence_list()
    def _toggle_delay(self, index, var): self.sequence[index]['delay_enabled'] = var.get(); self._redraw_sequence_list()
    def _update_delay_seconds(self, event, index):
        try: self.sequence[index]['delay_seconds'] = float(event.widget.get())
        except(ValueError,IndexError): pass
    def clear_sequence(self):
        if self.sequence and messagebox.askyesno("Confirm","Clear entire sequence?"):
            self._cleanup_working_dir()
            self.sequence.clear()
            self._redraw_sequence_list()
    def _find_image_on_screen(self, step_index, image_paths):
        for attempt in range(4):
            for image_path in image_paths:
                self.update_status(f"Step {step_index+1}: Finding '{os.path.basename(image_path)}' (Attempt {attempt+1})...")
                try:
                    location = pyautogui.locateOnScreen(image_path, confidence=0.8)
                    if location: self.update_status(f"Step {step_index+1}: Found '{os.path.basename(image_path)}'!"); return location
                except pyautogui.PyAutoGUIException: continue
            if attempt < 3: time.sleep(0.3)
        return None
    def run_sequence(self):
        if not self.sequence: return
        self.root.iconify(); time.sleep(0.5)
        for i, step_data in enumerate(self.sequence):
            try:
                if step_data['type'] in ('image', 'anchor'):
                    location = self._find_image_on_screen(i, step_data['paths'])
                    if not location: messagebox.showerror("Failed", f"Could not find any images for step {i+1}."); self.root.deiconify(); return
                    if step_data['type'] == 'image': target_point = pyautogui.center(location)
                    else: center_x,center_y = pyautogui.center(location); target_point = (center_x + step_data['offsetX'], center_y + step_data['offsetY'])
                    pyautogui.moveTo(target_point, duration=0.25)
                    action = step_data['action']
                    if action == "Click": pyautogui.click()
                    elif action == "Double Click": pyautogui.doubleClick()
                    elif action == "Right Click": pyautogui.rightClick()
                    elif action == "Type Text": pyautogui.typewrite(step_data['text'], interval=0.05)
                elif step_data['type'] == 'text':
                    self.update_status(f"Step {i+1}: Typing text..."); pyautogui.typewrite(step_data['text'], interval=0.05)
                elif step_data['type'] == 'shortcut':
                    self.update_status(f"Step {i+1}: Pressing shortcut..."); pyautogui.hotkey(*step_data['keys'])
                if step_data.get('delay_enabled', False):
                    delay = float(step_data.get('delay_seconds', 0))
                    if delay > 0: self.update_status(f"Pausing for {delay} seconds..."); time.sleep(delay)
            except Exception as e: messagebox.showerror("Error", f"Error at step {i+1}: {e}"); self.root.deiconify(); return
        self.update_status("Sequence completed successfully!"); self.root.deiconify()

if __name__ == "__main__":
    main_window = tk.Tk()
    app = AutomationGUI(main_window)
    main_window.mainloop()