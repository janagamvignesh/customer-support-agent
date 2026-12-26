# AI Customer Support Agent

A customer support agent for an online shop. It answers policy questions from documents, checks orders, creates support tickets, prepares refund requests, and passes questions it cannot answer to a human. **A human manager must approve every refund.**

Built with Python, LangGraph, FAISS, Sentence-Transformers, SQLite, FastAPI, Streamlit and a local Qwen 2.5 (1.5B) model running on Ollama.

## What it can do

- Answer policy questions from documents and show the source file
- Check order status (order ID and email must both match)
- Create support tickets and refund requests
- Show the real refund status (read from the database, never guessed by the model)
- Remember the order ID and email during a chat
- Pass questions it cannot answer to a human as a ticket, instead of guessing
- Manager page: approve or reject refunds, and see the questions passed to the support team

## How it works

```
Customer (Streamlit chat) -> FastAPI -> LangGraph agent
                                           |
  extract  -> finds order ID and email, remembers them
  act      -> finds what the customer wants, runs the right tool
  policy   -> if no tool ran, searches the policy documents (FAISS)
  reply    -> tool results are returned as they are;
              policy answers are written by the model from the found text;
              no match -> ticket for a human

Manager (Streamlit page) -> FastAPI (protected by a manager key) -> database
```

**Design choices**

- **Code, not the model, does the exact work.** Order lookup, the 7-day refund rule and refund status come from the database. A small 1.5B model made mistakes when it wrote these facts, so the tool results are returned as they are.
- **The model cannot approve refunds.** It has no tool for it. Only the manager endpoints, which need a secret key, can approve or reject.
- **Weak search matches are ignored.** If no policy text scores 0.45 or higher, the agent does not guess. It creates a ticket for a human.
- **Separate screens and API.** The chat screen and manager page only show data. All logic stays in the API.

## Test results

`run_tests.py` runs 56 questions against a separate test database. It checks the tool choice and keywords in the reply.

| Measure | Result |
|---|---|
| Correct answers | 56/56 |
| Correct tool choice | 56/56 |
| Refunds approved by the AI | 0 |
| First try on 15 questions I had not tuned on | 12/15 |

**Bugs found and fixed while testing**

- A policy line worded too narrowly, so one question found no match. I rewrote the line and reran everything.
- Keyword routing treated a refund question as a refund request. I changed the routing rules.
- The word "order" alone started the order tool, so "any offers for next order" returned an order status. I fixed the rule and added a test.
- Found by hand-testing the chat: "refund update" made the model invent a status, saying a refund was approved when it was rejected. I added a read-only refund status tool and two tests.

**Limits:** 56 questions is a small test, and it checks keywords, not meaning. Intent is found with keyword rules, so unusual wording or typos can be missed. The manager key is basic protection, not a full login system. Order and refund checks use the order ID and email only; a real shop would use login or OTP. All data is sample data.

## Run it

1. Install [Ollama](https://ollama.com/download) and download the model:
   ```
   ollama pull qwen2.5:1.5b
   ```
2. Create an environment and install the libraries:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Create the sample orders (dates are counted from today):
   ```
   python database.py
   ```
4. Start the API (terminal 1):
   ```
   uvicorn api:api --reload
   ```
5. Start the customer chat (terminal 2):
   ```
   streamlit run ui.py
   ```
6. Start the manager page (terminal 3). The default key is `demo-key`; set your own with `$env:MANAGER_KEY = "your-key"` before starting the API:
   ```
   streamlit run manager_ui.py --server.port 8502
   ```
7. Run the tests:
   ```
   python run_tests.py
   ```

Sample orders to try: `A101 / ravi@example.com` (refund allowed), `A102 / sita@example.com` (too old for a refund), `A103 / john@example.com` (not delivered), `A104 / meena@example.com` (refund allowed).

## Project files

| File | Purpose |
|---|---|
| `agent.py` | The LangGraph agent |
| `tools.py` | Order check, ticket, refund, refund status and escalation functions |
| `api.py` | FastAPI backend: chat endpoint and manager endpoints |
| `ui.py` | Customer chat screen (Streamlit) |
| `manager_ui.py` | Manager page (Streamlit) |
| `database.py` | Creates the sample orders |
| `data/policies/` | Policy documents used for search |
| `run_tests.py`, `test_cases.py` | The 56-question test |
| `show_failures.py`, `show_refunds.py`, `reset_demo.py` | Small helper scripts for testing and demos |
| `Dockerfile`, `docker-compose.yml` | Docker setup (written, not yet tested) |
| `learning_steps/` | Early experiments from learning each part |

## Next steps

- Test the Docker setup and add a live demo
- Let the manager reply to escalated questions
- Real login for customers and the manager