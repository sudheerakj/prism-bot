"""
FAQ generation, grounded in evidencing calls. Uses Claude (Anthropic API) when
ANTHROPIC_API_KEY is set — see config.py — falling back to an offline extractive/templated
generator when it isn't set, or if the API call fails for any reason.
"""
from . import config, llm
from .snippets import make_snippet

FAQ_SYSTEM_PROMPT = (
    "You are drafting an FAQ / knowledge-base entry for a contact-center operations team, grounded "
    "strictly in the evidencing call excerpts provided. Write two things: internal agent-facing guidance "
    "(policy/process detail, can be a short paragraph or a bulleted list of steps — use whichever fits) "
    "and a customer-facing / IVA-ready answer (plain, direct, safe to read aloud or show a customer). "
    "Do not force every answer into a bulleted list — many good answers are 1-3 sentences of prose. "
    "Do not invent policy details that aren't supported by the excerpts; if the excerpts don't fully "
    "resolve the question, say the review team should confirm the exact policy. "
    "Respond with ONLY JSON, no prose, no markdown fences: "
    '{"question": "...", "internal_html": "<p>...</p>", "customer_html": "<p>...</p>"}. '
    "HTML may use <p>, <strong>, <ul>/<ol>/<li> only."
)


def llm_generate_faq(intent: dict, snippets: list[dict]) -> dict:
    excerpts = "\n\n".join(
        f"Call {s['id']} ({s['date']}):\nCustomer: {s['customer']}\nAgent: {s['agent']}" for s in snippets
    )
    user = (
        f"Intent: {intent['name']} ({intent['calls']} calls, {intent['pct']}% of analyzed volume this window)\n\n"
        f"Evidencing call excerpts:\n\n{excerpts}"
    )
    return llm.call_json(FAQ_SYSTEM_PROMPT, user, max_tokens=1200)


def generate_faq(intent: dict, calls_by_id: dict, faq_id: str) -> dict:
    evidencing = [calls_by_id[cid] for cid in intent["call_ids"][:5] if cid in calls_by_id]
    snippets = [make_snippet(c) for c in evidencing]

    if config.LLM_ENABLED:
        try:
            drafted = llm_generate_faq(intent, snippets)
            sources = [
                {"intentId": intent["id"].split(".")[0], "subId": intent["id"], "snippetId": s["id"]}
                for s in snippets
            ]
            return {
                "id": faq_id,
                "intentId": intent["id"],
                "question": drafted["question"],
                "internal": drafted["internal_html"],
                "customer": drafted["customer_html"],
                "status": "draft",
                "savedAt": None,
                "sources": sources,
            }
        except (llm.LLMError, KeyError) as e:
            print(f"[faq_gen] LLM generation failed for {intent['id']}, falling back to extractive: {e}")

    question = f"What do customers usually need help with regarding {intent['name']}?"
    if intent["sub"]:
        top_sub = intent["sub"][0]
        question = f"How do we handle \"{top_sub['name']}\" ({intent['name']})?"

    customer_asks = [s["customer"] for s in snippets if s["customer"]]
    agent_answers = list(dict.fromkeys(s["agent"] for s in snippets if s["agent"]))  # dedupe, keep order

    if len(agent_answers) >= 2:
        internal = (
            f"<p><strong>Context:</strong> this comes up in {intent['calls']} calls "
            f"({intent['pct']}% of analyzed volume) in this window.</p>"
            f"<ul>" + "".join(f"<li>{a}</li>" for a in agent_answers[:4]) + "</ul>"
        )
    else:
        internal = (
            f"<p>{agent_answers[0] if agent_answers else 'Review the linked calls to confirm the current resolution steps.'}</p>"
        )

    customer_copy = (
        f"<p>{agent_answers[0]}</p>" if agent_answers
        else "<p>Draft pending — no clear agent resolution found in the evidencing calls, review sources below.</p>"
    )

    sources = [
        {"intentId": intent["id"].split(".")[0], "subId": intent["id"], "snippetId": s["id"]}
        for s in snippets
    ]

    return {
        "id": faq_id,
        "intentId": intent["id"],
        "question": question,
        "internal": internal,
        "customer": customer_copy,
        "status": "draft",
        "savedAt": None,
        "sources": sources,
    }
