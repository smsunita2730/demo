import json, os, re, urllib.request, urllib.error
DESIGNATOR_RE = re.compile(r"\b(?:R|C|L|D|LED|U|IC|Q|M|J|SW|S|F|T|BAT|B)\s*\d+[A-Z]?\b", re.I)

def _unique(values):
    out=[]; seen=set()
    for value in values:
        value=str(value).strip(); key=value.lower()
        if value and key not in seen: seen.add(key); out.append(value)
    return out

def _labels(data):
    lines=data.get("ocr_text") or []
    joined=" ".join(map(str, lines))
    return _unique(DESIGNATOR_RE.findall(joined)), _unique(lines)

def _ollama(question, data):
    model=os.getenv("OLLAMA_MODEL", "").strip()
    if not model: return None
    base=os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
    compact={"image":data.get("image",{}),"ocr_text":(data.get("ocr_text") or [])[:50],
             "components":(data.get("components") or [])[:30],"connectivity":data.get("connectivity",{}),
             "retrieved_knowledge":(data.get("retrieved_knowledge") or [])[:8]}
    prompt=("You are a careful schematic engineering assistant. Answer the question directly in clear language. "
      "Use the supplied evidence and retrieved notes. Never claim geometric candidates are confirmed components, "
      "never infer exact pin connectivity or component values without evidence, and state uncertainty clearly. "
      "If the image evidence is insufficient, explain what must be inspected. Do not invent a circuit topology.\n\n"
      f"ANALYSIS JSON:\n{json.dumps(compact, ensure_ascii=False)}\n\nQUESTION: {question}")
    body=json.dumps({"model":model,"prompt":prompt,"stream":False}).encode()
    req=urllib.request.Request(base+"/api/generate", data=body, headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req, timeout=100) as resp: result=json.loads(resp.read().decode())
        answer=(result.get("response") or "").strip()
        return answer or None
    except (OSError, ValueError, urllib.error.URLError): return None

def _fallback(question, data, labels, lines, notes):
    q=question.lower(); graph=data.get("connectivity") or {}; img=data.get("image") or {}
    segments=int(graph.get("segment_count") or 0); candidates=len(data.get("components") or [])
    refs={"resistor":[x for x in labels if x.upper().startswith("R")],
          "capacitor":[x for x in labels if x.upper().startswith("C")],
          "led":[x for x in labels if x.upper().startswith(("LED","D"))],
          "battery":[x for x in labels if x.upper().startswith(("BAT","B"))],
          "op amp":[x for x in labels if x.upper().startswith(("U","IC"))],
          "operational amplifier":[x for x in labels if x.upper().startswith(("U","IC"))]}
    if any(k in q for k in ("what components","which components","list components","components present","identify components")):
        if labels: return ("The OCR stage found these possible reference labels: " + ", ".join(labels) + ".\n\n"
          "Typical reference conventions: R = resistor, C = capacitor, U/IC = integrated circuit (which may be an op-amp), D/LED = diode or LED, and B/BAT = battery. "
          "These are label-based interpretations, not verified symbol classifications. Component values are not established.")
        return f"I could not extract reliable component labels. The image contains {candidates} geometric regions that may be symbol candidates; these are not classified components. Try a sharper, tightly cropped image."
    for category in ("resistor","capacitor","led","battery","op amp","operational amplifier"):
        if category in q:
            found=refs[category]
            if found: return f"Possible {category} reference labels from OCR: {', '.join(found)}. This identification is based on the conventional reference prefix, not a verified visual symbol. The image analysis has not confirmed the component value or pin connections."
            return f"No reliable {category} reference label was extracted. OCR labels found: {', '.join(labels) if labels else 'none'}. The geometric detector does not classify component symbols, so I cannot confirm one from this analysis alone."
    if any(k in q for k in ("explain","how does","how do","working principle","how it works","works")):
        parts=[]
        if labels: parts.append("Visible/OCR reference-label candidates: " + ", ".join(labels) + ".")
        else: parts.append("No reliable component reference labels were extracted by OCR.")
        parts.append(f"The image is {img.get('width','?')} × {img.get('height','?')} pixels. The geometry stage found {candidates} symbol-like regions and {segments} candidate line segments.")
        parts.append("These observations are not enough to establish the circuit's working principle. To explain it accurately, the system must verify each symbol, the op-amp part number and pin numbers, supply rails, feedback path, component values, and wire junctions. I will not guess the circuit function from unverified geometry.")
        if notes: parts.append("Relevant local reference notes were retrieved: " + ", ".join(n.get("source", "knowledge note") for n in notes[:4]) + ".")
        return "\n\n".join(parts)
    if any(k in q for k in ("connect","wire","trace","path","junction","net")):
        return (f"The line detector found {segments} candidate line segments. These are image-coordinate segments, not confirmed electrical nets. "
          "A reliable trace needs wire skeletonization, junction-dot detection, symbol-pin localization and crossing-versus-junction reasoning. The current baseline cannot safely state that two named components are electrically connected.")
    if any(k in q for k in ("ocr","text","label","read")):
        return "Text extracted by OCR: " + (" | ".join(lines[:35]) if lines else "No readable text was extracted. Tesseract OCR may not be installed, or the image text may be too small/low contrast.")
    if any(k in q for k in ("fault","wrong","missing","disconnected","broken","problem","safe")):
        return ("I cannot diagnose a real circuit fault from this baseline. It has not verified component pins, wire continuity, junctions, values or intended design. "
          f"It found {candidates} geometric regions and {segments} candidate line segments. A valid fault diagnosis requires a verified connectivity graph and the circuit specification.")
    if any(k in q for k in ("report","summary","summarize","overview")):
        return (f"Schematic analysis report\nImage: {img.get('width','?')} × {img.get('height','?')} pixels\n"
          f"OCR reference candidates: {', '.join(labels) if labels else 'none'}\nGeometric symbol candidates: {candidates}\n"
          f"Candidate line segments: {segments}\n\nThese are preliminary observations, not a verified netlist or complete engineering interpretation.")
    return ("I can answer questions about OCR labels, common component reference prefixes, image observations, preliminary line geometry and general schematic concepts. "
      f"Current OCR labels: {', '.join(labels) if labels else 'none'}. Try: 'What components are present?', 'What is C1?', or 'Explain what evidence is needed to understand this circuit'.")

def reasoning_agent(question, data):
    labels, lines=_labels(data); notes=data.get("retrieved_knowledge") or []
    model_answer=_ollama(question, data)
    answer=model_answer or _fallback(question, data, labels, lines, notes)
    graph=data.get("connectivity") or {}; image=data.get("image") or {}
    return {"answer":answer,"evidence":{"component_reference_candidates":labels,"ocr_lines":lines[:35],
      "geometric_candidates":len(data.get("components") or []),"candidate_line_segments":int(graph.get("segment_count") or 0),
      "image_dimensions":{"width":image.get("width"),"height":image.get("height")}},
      "sources":[{"source":n.get("source"),"collection":n.get("collection"),"excerpt":n.get("excerpt","")[:450]} for n in notes[:5]],
      "answer_mode":"local_ollama" if model_answer else "grounded_local_fallback",
      "retrieval_collections":list(dict.fromkeys(n.get("collection","general") for n in notes)),
      "disclaimer":"Preliminary engineering assistance only. OCR labels and geometric line candidates are not verified symbols or electrical connectivity. Do not use for safety-critical decisions."}
