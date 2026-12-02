import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from PIL import Image, ImageDraw, ImageTk, ImageColor


PEACH_BG = "#FFE8D6"       
PEACH_PANEL = "#FFD7BA"    
PEACH_BUTTON = "#FFBE98"   
PEACH_HOVER = "#FFA877"    
TEXT_COLOR = "#5C3D2E"     
FONT_MAIN = ("Arial", 10, "bold")


CANVAS_WIDTH = 900
CANVAS_HEIGHT = 550
MAX_UNDO = 30              

root = tk.Tk()
root.title("My Paint Application")
root.geometry("1000x780")
root.configure(bg=PEACH_BG)

canvas_frame = tk.Frame(root, bg=PEACH_BUTTON, padx=4, pady=4)
canvas_frame.pack(padx=20, pady=15)

canvas = tk.Canvas(canvas_frame, width=CANVAS_WIDTH, height=CANVAS_HEIGHT,
                   bg="white", cursor="cross", highlightthickness=0)
canvas.pack()


image = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), "white")
draw = ImageDraw.Draw(image)
canvas_image = None


current_color = "black"
brush_size = 5
tool = "brush"
start_x = start_y = None
last_x = last_y = None
preview_shape = None
history = []               

fill_var = tk.BooleanVar(value=False)   



def save_state():
    """Remember the current image so Undo can bring it back."""
    history.append(image.copy())
    if len(history) > MAX_UNDO:
        history.pop(0)


def undo(event=None):
    """Remove the most recent drawing action."""
    global image, draw, preview_shape
    if not history:
        return
    image = history.pop()
    draw = ImageDraw.Draw(image)
    preview_shape = None
    refresh_canvas()



def apply_color(color):
    """Set the drawing color and update the color button."""
    global current_color, tool
    current_color = color
    if tool == "eraser":
        tool = "brush"
    color_button.config(bg=current_color)


def choose_color():
    """Open the color chooser and update the drawing color."""
    selected = colorchooser.askcolor(title="Choose a color")
    if selected[1] is not None:
        apply_color(selected[1])


def set_tool(selected_tool):
    """Change the active drawing tool."""
    global tool
    tool = selected_tool


def change_brush_size(value):
    """Update the brush size using the slider."""
    global brush_size
    brush_size = int(float(value))



def draw_segment(x1, y1, x2, y2, color):
    """Draw a round-ended line on the Pillow image so it matches the canvas."""
    r = brush_size / 2
    draw.line((x1, y1, x2, y2), fill=color, width=brush_size)
    draw.ellipse((x1 - r, y1 - r, x1 + r, y1 + r), fill=color)
    draw.ellipse((x2 - r, y2 - r, x2 + r, y2 + r), fill=color)


def start_drawing(event):
    """Remember the mouse position when drawing starts."""
    global last_x, last_y, start_x, start_y
    if tool == "bucket":                  
        bucket_fill(event.x, event.y)     
        return     
    last_x, last_y = event.x, event.y
    start_x, start_y = event.x, event.y
    if tool in ("brush", "eraser"):
        save_state()
        color = "white" if tool == "eraser" else current_color
        draw_segment(event.x, event.y, event.x, event.y, color)  
        r = brush_size / 2
        canvas.create_oval(event.x - r, event.y - r, event.x + r, event.y + r,
                           fill=color, outline=color)


def draw_motion(event):
    """Draw while the left mouse button is held."""
    global last_x, last_y
    color = "white" if tool == "eraser" else current_color
    if tool in ("brush", "eraser"):
        canvas.create_line(last_x, last_y, event.x, event.y,
                           fill=color, width=brush_size,
                           capstyle=tk.ROUND)
        draw_segment(last_x, last_y, event.x, event.y, color)
        last_x, last_y = event.x, event.y
    else:
        preview_shape_drawing(event)



def triangle_points(x1, y1, x2, y2):
    """Return the three corners of a triangle inside the dragged box."""
    return [(x1 + x2) / 2, y1, x2, y2, x1, y2]


def preview_shape_drawing(event):
    """Show a temporary shape while the mouse is dragged."""
    global preview_shape
    if preview_shape is not None:
        canvas.delete(preview_shape)
    fill = current_color if fill_var.get() else ""
    if tool == "line":
        preview_shape = canvas.create_line(
            start_x, start_y, event.x, event.y,
            fill=current_color, width=brush_size)
    elif tool == "rectangle":
        preview_shape = canvas.create_rectangle(
            start_x, start_y, event.x, event.y,
            outline=current_color, fill=fill, width=brush_size)
    elif tool == "oval":
        preview_shape = canvas.create_oval(
            start_x, start_y, event.x, event.y,
            outline=current_color, fill=fill, width=brush_size)
    elif tool == "triangle":
        preview_shape = canvas.create_polygon(
            triangle_points(start_x, start_y, event.x, event.y),
            outline=current_color, fill=fill, width=brush_size)


def finish_drawing(event):
    """Store the selected shape in the Pillow image."""
    global preview_shape
    if tool not in ("line", "rectangle", "oval", "triangle"):
        return
    if (event.x, event.y) == (start_x, start_y):   
        preview_shape = None
        refresh_canvas()
        return

    save_state()
    
    x1, x2 = sorted((start_x, event.x))
    y1, y2 = sorted((start_y, event.y))
    fill = current_color if fill_var.get() else None

    if tool == "line":
        draw.line((start_x, start_y, event.x, event.y),
                  fill=current_color, width=brush_size)
    elif tool == "rectangle":
        draw.rectangle((x1, y1, x2, y2), fill=fill,
                       outline=current_color, width=brush_size)
    elif tool == "oval":
        draw.ellipse((x1, y1, x2, y2), fill=fill,
                     outline=current_color, width=brush_size)
    elif tool == "triangle":
        pts = triangle_points(start_x, start_y, event.x, event.y)
        corners = [(pts[0], pts[1]), (pts[2], pts[3]), (pts[4], pts[5])]
        if fill:
            draw.polygon(corners, fill=fill)
        draw.line(corners + [corners[0]], fill=current_color,
                  width=brush_size, joint="curve")
    preview_shape = None
    refresh_canvas()

def bucket_fill(x, y):
    """Fill the clicked area with the current color."""
    if not (0 <= x < CANVAS_WIDTH and 0 <= y < CANVAS_HEIGHT):
        return
    new_color = ImageColor.getrgb(current_color)
    if image.getpixel((x, y)) == new_color:   
        return
    save_state()                               
    ImageDraw.floodfill(image, (x, y), new_color, thresh=30)
    refresh_canvas()       



def refresh_canvas():
    """Display the current Pillow image on the Tkinter canvas."""
    global canvas_image
    canvas.delete("all")
    canvas_image = ImageTk.PhotoImage(image)
    canvas.create_image(0, 0, anchor="nw", image=canvas_image)


def clear_canvas():
    """Ask for confirmation, then replace the drawing with a blank image."""
    global image, draw, preview_shape
    answer = messagebox.askyesno("Clear canvas",
                                 "Are you sure you want to clear the canvas?")
    if not answer:
        return
    save_state()                      
    image = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), "white")
    draw = ImageDraw.Draw(image)
    preview_shape = None
    refresh_canvas()




def open_image():
    """Open an image and display it on the canvas."""
    global image, draw
    file_path = filedialog.askopenfilename(
        filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp")])
    if file_path:
        try:
            opened_image = Image.open(file_path).convert("RGB")
            opened_image = opened_image.resize((CANVAS_WIDTH, CANVAS_HEIGHT))
            save_state()
            image = opened_image
            draw = ImageDraw.Draw(image)
            refresh_canvas()
        except Exception as error:
            messagebox.showerror("Error", f"Could not open image:\n{error}")


def save_image():
    """Save the current drawing as an image file."""
    file_path = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[("PNG Image", "*.png"),
                   ("JPEG Image", "*.jpg"),
                   ("Bitmap Image", "*.bmp")])
    if file_path:
        try:
            image.save(file_path)
            messagebox.showinfo("Saved", "Your drawing has been saved!")
        except Exception as error:
            messagebox.showerror("Error", f"Could not save image:\n{error}")



def make_button(parent, text, command):
    """Create one peach button so we do not repeat the styling."""
    return tk.Button(parent, text=text, command=command,
                     bg=PEACH_BUTTON, fg=TEXT_COLOR,
                     activebackground=PEACH_HOVER, activeforeground=TEXT_COLOR,
                     font=FONT_MAIN, relief="flat", padx=10, pady=4,
                     cursor="hand2")



toolbar = tk.Frame(root, bg=PEACH_PANEL, padx=10, pady=8)
toolbar.pack(pady=(5, 0))

color_button = make_button(toolbar, "Choose Color", choose_color)
color_button.pack(side="left", padx=4)

make_button(toolbar, "Brush",
            lambda: set_tool("brush")).pack(side="left", padx=4)
make_button(toolbar, "Eraser",
            lambda: set_tool("eraser")).pack(side="left", padx=4)
make_button(toolbar, "Line",
            lambda: set_tool("line")).pack(side="left", padx=4)
make_button(toolbar, "Rectangle",
            lambda: set_tool("rectangle")).pack(side="left", padx=4)
make_button(toolbar, "Oval",
            lambda: set_tool("oval")).pack(side="left", padx=4)
make_button(toolbar, "Triangle",
            lambda: set_tool("triangle")).pack(side="left", padx=4)
make_button(toolbar, "Bucket",                     
            lambda: set_tool("bucket")).pack(side="left", padx=4)

tk.Checkbutton(toolbar, text="Fill shapes", variable=fill_var,
               bg=PEACH_PANEL, fg=TEXT_COLOR, font=FONT_MAIN,
               activebackground=PEACH_PANEL, activeforeground=TEXT_COLOR,
               selectcolor=PEACH_BUTTON).pack(side="left", padx=(10, 4))


toolbar2 = tk.Frame(root, bg=PEACH_PANEL, padx=10, pady=8)
toolbar2.pack(pady=5)

tk.Label(toolbar2, text="Brush Size:", bg=PEACH_PANEL,
         fg=TEXT_COLOR, font=FONT_MAIN).pack(side="left", padx=(0, 3))

size_slider = tk.Scale(toolbar2, from_=1, to=100, orient="horizontal",
                       command=change_brush_size, length=150,
                       bg=PEACH_PANEL, fg=TEXT_COLOR,
                       troughcolor=PEACH_BUTTON, highlightthickness=0)
size_slider.set(5)
size_slider.pack(side="left", padx=3)

tk.Label(toolbar2, text="Quick Colors:", bg=PEACH_PANEL,
         fg=TEXT_COLOR, font=FONT_MAIN).pack(side="left", padx=(12, 3))

for name in ("black", "red", "blue", "green", "yellow", "purple"):
    tk.Button(toolbar2, bg=name, activebackground=name, width=3,
              relief="raised", cursor="hand2",
              command=lambda c=name: apply_color(c)).pack(side="left", padx=2)

make_button(toolbar2, "Undo", undo).pack(side="left", padx=(12, 4))
make_button(toolbar2, "Clear", clear_canvas).pack(side="left", padx=4)
make_button(toolbar2, "Open", open_image).pack(side="left", padx=4)
make_button(toolbar2, "Save", save_image).pack(side="left", padx=4)


canvas.bind("<Button-1>", start_drawing)
canvas.bind("<B1-Motion>", draw_motion)
canvas.bind("<ButtonRelease-1>", finish_drawing)
root.bind("<Control-z>", undo)      

root.mainloop()
