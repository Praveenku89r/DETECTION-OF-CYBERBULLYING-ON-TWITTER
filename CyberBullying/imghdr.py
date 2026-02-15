from io import BytesIO

try:
    from PIL import Image
except Exception:
    Image = None


def what(file, h=None):
    """Minimal replacement for the standard library imghdr.what.

    Supports passing a filename or a bytes buffer via the h parameter.
    Returns strings like 'jpeg', 'png', 'gif', 'bmp', 'tiff' or None.
    """
    if Image is None:
        return None
    try:
        if h is not None:
            img = Image.open(BytesIO(h))
        else:
            img = Image.open(file)
        fmt = img.format.lower()
        if fmt in ("jpeg", "png", "gif", "bmp", "tiff"):
            return fmt
        return None
    except Exception:
        return None
