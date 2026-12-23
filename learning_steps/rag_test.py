from glob import glob
import faiss
from ollama import chat
from sentence_transformers import SentenceTransformer

chunks = []
for path in glob("data/policies/*.txt"):
    with open(path, encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if line and not line.endswith(":"):
                chunks.append((line, path))

model = SentenceTransformer("all-MiniLM-L6-v2")
vectors = model.encode([text for text, path in chunks], normalize_embeddings=True)
index = faiss.IndexFlatIP(vectors.shape[1])
index.add(vectors)

question = input("Customer: ")
query = model.encode([question], normalize_embeddings=True)
scores, ids = index.search(query, 3)

context = "\n".join(chunks[i][0] for i in ids[0])
sources = sorted({chunks[i][1] for i in ids[0]})

system_prompt = f"""You are a customer support agent for an online shop.
Answer in one or two short sentences, using only the policy text below.
If the answer is not there, say you do not know.

{context}"""
print("Context:\n" + context)

response = chat(
    model="qwen2.5:1.5b",
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
      
    ],
    options={"temperature": 0},
)

print("Agent:", response.message.content)
print("Searched in:", ", ".join(sources))