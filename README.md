# AI Customer Support Agent

A customer support agent for an online shop. It answers policy questions from documents, checks orders, creates support tickets, and prepares refund requests. **A human manager must approve every refund.**

Built with Python, LangGraph, FAISS, Sentence-Transformers, SQLite and a local Qwen 2.5 (1.5B) model running on Ollama.

## What it can do

- Answer policy questions from documents and show the source file
- Check order status (order ID and email must both match)
- Create support tickets
- Create refund requests that wait for manager approval
- Remember the order ID and email during a chat
- Say "I do not have information" instead of guessing

## How it works

```
Customer message
      |
  extract   -> finds order ID and email, remembers them
      |
  act       -> finds what the customer wants, runs the right tool
      |
  policy    -> if no tool ran, searches the policy documents (FAISS)
      |
  reply     -> tool results are returned as they are;
               policy answers are written by the model from the found text
```

**Design choices**

- **Code, not the model, does the exact work.** The order lookup, the 7-day refund rule and the approval status are checked in code. A small 1.5B model made mistakes when it wrote these facts, so the tool results are returned as they are.
- **The model cannot approve refunds.** It has no tool for it. Only `manager.py` can set a refund to approved.
- **Weak search matches are ignored.** If no policy text scores 0.45 or higher, the agent says it does not know. This stops made-up answers.

## Test results

`run_tests.py` runs 52 questions against a separate test database. It checks the tool choice and keywords in the reply.

| Measure | Result |
|---|---|
| Correct answers | 52/52 |
| Correct tool choice | 52/52 |
| Refunds approved by the AI | 0 |
| First try on 15 new questions I had not tuned on | 12/15 |

The 3 early failures had 3 different causes: a policy line that was worded too narrowly, keyword routing that treated a refund question as a refund request, and a test that was too strict. All three were fixed and the full suite was run again.

**Limits:** 52 questions is a small test, and it checks keywords, not meaning. Intent is found with keyword rules, so unusual wording can be missed. Order and refund checks use the order ID and email only, which is basic; a real shop would use login or OTP. All data is sample data.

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
3. Create the sample database:
   ```
   python database.py
   ```
4. Start the agent:
   ```
   python agent.py
   ```
   Example: `My order is A101 and my email is ravi@example.com`, then `Where is it now?`
5. Approve or reject pending refunds:
   ```
   python manager.py
   ```
6. Run the tests:
   ```
   python run_tests.py
   ```

Sample orders in `database.py` use fixed dates, so refunds on them will be refused as "more than 7 days" after a week. The tests use their own database with dates relative to today.

## Project files

| File | Purpose |
|---|---|
| `agent.py` | The LangGraph agent |
| `tools.py` | Order check, ticket and refund functions |
| `manager.py` | Manager approval for refunds |
| `data/policies/` | Policy documents used for search |
| `run_tests.py`, `test_cases.py` | The 52-question test |
| `show_failures.py` | Shows only the failed test cases |
| `learning_steps/` | Early experiments from learning each part |

## Next steps

- FastAPI backend and a Streamlit chat screen
- Escalate unanswered questions to a human ticket
- Docker and a live demo