#!/usr/bin/env python3
# generate_rack_labels.py
# Usage:
#   python generate_rack_labels.py /path/to/racks.csv --out out --dpi 300 --page-height-cm 35.6
#
# CSV format (no header or with header): name,barcode
# Example row: A-C1-R5,WHAC1R5

import csv
import argparse
import os
from collections import defaultdict
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont
from barcode import Code128
from barcode.writer import ImageWriter
import platform

CM_TO_IN = 0.3937007874

def create_pdf_output(groups, args, title_font_size, barcode_text_font_size):
    """Create PDF output as alternative to JPG with proper font scaling."""
    try:
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        
        # Try to register a system font
        system_fonts = [
            ("/System/Library/Fonts/Helvetica.ttc", "Helvetica"),
            ("/System/Library/Fonts/Arial.ttf", "Arial"),
            ("C:\\Windows\\Fonts\\arial.ttf", "Arial"),
        ]
        
        font_registered = False
        for font_path, font_name in system_fonts:
            if os.path.isfile(font_path):
                try:
                    pdfmetrics.registerFont(TTFont(font_name, font_path))
                    font_registered = True
                    print(f"Registered font: {font_name}")
                    break
                except:
                    continue
        
        if not font_registered:
            print("Could not register system font, using default")
        
        for g, items in groups.items():
            pdf_path = os.path.join(args.out, f"{g}.pdf")
            c = canvas.Canvas(pdf_path, pagesize=A4)
            
            # Calculate dimensions
            page_width = args.width_cm * cm
            page_height = args.page_height_cm * cm
            block_height = page_height / len(items)
            
            y_position = page_height
            
            for rec in items:
                # Title
                title_font_name = "Helvetica-Bold" if font_registered else "Helvetica-Bold"
                c.setFont(title_font_name, title_font_size)
                title_width = c.stringWidth(rec["name"], title_font_name, title_font_size)
                c.drawString((page_width - title_width) / 2, y_position - block_height * 0.2, rec["name"])
                
                # Barcode (we'll still use PIL for this and embed as image)
                barcode_img = make_code128_no_text(rec["barcode"], int(block_height * 0.4 * 72))  # Convert to points
                barcode_img = barcode_img.resize((int(page_width * 0.8), int(barcode_img.height * page_width * 0.8 / barcode_img.width)))
                
                # Save barcode to temp file and embed
                temp_path = f"/tmp/barcode_{rec['barcode']}.png"
                barcode_img.save(temp_path)
                c.drawImage(temp_path, (page_width - barcode_img.width) / 2, y_position - block_height * 0.7, 
                           width=barcode_img.width, height=barcode_img.height)
                
                # Barcode text
                barcode_text_font_name = "Helvetica" if font_registered else "Helvetica"
                c.setFont(barcode_text_font_name, barcode_text_font_size)
                text_width = c.stringWidth(rec["barcode"], barcode_text_font_name, barcode_text_font_size)
                c.drawString((page_width - text_width) / 2, y_position - block_height * 0.9, rec["barcode"])
                
                y_position -= block_height
                os.remove(temp_path)
            
            c.save()
            print(f"Wrote {pdf_path}")
            
    except ImportError:
        print("reportlab not available for PDF generation. Install with: pip install reportlab")
        return False
    except Exception as e:
        print(f"PDF generation failed: {e}")
        return False
    
    return True

def cm_to_px(cm, dpi):
    return int(round(cm * CM_TO_IN * dpi))

def make_code128(barcode_text: str, height_px: int) -> Image.Image:
    """Return a PIL image of a Code128 barcode with quiet zone."""
    # Generate with python-barcode into a PIL image
    writer = ImageWriter()
    # module_height controls vertical bars; quiet_zone (in modules) adds sides padding.
    # We'll resize horizontally after to match our label width, so use a comfortable base.
    options = {
        "module_height": max(20, height_px * 0.6 / 3),  # coarse; will be scaled later
        "text": barcode_text,   # show human readable under bars
        "font_size": int(height_px * 0.20),  # will scale later
        "write_text": True,
        "quiet_zone": 3,        # small left/right breathing room
    }
    code = Code128(barcode_text, writer=writer)
    buf = BytesIO()
    code.write(buf, options)
    buf.seek(0)
    img = Image.open(buf).convert("RGB")
    return img

def make_code128_no_text(barcode_text: str, height_px: int) -> Image.Image:
    """Return a PIL image of a Code128 barcode without text underneath."""
    writer = ImageWriter()
    options = {
        "module_height": max(20, height_px * 0.4 / 3),  # Make barcode half the height (0.4 instead of 0.8)
        "write_text": False,    # Don't show text under barcode
        "quiet_zone": 1,        # Minimal quiet zone to maximize barcode width
        "module_width": 2.0,    # Make bars wider for better visibility
    }
    code = Code128(barcode_text, writer=writer)
    buf = BytesIO()
    code.write(buf, options)
    buf.seek(0)
    img = Image.open(buf).convert("RGB")
    return img

def draw_label_block(draw: ImageDraw.ImageDraw, canvas: Image.Image, top: int, left: int,
                     width: int, height: int, title: str, barcode_text: str,
                     title_font: ImageFont.ImageFont, barcode_text_font: ImageFont.ImageFont):
    """Draw one label block framed with a thin border, title on top, barcode in the middle, barcode text below."""
    # Border
    draw.rectangle([left, top, left + width - 1, top + height - 1], outline=(0, 0, 0), width=4)

    # Title (much larger font)
    pad = int(0.02 * height)  # Reduce padding since font is much larger
    title_y = top + pad
    # Centered title
    tw, th = draw.textbbox((0,0), title, font=title_font)[2:]
    draw.text((left + (width - tw)//2, title_y), title, fill=(0,0,0), font=title_font)

    # Calculate barcode area - 8cm wide with 1cm margins
    bar_top = title_y + th + int(0.06 * height)  # Reduce gap since barcode is shorter
    # Reserve space for barcode text at bottom - increase for larger text
    barcode_text_area = int(0.25 * height)  # Reserve 25% for larger barcode text
    bar_bottom = top + height - barcode_text_area - int(0.03 * height)
    bar_height = max(30, bar_bottom - bar_top)
    
    # Calculate target barcode width: 8cm = 80% of 10cm total width
    target_w = int(0.8 * width)  # 8cm out of 10cm
    side_pad = int(0.1 * width)  # 1cm margin on each side
    
    # Generate barcode with no text (we'll add it separately)
    barcode_img = make_code128_no_text(barcode_text, bar_height)
    
    # Debug output
    print(f"Barcode for {barcode_text}: original size {barcode_img.width}x{barcode_img.height}, target width: {target_w}")
    
    # Force the barcode to exactly the target width
    # First, scale to target width
    scale = target_w / barcode_img.width
    new_w = target_w  # Force exact width
    new_h = int(barcode_img.height * scale)
    barcode_img = barcode_img.resize((new_w, new_h), Image.LANCZOS)
    
    # If too tall, clamp height but keep width
    if new_h > bar_height:
        barcode_img = barcode_img.resize((new_w, bar_height), Image.LANCZOS)
        new_h = bar_height

    # Calculate position
    x = left + side_pad  # Exact 1cm margin from left
    y = bar_top + (bar_height - new_h) // 2
    
    print(f"Final barcode size: {new_w}x{new_h}, position: x={x}, y={y}")

    # Paste barcode centered horizontally with exact margins
    canvas.paste(barcode_img, (x, y))
    
    # Add barcode text below the barcode
    barcode_text_y = y + new_h + int(0.02 * height)
    bt_w, bt_h = draw.textbbox((0,0), barcode_text, font=barcode_text_font)[2:]
    draw.text((left + (width - bt_w)//2, barcode_text_y), barcode_text, fill=(0,0,0), font=barcode_text_font)

def group_key(name: str) -> str:
    # Expected formats like "A-C1-R5" or "B-C2-R1"
    parts = name.split("-")
    if len(parts) >= 2:
        return f"{parts[0]}-{parts[1]}"
    return name  # fallback: no grouping info

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv_path")
    ap.add_argument("--out", default="out_labels")
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--width-cm", type=float, default=10.0,
                    help="Final image width in centimeters (default 10 cm)")
    ap.add_argument("--page-height-cm", type=float, default=35.6,
                    help="Target page height in centimeters (default 35.6 cm)")
    ap.add_argument("--font", default=None,
                    help="Path to a TTF font (bold suggested). If omitted, system fonts are tried.")
    ap.add_argument("--format", choices=["jpg", "pdf"], default="jpg",
                    help="Output format: jpg (default) or pdf")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)

    width_px = cm_to_px(args.width_cm, args.dpi)
    page_height_px = cm_to_px(args.page_height_cm, args.dpi)

    # Load fonts with reasonable sizes (1/4 of previous size)
    title_font_size = max(36, int(width_px * 0.12))  # 12% of width, minimum 36pt (1/4 of 144pt)
    barcode_text_font_size = max(22, int(width_px * 0.075))  # 7.5% of width, minimum 22pt (1/4 of 90pt)
    
    # Try to find and use system fonts
    system_fonts = [
        "/System/Library/Fonts/Helvetica.ttc",  # macOS
        "/System/Library/Fonts/Arial.ttf",      # macOS
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # Linux
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",  # Linux
        "C:\\Windows\\Fonts\\arial.ttf",        # Windows
        "C:\\Windows\\Fonts\\calibri.ttf",      # Windows
    ]
    
    title_font = None
    barcode_text_font = None
    
    # First try user-provided font
    if args.font and os.path.isfile(args.font):
        try:
            title_font = ImageFont.truetype(args.font, size=title_font_size)
            barcode_text_font = ImageFont.truetype(args.font, size=barcode_text_font_size)
            print(f"Using user-provided font. Title size: {title_font_size}pt, Barcode text size: {barcode_text_font_size}pt")
        except Exception as e:
            print(f"Failed to load user font: {e}")
    
    # If user font failed, try system fonts
    if not title_font:
        for font_path in system_fonts:
            if os.path.isfile(font_path):
                try:
                    title_font = ImageFont.truetype(font_path, size=title_font_size)
                    barcode_text_font = ImageFont.truetype(font_path, size=barcode_text_font_size)
                    print(f"Using system font {font_path}. Title size: {title_font_size}pt, Barcode text size: {barcode_text_font_size}pt")
                    break
                except Exception as e:
                    print(f"Failed to load system font {font_path}: {e}")
                    continue
    
    # Fallback to default (this will be small, but we'll handle it)
    if not title_font:
        title_font = ImageFont.load_default()
        barcode_text_font = ImageFont.load_default()
        print(f"WARNING: Using PIL default font - text will be small! Target sizes were Title: {title_font_size}pt, Barcode text: {barcode_text_font_size}pt")

    # Read CSV
    rows = []
    with open(args.csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        # handle no header case
        if reader.fieldnames is None or set([h.lower() for h in reader.fieldnames]) == {None}:
            f.seek(0)
            reader = csv.reader(f)
            for name, barcode in reader:
                rows.append({"name": name.strip(), "barcode": barcode.strip()})
        else:
            # normalize headers
            field_map = {k.lower(): k for k in reader.fieldnames}
            for r in reader:
                rows.append({"name": r[field_map.get("name")].strip(),
                             "barcode": r[field_map.get("barcode")].strip()})

    # Group by aisle+column
    groups = defaultdict(list)
    for r in rows:
        groups[group_key(r["name"])].append(r)

    # For each group, sort by row descending if pattern matches R#
    def sort_key(rec):
        name = rec["name"]
        if "-R" in name:
            try:
                return -int(name.split("-R")[-1])  # R5 top … R1 bottom if desired
            except ValueError:
                return 0
        return 0

    for g in groups:
        groups[g].sort(key=sort_key)

    # Render each group
    if args.format == "pdf":
        # Use PDF output with proper font scaling
        success = create_pdf_output(groups, args, title_font_size, barcode_text_font_size)
        if not success:
            print("PDF generation failed, falling back to JPG")
            args.format = "jpg"
    
    if args.format == "jpg":
        # Original JPG output
        for g, items in groups.items():
            n = max(1, len(items))
            # Make the page height such that blocks are equal and near requested page height
            # Each block height is integer; we fit them exactly into page_height_px to match your sample
            block_h = page_height_px // n
            canvas_h = block_h * n

            img = Image.new("RGB", (width_px, canvas_h), color="white")
            draw = ImageDraw.Draw(img)

            y = 0
            for rec in items:
                draw_label_block(draw, img, y, 0, width_px, block_h, rec["name"], rec["barcode"], title_font, barcode_text_font)
                y += block_h

            out_path = os.path.join(args.out, f"{g}.jpg")
            img.save(out_path, dpi=(args.dpi, args.dpi))
            print(f"Wrote {out_path}")

if __name__ == "__main__":
    main()
