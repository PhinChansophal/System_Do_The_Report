# ---------- IMPORTS ----------
from tkinter import *
from tkinter import messagebox, filedialog
from datetime import datetime
import json
import os
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from PIL import Image, ImageTk

# ---------- GLOBAL CONSTANTS ----------
DATA_FILE = "reports.txt"
PDF_FILE = "reports.pdf"

# ---------- DATA LOADING ----------
if os.path.exists(DATA_FILE):
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            reports = json.load(f)
    except (json.JSONDecodeError, IOError):
        reports = {"TikTok": [], "Facebook": [], "Telegram": []}
else:
    reports = {"TikTok": [], "Facebook": [], "Telegram": []}

# ---------- HELPER FUNCTIONS ----------
def split_text(text, max_chars):
    lines = []
    while len(text) > max_chars:
        space_index = text[:max_chars].rfind(" ")
        if space_index == -1:
            space_index = max_chars
        lines.append(text[:space_index])
        text = text[space_index:].strip()
    lines.append(text)
    return lines

# ---------- CORE LOGIC FUNCTIONS ----------
def save_to_file():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(reports, f, ensure_ascii=False, indent=4)

    # Also update main PDF summary
    c = canvas.Canvas(PDF_FILE, pagesize=A4)
    width, height = A4
    y = height - 50
    c.setFont("Helvetica-Bold", 16)
    c.drawString(150, y, "📱 Social Media Reports Summary")
    y -= 40
    c.setFont("Helvetica", 11)

    for platform, items in reports.items():
        c.setFont("Helvetica-Bold", 13)
        c.drawString(50, y, f"{platform} Reports")
        y -= 20
        c.setFont("Helvetica", 11)
        if not items:
            c.drawString(60, y, "(No reports yet)")
            y -= 20
        for i, r in enumerate(items):
            if y < 70:
                c.showPage()
                c.setFont("Helvetica", 11)
                y = height - 50
            text = f"{i + 1}. {r['Name']} - {r['Content']} ({r['Time']})"
            for line in split_text(text, 100):
                c.drawString(60, y, line)
                y -= 15
            if r.get("File"):
                c.drawString(70, y, f"📎 Attached: {os.path.basename(r['File'])}")
                y -= 15
            y -= 10
    y -= 15
    c.save()

def save_report(platform, name, content, file_path):
    if not name or not content:
        messagebox.showwarning("Missing Data", "Please fill in all fields before submitting.")
        return

    now = datetime.now().strftime("%A, %d %B %Y | %I:%M %p")
    reports[platform].append({"Name": name, "Content": content, "Time": now, "File": file_path})
    save_to_file()
    messagebox.showinfo("Saved", f"Report saved under {platform}.")

def delete_report(platform, index, win):
    if messagebox.askyesno("Delete Confirmation", "Are you sure you want to delete this report?"):
        del reports[platform][index]
        save_to_file()
        win.destroy()
        view_reports()

def edit_report(platform, index, parent_win):
    data = reports[platform][index]

    edit_win = Toplevel(parent_win)
    edit_win.title(f"Edit {platform} Report")
    edit_win.geometry("400x400")
    edit_win.config(bg="#fff8e1")

    Label(edit_win, text=f"✏️ Edit {platform} Report", font=("Arial", 14, "bold"), bg="#fff8e1").pack(pady=10)
    Label(edit_win, text="Page/Channel Name:", bg="#fff8e1").pack()
    name_entry = Entry(edit_win, width=35)
    name_entry.insert(0, data["Name"])
    name_entry.pack(pady=5)

    Label(edit_win, text="Report Content:", bg="#fff8e1").pack()
    content_entry = Entry(edit_win, width=35)
    content_entry.insert(0, data["Content"])
    content_entry.pack(pady=5)

    Label(edit_win, text="Attached File:", bg="#fff8e1").pack(pady=5)
    file_label = Label(edit_win, text=data.get("File", "(No file attached)"), bg="#fff8e1", fg="gray", wraplength=300)
    file_label.pack()

    def choose_file():
        fpath = filedialog.askopenfilename(title="Select Image or Video",
                                           filetypes=[("Media Files", "*.jpg *.png *.jpeg *.mp4 *.mov *.avi")])
        if fpath:
            file_label.config(text=fpath)

    Button(edit_win, text="📎 Choose New File", bg="#8e24aa", fg="white", command=choose_file).pack(pady=5)

    def save_changes():
        data["Name"] = name_entry.get()
        data["Content"] = content_entry.get()
        data["File"] = file_label.cget("text") if file_label.cget("text") != "(No file attached)" else ""
        data["Time"] = datetime.now().strftime("%A, %d %B %Y | %I:%M %p")
        save_to_file()
        messagebox.showinfo("Updated", "Report updated successfully.")
        edit_win.destroy()
        parent_win.destroy()
        view_reports()

    Button(edit_win, text="💾 Save Changes", bg="#1976d2", fg="white", command=save_changes).pack(pady=15)

# ---------- SAVE REPORT AS PDF FUNCTION ----------
def save_report_file(platform, index):
    report = reports[platform][index]

    # Ask user where to save PDF
    save_path = filedialog.asksaveasfilename(defaultextension=".pdf",
                                             filetypes=[("PDF Files", "*.pdf")],
                                             title="Save Report as PDF",
                                             initialfile=f"{platform}_{report['Name']}.pdf")
    if not save_path:
        return

    c = canvas.Canvas(save_path, pagesize=A4)
    width, height = A4
    y = height - 50

    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, y, f"{platform} Report: {report['Name']}")
    y -= 40
    c.setFont("Helvetica", 12)

    lines = [
        f"Platform: {platform}",
        f"Page/Channel Name: {report['Name']}",
        f"Content: {report['Content']}",
        f"Time: {report['Time']}"
    ]

    for line in lines:
        for subline in split_text(line, 100):
            c.drawString(60, y, subline)
            y -= 20
            if y < 100:
                c.showPage()
                c.setFont("Helvetica", 12)
                y = height - 50

    # Add image if exists
    if report.get("File") and os.path.exists(report["File"]):
        ext = os.path.splitext(report["File"])[1].lower()
        if ext in [".jpg", ".jpeg", ".png"]:
            try:
                img = Image.open(report["File"])
                img_width, img_height = img.size
                max_width = width - 120
                max_height = 300
                ratio = min(max_width / img_width, max_height / img_height, 1)
                img_width = int(img_width * ratio)
                img_height = int(img_height * ratio)
                img = img.resize((img_width, img_height))
                img_path = "temp_img_for_pdf.png"
                img.save(img_path)
                c.drawImage(img_path, 60, y - img_height, width=img_width, height=img_height)
                y -= img_height + 20
                os.remove(img_path)
            except Exception as e:
                c.drawString(60, y, f"(Failed to add image: {e})")
                y -= 20
        else:
            c.drawString(60, y, f"Attached File (video): {report['File']}")
            y -= 20

    c.save()
    messagebox.showinfo("Saved", f"Report saved successfully to:\n{save_path}")

# ---------- UI WINDOW FUNCTIONS ----------
def view_reports():
    win = Toplevel()
    win.title("All Reports Collection")
    win.geometry("800x600")
    win.config(bg="#eaf6ff")

    Label(win, text="📋 All Social Media Reports", font=("Arial", 16, "bold"), bg="#eaf6ff").pack(pady=10)

    canvas_widget = Canvas(win, bg="#eaf6ff", highlightthickness=0)
    scrollbar = Scrollbar(win, orient=VERTICAL, command=canvas_widget.yview)
    scroll_frame = Frame(canvas_widget, bg="#eaf6ff")
    scroll_frame.bind("<Configure>", lambda e: canvas_widget.configure(scrollregion=canvas_widget.bbox("all")))
    canvas_widget.create_window((0, 0), window=scroll_frame, anchor="nw")
    canvas_widget.configure(yscrollcommand=scrollbar.set)
    canvas_widget.pack(side=LEFT, fill=BOTH, expand=True)
    scrollbar.pack(side=RIGHT, fill=Y)

    for platform, items in reports.items():
        Label(scroll_frame, text=f"{platform} Reports", font=("Arial", 13, "bold"), bg="#eaf6ff", fg="blue").pack(anchor="w", padx=20, pady=5)
        if not items:
            Label(scroll_frame, text="(No reports yet)", bg="#eaf6ff", fg="gray").pack(anchor="w", padx=40)

        for idx, r in enumerate(items):
            frame = Frame(scroll_frame, bg="white", bd=2, relief="ridge")
            frame.pack(anchor="w", padx=40, pady=5, fill="x")

            Label(frame, text=f"Page/Channel: {r['Name']}", font=("Arial", 10, "bold"), bg="white").pack(anchor="w", padx=10, pady=2)
            Label(frame, text=f"Content: {r['Content']}", bg="white", wraplength=600, justify=LEFT).pack(anchor="w", padx=10)
            Label(frame, text=f"🕒 {r['Time']}", bg="white", fg="gray").pack(anchor="w", padx=10, pady=2)

            if r.get("File") and os.path.exists(r["File"]):
                ext = os.path.splitext(r["File"])[1].lower()
                if ext in [".jpg", ".jpeg", ".png"]:
                    try:
                        img = Image.open(r["File"])
                        img.thumbnail((100, 100))
                        img_tk = ImageTk.PhotoImage(img)
                        lbl_img = Label(frame, image=img_tk, bg="white")
                        lbl_img.image = img_tk
                        lbl_img.pack(anchor="w", padx=10, pady=5)
                    except Exception as e:
                        Label(frame, text=f"(Image not found: {e})", bg="white", fg="red").pack(anchor="w", padx=10)
                else:
                    def open_file(path=r["File"]):
                        os.startfile(path) if os.name == "nt" else os.system(f"open '{path}'")
                    Button(frame, text=f"▶ Open Media: {os.path.basename(r['File'])}", bg="#03a9f4", fg="white", command=open_file).pack(anchor="w", padx=10, pady=5)
            elif r.get("File"):
                Label(frame, text=f"(File not found: {os.path.basename(r['File'])})", bg="white", fg="red").pack(anchor="w", padx=10)

            btn_frame = Frame(frame, bg="white")
            btn_frame.pack(anchor="e", padx=10, pady=3)
            Button(btn_frame, text="✏️ Edit", bg="#ff9800", fg="white", command=lambda p=platform, i=idx: edit_report(p, i, win)).pack(side=LEFT, padx=5)
            Button(btn_frame, text="🗑 Delete", bg="#d32f2f", fg="white", command=lambda p=platform, i=idx: delete_report(p, i, win)).pack(side=LEFT, padx=5)
            Button(btn_frame, text="💾 Save Report", bg="#6a1b9a", fg="white", command=lambda p=platform, i=idx: save_report_file(p, i)).pack(side=LEFT, padx=5)

def add_report(platform):
    win = Toplevel()
    win.title(f"{platform} Report Form")
    win.geometry("450x400")
    win.config(bg="#fff8e1")

    Label(win, text=f"📝 Add {platform} Report", font=("Arial", 14, "bold"), bg="#fff8e1").pack(pady=10)
    Label(win, text="Page/Channel Name:", bg="#fff8e1").pack()
    name_entry = Entry(win, width=35)
    name_entry.pack(pady=5)

    Label(win, text="Report Content:", bg="#fff8e1").pack()
    content_entry = Entry(win, width=35)
    content_entry.pack(pady=5)

    Label(win, text="Attach Image/Video:", bg="#fff8e1").pack(pady=5)
    file_label = Label(win, text="(No file selected)", bg="#fff8e1", fg="gray", wraplength=300)
    file_label.pack()

    def choose_file():
        fpath = filedialog.askopenfilename(title="Select Image or Video",
                                           filetypes=[("Media Files", "*.jpg *.png *.jpeg *.mp4 *.mov *.avi")])
        if fpath:
            file_label.config(text=fpath)

    Button(win, text="📎 Choose File", bg="#8e24aa", fg="white", command=choose_file).pack(pady=5)
    Button(win, text="💾 Save Report", bg="#1976d2", fg="white",
           command=lambda: save_report(platform, name_entry.get(), content_entry.get(), file_label.cget("text"))).pack(pady=20)

# ---------- MAIN WINDOW ----------
if __name__ == "__main__":
    root = Tk()
    root.title("Social Media Report Organizer")
    root.geometry("460x520")
    root.config(bg="#fce4ec")

    Label(root, text="📱 Social Media Report Organizer", font=("Arial", 16, "bold"), bg="#fce4ec", fg="#880e4f").pack(pady=20)

    Button(root, text="TikTok Report", font=("Arial", 12, "bold"), bg="#000000", fg="white", width=20,
           command=lambda: add_report("TikTok")).pack(pady=10)
    Button(root, text="Facebook Report", font=("Arial", 12, "bold"), bg="#1877f2", fg="white", width=20,
           command=lambda: add_report("Facebook")).pack(pady=10)
    Button(root, text="Telegram Report", font=("Arial", 12, "bold"), bg="#0088cc", fg="white", width=20,
           command=lambda: add_report("Telegram")).pack(pady=10)
    Button(root, text="📋 View All Reports", font=("Arial", 12, "bold"), bg="#43a047", fg="white", width=20,
           command=view_reports).pack(pady=25)

    Label(root, text="© 2025 Kirirom Moto Shop | Smart Report System", font=("Arial", 9),
          bg="#fce4ec", fg="gray").pack(side=BOTTOM, pady=10)

    root.mainloop()
