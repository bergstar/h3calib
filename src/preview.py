"""Orthographic CAD preview from the actual layer cross sections of the assembly."""
import io
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def render(sheet):
    scale = 14
    x0, y0, _, x1, y1, z1 = sheet.bounding_box()
    dims = (round((x1-x0+16)*scale), round((y1-y0+16)*scale))
    height = Image.new("L", dims)
    layers = round(z1*5)
    step = min(24, 255//layers)
    for layer in range(layers):
        section = sheet.slice((layer+.5)/5)
        mask = Image.new("1", dims)
        pen = ImageDraw.Draw(mask)
        # Paint positive rings first, then their holes.
        rings = section.to_polygons()
        for ring in sorted(rings, key=lambda p: -abs(signed_area(p))):
            points = [(round((x-x0+8)*scale), round((y1-y+8)*scale)) for x, y in ring]
            pen.polygon(points, fill=int(signed_area(ring)>0))
        height.paste((layer+1)*step, mask=mask)
    # Bevel lighting and a soft cast shadow make the height steps visible.
    h = np.asarray(height, dtype=np.float32)
    dz_y, dz_x = np.gradient(np.asarray(height.filter(ImageFilter.GaussianBlur(1.25)), dtype=np.float32))
    light = np.clip((dz_x+dz_y*1.6)*.045, -.8, .85)
    shade = np.zeros_like(h)
    for i in range(1, 16):
        diff = np.roll(h, (i, i//2), (0, 1)) - h - 13*i
        shade = np.maximum(shade, diff)
    occlusion = np.maximum(np.asarray(height.filter(ImageFilter.GaussianBlur(6))) - h, 0)
    pixels = np.empty((*h.shape, 3), dtype=np.uint8)
    for k, base in enumerate((38, 134, 137)):
        surface = base + h*.14 + np.minimum(light, 0)*base + np.maximum(light, 0)*(255-base)
        bg = 245 + k*2
        pixels[:, :, k] = np.clip(np.where(h>0, surface, bg) - shade*.36 - occlusion*.46, 0, 255)
    return Image.fromarray(pixels).resize((2100, round(2100*dims[1]/dims[0])), Image.Resampling.LANCZOS)


def signed_area(ring):
    x, y = ring.T
    return np.dot(x, np.roll(y, -1))-np.dot(y, np.roll(x, -1))


def thumbnail(preview, size):
    thumb = Image.new("RGBA", (size, size), (245, 247, 249, 255))
    img = preview.resize((size, round(size*preview.height/preview.width)), Image.Resampling.LANCZOS)
    thumb.paste(img, (0, (size-img.height)//2))
    stream = io.BytesIO()
    thumb.save(stream, format="PNG")
    return stream.getvalue()
