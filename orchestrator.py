from .agents.vision import vision_agent
from .agents.detection import detection_agent
from .agents.ocr import ocr_agent
from .agents.connectivity import connectivity_agent
from .agents.rag import rag_agent
from .agents.reasoning import reasoning_agent

def analyse_diagram(image_path):
    vision=vision_agent(image_path)
    detections=detection_agent(image_path)
    text=ocr_agent(image_path)
    graph=connectivity_agent(image_path, detections)
    retrieval_query=" ".join(text or []) + " schematic components symbols wires connections"
    knowledge=rag_agent(retrieval_query)
    return {"image":vision,"components":detections,"ocr_text":text,"connectivity":graph,
      "retrieved_knowledge":knowledge,"agent_trace":["Vision Agent","Geometric Detection Agent","OCR Agent",
      "Connectivity Candidate Agent","Multi-Collection RAG Agent"]}

def answer_question(question, analysis):
    combined=dict(analysis)
    fresh=rag_agent(question, top_k=6)
    existing=analysis.get("retrieved_knowledge") or []
    combined["retrieved_knowledge"]=fresh+[x for x in existing if x not in fresh]
    return reasoning_agent(question, combined)
