import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pypdf import PdfReader, PdfWriter

# --- 1. CORE LOGIC ---
def crop_pdf_file(input_path, output_path, margins_odd, margins_even, page_progress_var, page_label_var, root):
    try:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        reader = PdfReader(input_path)
        writer = PdfWriter()
        total_pages = len(reader.pages)
        
        for i, page in enumerate(reader.pages):
            current_page_num = i + 1
            page_label_var.set(f"Page {current_page_num}/{total_pages}")
            
            # Odd vs Even logic
            m_left, m_right, m_top, m_bottom = margins_odd if (current_page_num % 2 != 0) else margins_even
            
            box = page.mediabox
            # Adjust coordinates (PDF origin is bottom-left)
            box.lower_left = (box.left + m_left, box.bottom + m_bottom)
            box.upper_right = (box.right - m_right, box.top - m_top)
            writer.add_page(page)
            
            page_progress_var.set(int((current_page_num / total_pages) * 100))
            root.update_idletasks()

        with open(output_path, "wb") as f:
            writer.write(f)
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

# --- 2. SYNC & VALIDATION ---
syncing = False

def validate_numeric(P):
    if P in ("", "-"): return True
    try:
        float(P)
        return True
    except ValueError:
        return False

def reset_ui_state(*args):
    """Clears progress bars and labels."""
    if not syncing:
        page_label_var.set("Page 0/0")
        file_label_var.set("File 0/0")
        page_progress_var.set(0)
        overall_progress_var.set(0)

def on_mode_switch():
    """Clears path and progress when switching modes."""
    path_var.set("No path selected...")
    reset_ui_state()

def sync_from_all(*args):
    global syncing
    if syncing: return
    syncing = True
    val = v_all.get()
    for v in individual_vars: v.set(val)
    syncing = False
    reset_ui_state()

def sync_to_all(*args):
    global syncing
    if syncing: return
    syncing = True
    vals = [v.get() for v in individual_vars]
    if all(x == vals[0] and x != "" for x in vals):
        v_all.set(vals[0])
    else:
        v_all.set("")
    syncing = False
    reset_ui_state()

# --- 3. GUI FUNCTIONS ---
def browse_path():
    path = filedialog.askdirectory() if mode_var.get() == "folder" else filedialog.askopenfilename(filetypes=[("PDF files", "*.pdf")])
    if path: 
        path_var.set(path)
        reset_ui_state()

def set_all_val(val):
    v_all.set(str(val))

def start_thread():
    if not path_var.get() or path_var.get() == "No path selected...":
        messagebox.showerror("Error", "Select path."); return
    threading.Thread(target=run_logic, daemon=True).start()

def run_logic():
    path = path_var.get()
    mode = mode_var.get()
    prefix = "(Cropped) "
    
    # Pre-check Overwrite
    if mode == "file":
        out_p = os.path.join(os.path.dirname(path), f"{prefix}{os.path.basename(path)}")
        if os.path.exists(out_p):
            if not messagebox.askyesno("Overwrite?", f"File already exists:\n{os.path.basename(out_p)}\n\nOverwrite?"):
                return
    else:
        new_f = os.path.join(os.path.dirname(path), f"{prefix}{os.path.basename(path)}")
        if os.path.exists(new_f):
            if not messagebox.askyesno("Overwrite?", f"Folder already exists:\n{os.path.basename(new_f)}\n\nOverwrite contents?"):
                return

    btn_start.config(state="disabled"); btn_browse.config(state="disabled")
    try:
        m_odd = [float(v.get() or 0) for v in [v_o_l, v_o_r, v_o_t, v_o_b]]
        m_even = [float(v.get() or 0) for v in [v_e_l, v_e_r, v_e_t, v_e_b]]
        
        if mode == "file":
            file_label_var.set("File 1/1")
            out_p = os.path.join(os.path.dirname(path), f"{prefix}{os.path.basename(path)}")
            if crop_pdf_file(path, out_p, m_odd, m_even, page_progress_var, page_label_var, root):
                overall_progress_var.set(100)
        else:
            new_f = os.path.join(os.path.dirname(path), f"{prefix}{os.path.basename(path)}")
            tasks = []
            for rd, _, files in os.walk(path):
                for f in files:
                    if f.lower().endswith('.pdf'):
                        rel = os.path.relpath(rd, path)
                        tasks.append((os.path.join(rd, f), os.path.join(new_f, rel, f)))
            
            if not tasks:
                file_label_var.set("File 0/0")
            else:
                for i, (in_p, out_p) in enumerate(tasks):
                    file_label_var.set(f"File {i+1}/{len(tasks)}")
                    crop_pdf_file(in_p, out_p, m_odd, m_even, page_progress_var, page_label_var, root)
                    overall_progress_var.set(int(((i + 1) / len(tasks)) * 100))
                    
        messagebox.showinfo("Success", "Done.")
    except Exception as e: 
        messagebox.showerror("Error", str(e))
    
    btn_start.config(state="normal"); btn_browse.config(state="normal")

# --- 4. UI SETUP ---
root = tk.Tk()
root.title("PDF Cropper")
vcmd = (root.register(validate_numeric), '%P')

# 4.1. FILE SECTION
sec_file = tk.LabelFrame(root, text=" 1. Selection ", padx=5, pady=2)
sec_file.pack(fill="x", padx=10, pady=2)
row1 = tk.Frame(sec_file); row1.pack(fill="x")
mode_var = tk.StringVar(value="file")
tk.Radiobutton(row1, text="File", variable=mode_var, value="file", command=on_mode_switch).pack(side=tk.LEFT)
tk.Radiobutton(row1, text="Folder", variable=mode_var, value="folder", command=on_mode_switch).pack(side=tk.LEFT, padx=5)
btn_browse = tk.Button(row1, text="Browse", command=browse_path); btn_browse.pack(side=tk.RIGHT)
path_var = tk.StringVar(value="No path selected...")
tk.Label(sec_file, textvariable=path_var, wraplength=450, justify="left", anchor="w").pack(fill="x")

# 4.2. CROP SECTION
sec_crop = tk.LabelFrame(root, text=" 2. Margins (pts) ", padx=5, pady=2)
sec_crop.pack(fill="x", padx=10, pady=2)

v_all = tk.StringVar(value="0")
v_o_l, v_o_r, v_o_t, v_o_b = [tk.StringVar(value="0") for _ in range(4)]
v_e_l, v_e_r, v_e_t, v_e_b = [tk.StringVar(value="0") for _ in range(4)]
individual_vars = [v_o_l, v_o_r, v_o_t, v_o_b, v_e_l, v_e_r, v_e_t, v_e_b]

v_all.trace_add("write", sync_from_all)
for v in individual_vars: v.trace_add("write", sync_to_all)

m_row = tk.Frame(sec_crop); m_row.pack(fill="x", pady=2)
tk.Label(m_row, text="All:").pack(side=tk.LEFT)
tk.Entry(m_row, textvariable=v_all, width=5, justify='center', validate='key', validatecommand=vcmd).pack(side=tk.LEFT)

# Quick-set buttons in order 24, 36, 48, 72
for pts in [72, 48, 36, 24]:
    tk.Button(m_row, text=str(pts), width=2, padx=0, pady=0, 
              command=lambda p=pts: set_all_val(p)).pack(side=tk.RIGHT, padx=1)

def build_mini_grid(parent, vl, vr, vt, vb):
    f = tk.Frame(parent); f.pack(pady=2)
    tk.Label(f, text="U").grid(row=0, column=1, sticky="e")
    tk.Entry(f, textvariable=vt, width=4, justify='center', validate='key', validatecommand=vcmd).grid(row=0, column=2, sticky="w")
    tk.Label(f, text="L").grid(row=1, column=0, sticky="e")
    tk.Entry(f, textvariable=vl, width=4, justify='center', validate='key', validatecommand=vcmd).grid(row=1, column=1, sticky="w")
    tk.Label(f, text="R").grid(row=1, column=2, sticky="e")
    tk.Entry(f, textvariable=vr, width=4, justify='center', validate='key', validatecommand=vcmd).grid(row=1, column=3, sticky="w")
    tk.Label(f, text="B").grid(row=2, column=1, sticky="e")
    tk.Entry(f, textvariable=vb, width=4, justify='center', validate='key', validatecommand=vcmd).grid(row=2, column=2, sticky="w")

p_cont = tk.Frame(sec_crop); p_cont.pack(fill="x")
o_f = tk.LabelFrame(p_cont, text="Odd Pages", padx=2, pady=2)
o_f.pack(side=tk.LEFT, expand=True, fill="both", padx=2)
build_mini_grid(o_f, v_o_l, v_o_r, v_o_t, v_o_b)

e_f = tk.LabelFrame(p_cont, text="Even Pages", padx=2, pady=2)
e_f.pack(side=tk.LEFT, expand=True, fill="both", padx=2)
build_mini_grid(e_f, v_e_l, v_e_r, v_e_t, v_e_b)

# 4.3. ACTION & PROGRESS
btn_start = tk.Button(root, text="START", command=start_thread); btn_start.pack(fill="x", padx=50, pady=5)
sec_prog = tk.LabelFrame(root, text=" 3. Progress ", padx=5, pady=2)
sec_prog.pack(fill="x", padx=10, pady=2)

page_label_var = tk.StringVar(value="Page 0/0")
tk.Label(sec_prog, textvariable=page_label_var).pack(anchor="w")
page_progress_var = tk.DoubleVar(value=0)
ttk.Progressbar(sec_prog, variable=page_progress_var, maximum=100).pack(fill="x")

file_label_var = tk.StringVar(value="File 0/0")
tk.Label(sec_prog, textvariable=file_label_var).pack(anchor="w")
overall_progress_var = tk.DoubleVar(value=0)
ttk.Progressbar(sec_prog, variable=overall_progress_var, maximum=100).pack(fill="x")

# Fixed window size
root.update()
root.resizable(False, False)
root.mainloop()
