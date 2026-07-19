"""One-off script that generated calls_acme_sample.json. Not needed at runtime —
kept here so you can see how to shape your own generator or regenerate the demo set."""
import json
import random

random.seed(7)

INTENTS = {
    "billing": {
        "name": "Billing",
        "subs": {
            "duplicate_charge": [
                ("I was charged twice for my subscription this month.",
                 "I see the duplicate charge, I'll refund the extra one now, 3 to 5 business days."),
                ("There's an extra charge on my card I don't recognize from you guys.",
                 "Let me look into that — yes, that's a duplicate, I'm refunding it now."),
            ],
            "update_payment_method": [
                ("How do I update my card on file?",
                 "You can do that in Settings > Billing, or I can walk you through it now."),
                ("My card expired and I think my payment failed.",
                 "Let's update it now, can you read me the new card number when ready."),
            ],
            "invoice_request": [
                ("Can you send me an invoice for last month?",
                 "Sure, I'll email that to the address on file within the hour."),
            ],
        },
    },
    "account": {
        "name": "Account",
        "subs": {
            "password_reset": [
                ("I can't log in, I think I forgot my password.",
                 "I'll send a reset link to your email on file, it expires in 30 minutes."),
                ("It says my account is locked after too many attempts.",
                 "I can unlock it now, then send you a password reset link."),
            ],
            "update_contact_info": [
                ("I need to update my email address on the account.",
                 "Sure, what would you like it changed to, and I'll send a verification link."),
            ],
        },
    },
    "technical": {
        "name": "Technical Support",
        "subs": {
            "app_crash": [
                ("The app keeps crashing every time I open it.",
                 "Let me have you try clearing the cache first, and if that doesn't work I'll escalate it."),
            ],
            "sync_issue": [
                ("My data isn't syncing across my devices.",
                 "Give me a moment while I check the sync service status for your account."),
            ],
        },
    },
    "cancellation": {
        "name": "Cancellation",
        "subs": {
            "cancel_subscription": [
                ("I want to cancel my subscription.",
                 "I'm sorry to hear that, can I ask what's driving the cancellation before I process it?"),
            ],
            "retention_offer": [
                ("I'm thinking about canceling, it feels expensive lately.",
                 "I can offer you 20% off for the next 3 months if that helps you stay."),
            ],
        },
    },
    "shipping": {
        "name": "Shipping",
        "subs": {
            "delayed_order": [
                ("My order was supposed to arrive last week and it's still not here.",
                 "Let me pull up the tracking, one moment... it looks stuck at the regional facility, I'll file a trace."),
            ],
            "wrong_item": [
                ("I received the wrong item in my order.",
                 "I apologize for that, I'll send the correct item overnight and you can keep or return the other."),
            ],
        },
    },
}

NAMES = ["Jane Doe", "Mark Ellis", "Priya Nair", "Tom Baker", "Alicia Reyes", "Sam Cho", "Lena Fischer"]

OPENERS = [
    "Thanks for calling Acme support, can I get your name and date of birth to verify your account?",
]

def verify_turns():
    name = random.choice(NAMES)
    dob = f"{random.randint(1,12):02d}/{random.randint(1,28):02d}/19{random.randint(60,99)}"
    acct = "".join(str(random.randint(0,9)) for _ in range(10))
    return [
        {"speaker": "Agent", "text": OPENERS[0]},
        {"speaker": "Customer", "text": f"Sure, it's {name}, DOB {dob}."},
        {"speaker": "Agent", "text": f"Great, and can you confirm the account number ending in the card you use?"},
        {"speaker": "Customer", "text": f"It's {acct}."},
        {"speaker": "Agent", "text": "Perfect, you're verified. How can I help today?"},
    ]

CLOSERS = [
    [{"speaker": "Agent", "text": "Is there anything else I can help with?"},
     {"speaker": "Customer", "text": "No, that's it, thank you."},
     {"speaker": "Agent", "text": "Great, have a good day, goodbye."}],
    [{"speaker": "Agent", "text": "Anything else today?"},
     {"speaker": "Customer", "text": "Nope, that covers it, thanks!"},
     {"speaker": "Agent", "text": "Thanks for calling, take care."}],
]

SECOND_TOPIC_LEADIN = [
    "While I have you, one more thing —",
    "Actually, one more question —",
    "Oh, also, before you go —",
]

def build_topic_turns(top_key, sub_key, leadin=None):
    cust, agent = random.choice(INTENTS[top_key]["subs"][sub_key])
    if leadin:
        cust = f"{leadin} {cust[0].lower()}{cust[1:]}"
    turns = [
        {"speaker": "Customer", "text": cust},
        {"speaker": "Agent", "text": "Let me pull that up, give me a moment."},
        {"speaker": "Agent", "text": agent},
    ]
    return turns

def gen_call(call_id, date, time, customer_id, labeled=True):
    topics = list(INTENTS.items())
    top_key = random.choice(list(INTENTS.keys()))
    sub_key = random.choice(list(INTENTS[top_key]["subs"].keys()))

    turns = verify_turns()
    turns += build_topic_turns(top_key, sub_key)
    intents = [{"path": f"{top_key}.{sub_key}"}]

    # ~35% of calls raise a second, sometimes unrelated topic
    if random.random() < 0.35:
        top2 = random.choice(list(INTENTS.keys()))
        sub2 = random.choice(list(INTENTS[top2]["subs"].keys()))
        if (top2, sub2) != (top_key, sub_key):
            turns += build_topic_turns(top2, sub2, leadin=random.choice(SECOND_TOPIC_LEADIN))
            intents.append({"path": f"{top2}.{sub2}"})

    turns += random.choice(CLOSERS)
    duration = 60 * len(turns) // 2 + random.randint(20, 180)

    call = {
        "call_id": call_id,
        "customer_id": customer_id,
        "date": date,
        "time": time,
        "duration_seconds": duration,
        "turns": turns,
    }
    if labeled:
        call["intents"] = intents
    return call


def main():
    import datetime
    today = datetime.date.today()
    start = today - datetime.timedelta(days=90)

    def random_date_in_range():
        span = (today - start).days
        d = start + datetime.timedelta(days=random.randint(0, span))
        return d.isoformat()

    for customer_id, filename, n_calls in [
        ("acme", "calls_acme_sample.json", 60),
        ("globex", "calls_globex_sample.json", 40),
    ]:
        calls = []
        for i in range(1, n_calls + 1):
            call_id = f"{customer_id.upper()[:3]}-{10000+i}"
            date = random_date_in_range()
            time = f"{random.randint(8,17):02d}:{random.randint(0,59):02d}"
            labeled = random.random() < 0.85  # 15% unlabeled to exercise the clustering fallback
            calls.append(gen_call(call_id, date, time, customer_id, labeled=labeled))
        calls.sort(key=lambda c: c["date"])
        with open(filename, "w") as f:
            json.dump(calls, f, indent=2)
        print(f"wrote {len(calls)} calls to {filename} "
              f"(date range {start.isoformat()} to {today.isoformat()})")


if __name__ == "__main__":
    main()
