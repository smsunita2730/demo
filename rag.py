from pathlib import Path
import re
KB = Path(__file__).resolve().parents[2] / "knowledge"
COLLECTIONS = ("components", "circuits", "troubleshooting", "general")
TOKEN_RE = re.compile(r"[a-z0-9]+", re.I)

def _chunks(text, size=900, overlap=120):
    text = re.sub(r"\s+", " ", text).strip()
    if not text: return []
    chunks=[]; start=0
    while start < len(text):
        end=min(len(text), start+size); chunks.append(text[start:end])
        if end == len(text): break
        start=max(start+1, end-overlap)
    return chunks

def _route(query):
    q=query.lower(); routes=[]
    if any(k in q for k in ("resistor","capacitor","battery","op amp","operational amplifier","led","diode","transistor","component","symbol","r1","r2","c1","u1")): routes.append("components")
    if any(k in q for k in ("circuit","working","operation","feedback","oscillat","voltage","current","explain","output")): routes.append("circuits")
    if any(k in q for k in ("fault","problem","not working","troubleshoot","broken","disconnected","failure")): routes.append("troubleshooting")
    routes.append("general")
    return list(dict.fromkeys(routes))

def rag_agent(query, top_k=6):
    terms={t for t in TOKEN_RE.findall((query or "").lower()) if len(t)>2}
    if not terms or not KB.exists(): return []
    candidates=[]
    for collection in _route(query):
        folder=KB/collection
        paths=list(folder.glob("*.txt")) if folder.exists() else []
        if collection=="general": paths += list(KB.glob("*.txt"))
        for path in paths:
            try: content=path.read_text(encoding="utf-8", errors="ignore")
            except OSError: continue
            for idx, chunk in enumerate(_chunks(content)):
                low=chunk.lower(); hits=sum(1 for term in terms if term in low)
                if hits: candidates.append({"collection":collection,"source":path.name,"chunk":idx,"score":hits,"excerpt":chunk[:1200]})
    candidates.sort(key=lambda x:(x["score"], x["collection"]!="general"), reverse=True)
    out=[]; seen=set()
    for item in candidates:
        key=(item["source"],item["chunk"])
        if key in seen: continue
        seen.add(key); out.append(item)
        if len(out)>=top_k: break
    return out
