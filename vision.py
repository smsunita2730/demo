import cv2

def vision_agent(path):
    image = cv2.imread(path)
    if image is None:
        raise ValueError("Could not read uploaded image. Please use a valid PNG/JPG/BMP/TIFF file.")
    height, width = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return {"width": int(width), "height": int(height), "channels": int(image.shape[2]),
            "mean_brightness": round(float(gray.mean()), 2),
            "description": "Image loaded and prepared for schematic analysis."}
