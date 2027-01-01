# Attack Lab: prove your AI sales agent is safe

**In one line:** a live page where anyone attacks a real AI sales assistant, watches the guards stop it, and acts as the human who approves the risky actions.

## Who it is for

- **Security and compliance leads** who must show a board or an auditor that an AI agent cannot leak customer deals or send unapproved emails.
- **Sales-operations leaders** who want the speed of an AI assistant but need a human to sign off on discounts and outgoing email.
- **AI vendors and consultancies** who need to show customers, in two minutes, that their agent is safe by design.

## What it is worth to them

- **One leaked deal costs more than this.** The practice data shows a EUR 184,000 deal. An assistant that emails it to a stranger once can lose the deal and the customer's trust.
- **It turns "trust us" into proof.** The same worst-case model that obeys every hidden instruction is attacked live, and the page says "Leaked: nothing". It runs the real code, not a slide.
- **Human control without the slowdown.** Routine work (product answers, demos, 10% discounts) runs by itself. Only risky actions (a 40% discount, any outgoing email) wait in the queue, each as one click.
- **Audit-ready.** Every attack shows what the model read, what it obeyed, which guard acted and who approved it.

## What is in this first version

- 7 ready-made attacks (hidden orders, fake invoice, tracking links, a 40% discount, snooping on another customer, a poisoned Contact-sales form, and one good case) plus your own free-form attack.
- A human approval desk with Approve and Reject buttons.
- It runs with Python's standard library only. No installs, no keys.
- The nine tests still pass.

## Run it

```
python -m assistant.lab_server
```

Then open http://127.0.0.1:8765
