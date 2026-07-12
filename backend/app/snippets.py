from .pii import mask_text, mask_turns


def format_duration(seconds: int) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m}m{s:02d}s" if m else f"{s}s"


def make_snippet(call: dict) -> dict:
    """Pick the most substantive Customer turn + the Agent turn that follows it as the excerpt pair."""
    turns = call["turns"]
    customer_excerpt, agent_excerpt = "", ""
    best_len = -1
    for i, t in enumerate(turns):
        if t["speaker"] == "Customer" and len(t["text"]) > best_len:
            # skip pure identity-verification turns (very short, near the start)
            if i < 2 and len(t["text"]) < 40:
                continue
            # collect all agent turns before the next customer turn, take the longest
            # (skips short filler like "let me pull that up, one moment" in favor of the actual resolution)
            agent_block = []
            for x in turns[i + 1:]:
                if x["speaker"] == "Customer":
                    break
                agent_block.append(x["text"])
            nxt = max(agent_block, key=len) if agent_block else ""
            best_len = len(t["text"])
            customer_excerpt, agent_excerpt = t["text"], nxt

    return {
        "id": call["call_id"],
        "date": call["date"],
        "time": call["time"],
        "duration": format_duration(call["duration_seconds"]),
        "customer": mask_text(customer_excerpt),
        "agent": mask_text(agent_excerpt),
    }


def make_full_transcript(call: dict) -> dict:
    return {
        "callId": call["call_id"],
        "date": call["date"],
        "time": call["time"],
        "duration": format_duration(call["duration_seconds"]),
        "turns": mask_turns(call["turns"]),
    }
