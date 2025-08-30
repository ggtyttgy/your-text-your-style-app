\
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_PARAGRAPH_ALIGNMENT
from pptx.dml.color import RGBColor
from io import BytesIO
import random
from typing import List, Dict, Any

def extract_template_images(prs: Presentation) -> list[bytes]:
    # Collect raw image blobs from the template; may include duplicates.
    blobs = []
    pkg = prs.part.package
    if hasattr(pkg, "image_parts"):
        for img in pkg.image_parts:
            try:
                blobs.append(img.blob)
            except Exception:
                pass
    return blobs

def pick_layout(prs: Presentation, want_title_and_content: bool = True):
    # Heuristic: prefer a layout that has placeholders for title + bullets
    for layout in prs.slide_layouts:
        ph_types = [ph.placeholder_format.type for ph in layout.placeholders]
        if want_title_and_content and len(layout.placeholders) >= 2:
            return layout
    # Fallback to first layout
    return prs.slide_layouts[0]

def add_bullets(textframe, bullets: list[str]):
    # Clears default paragraph if empty
    textframe.clear()
    for i, bullet in enumerate(bullets):
        p = textframe.add_paragraph() if i > 0 else textframe.paragraphs[0]
        p.text = bullet.strip()
        p.level = 0
        p.font.size = Pt(18)
    # Left align for readability
    for p in textframe.paragraphs:
        p.alignment = PP_PARAGRAPH_ALIGNMENT.LEFT

def add_background_image(slide, image_blob: bytes):
    # Add a faint image on the right or bottom for visual interest
    # Slide size defaults to 10 x 7.5 inches (914400 EMU per inch)
    prs = slide.part.presentation
    width, height = prs.slide_width, prs.slide_height
    # Place at 60% width, scaled to 35% of slide width
    img = BytesIO(image_blob)
    pic_width = int(width * 0.35)
    left = int(width * 0.6)
    top = int(height * 0.2)
    try:
        slide.shapes.add_picture(img, left, top, width=pic_width)
    except Exception:
        pass

def build_presentation(template_path: str, plan: Dict[str, Any]) -> BytesIO:
    base = Presentation(template_path)  # Load template to inherit masters, colors, fonts
    images = extract_template_images(base)

    # Create a NEW file based on the same template so theme carries over
    prs = Presentation(template_path)

    for idx, slide_spec in enumerate(plan.get("slides", [])):
        layout = pick_layout(prs, want_title_and_content=True)
        slide = prs.slides.add_slide(layout)

        # Title
        try:
            title_shape = slide.shapes.title
            if title_shape is not None:
                title_shape.text_frame.clear()
                title_shape.text = slide_spec.get("title", f"Slide {idx+1}")[:120]
                title_shape.text_frame.paragraphs[0].font.size = Pt(32)
        except Exception:
            pass

        # Content placeholder (first non-title placeholder)
        body = None
        for ph in slide.placeholders:
            if ph != slide.shapes.title and hasattr(ph, "text_frame"):
                body = ph
                break
        if body is not None:
            bullets = slide_spec.get("bullets", [])
            if isinstance(bullets, list) and bullets:
                add_bullets(body.text_frame, bullets)

        # Optional decorative image from template assets
        if images and idx % 2 == 1:
            add_background_image(slide, random.choice(images))

        # Speaker notes (if present)
        notes = slide.notes_slide
        speaker = slide_spec.get("speaker_notes") or ""
        if speaker:
            notes.notes_text_frame.text = speaker

    out = BytesIO()
    prs.save(out)
    out.seek(0)
    return out
