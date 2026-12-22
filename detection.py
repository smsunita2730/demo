import cv2

def detection_agent(path):
    """Find geometric regions only. This is NOT a trained symbol classifier."""
    img = cv2.imread(path)
    if img is None:
        raise ValueError("Unable to read image during detection.")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    h, w = gray.shape
    items = []
    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        x, y, bw, bh = cv2.boundingRect(contour)
        area = bw * bh
        if area < 180 or bw < 8 or bh < 8 or area > (w * h * 0.08):
            continue
        # Avoid excessive nested duplicate contours by rough box deduplication.
        if any(abs(x-a["bbox"][0]) < 5 and abs(y-a["bbox"][1]) < 5 and
               abs(bw-a["bbox"][2]) < 8 and abs(bh-a["bbox"][3]) < 8 for a in items):
            continue
        items.append({"id": f"G{len(items)+1}", "type": "geometric_candidate",
                      "bbox": [int(x), int(y), int(bw), int(bh)], "confidence": None})
        if len(items) >= 80:
            break
    return items
