def ocr_agent(path):
    """Optional OCR. Requires the Tesseract executable installed separately."""
    try:
        import pytesseract
        from PIL import Image
        text = pytesseract.image_to_string(Image.open(path), config="--psm 11")
        return [line.strip() for line in text.splitlines() if line.strip()]
    except Exception:
        return []
