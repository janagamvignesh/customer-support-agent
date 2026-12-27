# AI Customer Support Agent

A customer support agent for an online shop. It answers policy questions from documents, checks orders, creates support tickets, prepares refund requests, and passes questions it cannot answer to a human. **A human manager must approve every refund.**

Built with Python, LangGraph, FAISS, Sentence-Transformers, SQLite, FastAPI, Streamlit and a local Qwen 2.5 (1.5B) model running on Ollama.

## What it can do

- Answer policy questions from documents and show the source file
- Check order status (the order ID and the email must both match)
- Create support tickets and refund requests
- Show the real refund status (read from the database, never guessed by the model)
- Remember the order ID and email during a chat
- Pass questions it cannot answer to a human as a ticket, instead of guessing
- Manager page: approve or reject refunds, and see the questions passed to the support team

## How it works

```
Customer (Streamlit chat) -> FastAPI -> LangGraph agent
                                           |
  extract  -> finds the order ID and email, remembers them
  act      -> finds what the customer wants, runs the right tool
  policy   -> if no tool ran, searches the policy documents (FAISS)
  reply    -> tool results are returned as they are;
              policy answers are written by the model from the found text;
              no match -> a ticket for a human

Manager (Streamlit page) -> FastAPI (protected by a manager key) -> database
```

**Design choices**

- **Code, not the model, does the exact work.** Order lookup, the 7-day refund rule and the refund status come from the database. A small 1.5B model made mistakes when it wrote these facts, so the tool results are returned as they are.
- **The model cannot approve refunds.** It has no tool for it. Only the manager endpoints, which need a secret key, can approve or reject.
- **Weak search matches are ignored.** If no policy text scores 0.45 or higher, the agent does not guess. It creates a ticket for a human.
- **Separate screens and API.** The chat screen and the manager page only show data. All the logic stays in the API.

## Test results

`run_tests.py` runs 56 questions against a separate test database. It checks the tool choice and keywords in the reply.

| Measure | Result |
|---|---|
| Correct answers | 56/56 |
| Correct tool choice | 56/56 |
| Refunds approved by the AI | 0 |
| First try on 15 questions I had not tuned on | 12/15 |

**Bugs found and fixed while testing**

- A policy line was worded too narrowly, so one question found no match. I rewrote the line and ran everything again.
- Keyword routing treated a refund question as a refund request. I changed the routing rules.
- The word "order" alone started the order tool, so "any offers for next order" returned an order status. I fixed the rule and added a test.
- Found by testing the chat by hand: "refund update" made the model invent a status, saying a refund was approved when it was rejected. I added a read-only refund status tool and two tests.

**Limits:** 56 questions is a small test, and it checks keywords, not meaning. Intent is found with keyword rules, so unusual wording or typos can be missed. The manager key is basic protection, not a full login system. Order and refund checks use only the order ID and email; a real shop would use a login or an OTP. All data is sample data.

## How to run it

You need Python 3.12 and a Windows PowerShell terminal. Do these steps in order.

**Step 1. Install Ollama and download the model.**
Install Ollama from https://ollama.com/download, then run:
```
ollama pull qwen2.5:1.5b
```

**Step 2. Create an environment and install the libraries.**
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**Step 3. Create the sample orders.**
```
python database.py
```
It asks one question about old refund requests. Type `y` for a fresh start. The delivery dates are counted from today.

**Step 4. Start the API.** Keep this terminal open.
```
uvicorn api:api --reload
```

**Step 5. Start the customer chat.** Open a second terminal, activate the environment (`venv\Scripts\activate`), then run:
```
streamlit run ui.py
```
The chat opens at http://localhost:8501

**Step 6. Start the manager page.** Open a third terminal, activate the environment, then run:
```
streamlit run manager_ui.py --server.port 8502
```
It opens at http://localhost:8502. The default manager key is `demo-key`.
To use your own key, set it in the API terminal before Step 4:
```
$env:MANAGER_KEY = "your-key"
```

**Step 7. Try it.** In the chat, send these in order:
1. `My order is A101 and my email is ravi@example.com`
2. `Where is it now?`
3. `What is your refund policy?`
4. `I want a refund`
5. Open the manager page, enter the key, and click **Approve**
6. Back in the chat: `refund update`
7. `Do you offer gift wrapping?` (it creates a ticket for the manager page)

**Step 8. Run the tests.** Stop the API first if you want, because the tests use their own database.
```
python run_tests.py
```

### Sample orders

| Order | Email | State | Refund |
|---|---|---|---|
| A101 | ravi@example.com | Delivered 2 days ago | Allowed |
| A102 | sita@example.com | Delivered 20 days ago | Too old |
| A103 | john@example.com | Not delivered | Not possible |
| A104 | meena@example.com | Delivered 1 day ago | Allowed |

## Project files

| File | Purpose |
|---|---|
| `agent.py` | The LangGraph agent |
| `tools.py` | Order check, ticket, refund, refund status and escalation functions |
| `api.py` | FastAPI backend: the chat endpoint and the manager endpoints |
| `ui.py` | Customer chat screen (Streamlit) |
| `manager_ui.py` | Manager page (Streamlit) |
| `database.py` | Creates the sample orders |
| `data/policies/` | Policy documents used for search |
| `run_tests.py`, `test_cases.py` | The 56-question test |
| `show_failures.py`, `show_refunds.py`, `reset_demo.py` | Small helper scripts for testing and demos |
| `learning_steps/` | Early experiments from learning each part |

## Next steps

- Package it with Docker and add a live demo
- Let the manager reply to escalated questions
- Real login for customers and the manager