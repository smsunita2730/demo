import cv2
import numpy as np

def connectivity_agent(path, components):
    """Extract candidate line segments; does not claim verified pin connectivity."""
    image = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(f"Unable to read schematic image: {path}")
    edges = cv2.Canny(image, 40, 120)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=45,
                            minLineLength=25, maxLineGap=8)
    segments = []
    if lines is not None:
        for line in lines[:250]:
            values = np.asarray(line).reshape(-1)
            if values.size >= 4:
                segments.append([int(v) for v in values[:4]])
    return {"candidate_line_segments": segments, "segment_count": len(segments),
            "component_candidate_count": len(components),
            "status": "preliminary_geometry_only",
            "note": "These are image line candidates, not verified electrical nets or pin-to-pin connections."}
