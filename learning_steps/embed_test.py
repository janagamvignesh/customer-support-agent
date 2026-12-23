from sentence_transformers import SentenceTransformer, util

model = SentenceTransformer("all-MiniLM-L6-v2")

question = "Can I get my money back?"
texts = ["Refunds are allowed within 7 days.", "We ship orders in 2 days."]

scores = util.cos_sim(model.encode(question), model.encode(texts))
print(scores)