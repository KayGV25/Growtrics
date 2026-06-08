import asyncio
import os
import uuid
from typing import Optional, Callable
import textwrap

try:
    from PIL import Image, ImageDraw, ImageFont
except Exception:
    Image = ImageDraw = ImageFont = None

HAVE_MOVIEPY = False
ImageSequenceClip = None
try:
    from moviepy.editor import ImageSequenceClip
    HAVE_MOVIEPY = True
except Exception:
    try:
        from moviepy import ImageSequenceClip
        HAVE_MOVIEPY = True
    except Exception:
        ImageSequenceClip = None
        HAVE_MOVIEPY = False

from app.generation.base import VideoGenerationProvider, VideoGenerationResult
from app.generation.script_generator import generate_script
from app.config import settings


class MockVideoGenerationProvider(VideoGenerationProvider):
    def __init__(self):
        self.artifacts_dir = settings.ARTIFACTS_DIR
        os.makedirs(self.artifacts_dir, exist_ok=True)

    async def generate_video(self, query: str, content_data: dict, progress_callback: Optional[Callable[[int, str], None]] = None) -> VideoGenerationResult:
        # Ensure we have a script
        script = content_data.get("script")
        if not script:
            script, _ = await generate_script(query)

        # Simulate stages with progress updates
        if progress_callback:
            await progress_callback(5, "starting")

        # If moviepy or PIL aren't available, create a placeholder artifact
        if not HAVE_MOVIEPY or Image is None:
            # create a small placeholder file with .mp4 extension
            filename = f"{uuid.uuid4().hex}.mp4"
            out_path = os.path.join(self.artifacts_dir, filename)
            note = (
                f"Placeholder video for query: {query}\n"
                "MoviePy or Pillow not available in this environment.\n"
                "Install moviepy, Pillow and imageio-ffmpeg for real generation.\n"
            )
            try:
                with open(out_path, "w", encoding="utf-8") as f:
                    f.write(note)
            except Exception:
                # as a final fallback, write a tiny binary file
                with open(out_path, "wb") as f:
                    f.write(b"placeholder")

            if progress_callback:
                await progress_callback(100, "completed_placeholder")

            return VideoGenerationResult(file_path=out_path, duration_seconds=0, success=True, error_message="placeholder_created")

        # Create simple frames with text using PIL + moviepy
        frames = []
        lines = [l.strip() for l in script.split('.') if l.strip()]
        # limit to a few frames
        display_lines = lines[:6] if lines else [query]

        # Title slide
        title_text = f"{query}"
        img = Image.new('RGB', (1280, 720), color=(20, 40, 80))
        draw = ImageDraw.Draw(img)
        try:
            title_font = ImageFont.truetype('arial.ttf', 48)
        except Exception:
            title_font = ImageFont.load_default()
        # center title
        try:
            if hasattr(draw, 'textbbox'):
                tb = draw.textbbox((0, 0), title_text, font=title_font)
                tw, th = tb[2] - tb[0], tb[3] - tb[1]
            else:
                tw, th = draw.textsize(title_text, font=title_font)
        except Exception:
            tw, th = title_font.getsize(title_text)
        draw.text(((1280 - tw) / 2, (720 - th) / 2 - 30), title_text, fill=(255,255,255), font=title_font)
        title_path = os.path.join(self.artifacts_dir, f"tmp_{uuid.uuid4().hex}.png")
        img.save(title_path)
        # Add title frames (hold)
        frames.extend([title_path, title_path])

        # Content frames
        for i, text in enumerate(display_lines):
            img = Image.new('RGB', (1280, 720), color=(30 + i*10, 60 + i*10, 120))
            draw = ImageDraw.Draw(img)
            try:
                font = ImageFont.truetype('arial.ttf', 36)
            except Exception:
                font = ImageFont.load_default()
            # Wrap and scale text to fit into the frame
            frame_w, frame_h = 1280, 720
            padding = 80
            max_w = frame_w - padding * 2
            max_h = frame_h - padding * 2

            # Start with preferred font size and reduce if needed
            preferred_size = 36
            min_size = 14
            font_size = preferred_size

            # helper to measure text bbox
            def measure_text(s, f):
                try:
                    if hasattr(draw, 'textbbox'):
                        bx = draw.textbbox((0, 0), s, font=f)
                        return bx[2] - bx[0], bx[3] - bx[1]
                    elif hasattr(draw, 'textsize'):
                        return draw.textsize(s, font=f)
                    else:
                        return f.getsize(s)
                except Exception:
                    try:
                        return f.getsize(s)
                    except Exception:
                        return (len(s) * 8, 16)

            # find font object
            def make_font(sz):
                try:
                    return ImageFont.truetype('arial.ttf', sz)
                except Exception:
                    return ImageFont.load_default()

            # Reduce font size until wrapped lines fit within max_w and max_h
            wrapped = [text]
            while True:
                f = make_font(font_size)
                # estimate average char width
                avg_w, _ = measure_text('M' * 10, f)
                avg_char_w = max(1, int(avg_w / 10))
                max_chars = max(10, int(max_w / avg_char_w))
                wrapped = textwrap.wrap(text, width=max_chars)
                # measure total height
                line_heights = [measure_text(line, f)[1] for line in wrapped]
                total_h = sum(line_heights) + (len(line_heights)-1) * 6
                if total_h <= max_h or font_size <= min_size:
                    break
                font_size -= 2

            # compute starting y to vertically center text block
            total_h = sum([measure_text(line, f)[1] for line in wrapped]) + (len(wrapped)-1) * 6
            start_y = (frame_h - total_h) / 2

            # draw each wrapped line centered
            y = start_y
            for line in wrapped:
                w_line, h_line = measure_text(line, f)
                x = (frame_w - w_line) / 2
                draw.text((x, y), line, fill=(255,255,255), font=f)
                y += h_line + 6
            frame_path = os.path.join(self.artifacts_dir, f"tmp_{uuid.uuid4().hex}.png")
            img.save(frame_path)
            frames.append(frame_path)
            # simple transition: insert a short fade/transition frame (duplicate with dimmed color)
            trans = Image.new('RGB', (1280, 720), color=(10 + i*5, 20 + i*5, 40 + i*5))
            trans_path = os.path.join(self.artifacts_dir, f"tmp_{uuid.uuid4().hex}_t.png")
            trans.save(trans_path)
            frames.append(trans_path)

            if progress_callback:
                await progress_callback(10 + int((i / max(1, len(display_lines))) * 40), f"frame_{i}")

        # Credits frame at end (add before rendering so it appears in the video)
        credit_img = Image.new('RGB', (1280, 720), color=(25, 25, 25))
        d = ImageDraw.Draw(credit_img)
        credit_text = "Generated by Growtrics Prototype"
        try:
            cf = ImageFont.truetype('arial.ttf', 20)
        except Exception:
            cf = ImageFont.load_default()
        try:
            if hasattr(d, 'textbbox'):
                cb = d.textbbox((0, 0), credit_text, font=cf)
                cw, ch = cb[2] - cb[0], cb[3] - cb[1]
            else:
                cw, ch = d.textsize(credit_text, font=cf)
        except Exception:
            cw, ch = cf.getsize(credit_text)
        d.text(((1280 - cw) / 2, (720 - ch) / 2), credit_text, fill=(200,200,200), font=cf)
        credit_path = os.path.join(self.artifacts_dir, f"tmp_{uuid.uuid4().hex}_credit.png")
        credit_img.save(credit_path)
        frames.extend([credit_path, credit_path])

        # Compose video (blocking) in thread
        filename = f"{uuid.uuid4().hex}.mp4"
        out_path = os.path.join(self.artifacts_dir, filename)

        def render_video():
            clip = ImageSequenceClip(frames, fps=1)
            # write_videofile signature differs across moviepy versions; keep minimal args
            clip.write_videofile(out_path, codec='libx264', audio=False)
            clip.close()

        await asyncio.to_thread(render_video)

        # cleanup temporary frame files (files we created starting with tmp_)
        for p in set(frames):
            try:
                # Only remove files that look like temporary frames and are inside artifacts_dir
                if p and os.path.commonpath([os.path.abspath(p), os.path.abspath(self.artifacts_dir)]) == os.path.abspath(self.artifacts_dir):
                    name = os.path.basename(p)
                    if name.startswith("tmp_") and os.path.exists(p):
                        try:
                            os.remove(p)
                        except Exception:
                            pass
            except Exception:
                # defensive: ignore any path issues
                pass

        if progress_callback:
            await progress_callback(90, "compositing")

        # Very naive duration: count frames / fps
        duration =  max(1, len(display_lines))

        if progress_callback:
            await progress_callback(100, "completed")

        return VideoGenerationResult(file_path=out_path, duration_seconds=duration, success=True)

    def estimate_generation_time(self, query: str) -> int:
        return 60

    def validate_output(self, file_path: str) -> bool:
        return os.path.exists(file_path) and os.path.getsize(file_path) > 0
