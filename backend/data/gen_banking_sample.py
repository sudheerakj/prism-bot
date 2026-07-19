"""One-off script that generated calls_meridian_bank.json. Not needed at runtime — kept here
so you can see how to shape your own generator or regenerate the demo set. Dates are computed
relative to today, always landing in the last 3 months (matches the Setup screen's default
window), and every duration/quality value is fabricated for the demo, not real."""
import json
import random
import datetime

random.seed(11)

INTENTS = {
    # ---------- Retail banking ----------
    "account": {
        "name": "Account",
        "subs": {
            "dispute_transaction": [
                ("There's a charge on my checking account I don't recognize, for $84.50 at a store I've never been to.",
                 "I've opened a dispute for that transaction, you'll see a provisional credit within 2 business days while we investigate."),
                ("I think someone used my debit card, there's a withdrawal I didn't make.",
                 "I'm filing a fraud claim on that now and getting a replacement card sent out to you."),
            ],
            "freeze_unfreeze_card": [
                ("Can you freeze my debit card, I think I lost it at the gym.",
                 "Done, your card is frozen as of right now. If you find it you can unfreeze it yourself in the app."),
            ],
            "balance_inquiry": [
                ("Can you tell me my current checking account balance?",
                 "Your available balance is $2,340.18 as of this morning."),
            ],
            "update_contact_info": [
                ("I need to update the phone number on my account, I got a new number.",
                 "Sure, I'll update that now, and I'm sending a verification code to confirm the change."),
            ],
        },
    },
    "transfers": {
        "name": "Transfers & Payments",
        "subs": {
            "wire_transfer_request": [
                ("I need to send a wire transfer to my daughter's account at another bank, it's $3,000.",
                 "I can set that up, wires sent before 3pm go out same-day, there's a $25 fee for outgoing domestic wires."),
            ],
            "failed_ach_transfer": [
                ("My transfer to my savings account never went through, it's been three days.",
                 "I see it failed due to a routing number mismatch, let's redo it now with the correct number."),
            ],
            "recurring_payment_setup": [
                ("I want to set up automatic payments for my mortgage from this account.",
                 "I can set that up now, what day of the month would you like the payment to go out."),
            ],
        },
    },
    "overdraft": {
        "name": "Overdraft",
        "subs": {
            "overdraft_fee_dispute": [
                ("I got hit with a $35 overdraft fee and I don't think I should have, my paycheck posted late.",
                 "I see what happened, I'm going to waive that fee this time as a courtesy."),
            ],
            "overdraft_protection_signup": [
                ("How do I set up overdraft protection so this doesn't happen again?",
                 "I can link your savings account as backup funding, that way it covers a shortfall instead of declining or charging a fee."),
            ],
        },
    },
    "deposits": {
        "name": "Deposits",
        "subs": {
            "mobile_deposit_issue": [
                ("I tried to deposit a check through the app and it says it failed, but the check is gone from my desk.",
                 "The deposit didn't process on our end, so the check should still be valid, let's try that again with a clearer photo."),
            ],
            "deposit_hold_inquiry": [
                ("Why is my deposit on hold, I need that money today.",
                 "Large or out-of-state checks get a standard hold, yours releases in 2 more business days per Reg CC."),
            ],
        },
    },
    "fraud": {
        "name": "Fraud & Security",
        "subs": {
            "suspicious_activity_report": [
                ("I'm getting texts about a login I didn't do, is my account okay?",
                 "Let's verify together — I don't see any unauthorized logins, but I'll add extra monitoring on the account just in case."),
            ],
            "card_compromised": [
                ("My card number got used at a gas station I've never been to.",
                 "I'm closing that card immediately and a new one will arrive in 5-7 business days, no charges will be your responsibility."),
            ],
        },
    },
    # ---------- Credit cards ----------
    "creditcard": {
        "name": "Credit Card",
        "subs": {
            "activate_card": [
                ("I got my new credit card in the mail, how do I activate it?",
                 "I can activate it right now over the phone, just confirm the last 4 digits and your zip code."),
            ],
            "lost_stolen_card": [
                ("I lost my credit card somewhere, I need it cancelled.",
                 "I'm cancelling that card now and a replacement will arrive in 5-7 business days, expedited shipping is available for a fee."),
            ],
            "credit_limit_increase": [
                ("Can I get a credit limit increase on my card?",
                 "I can request that for you, it may involve a credit check, you'll get a decision within 2 business days."),
            ],
            "dispute_charge": [
                ("There's a charge on my credit card from a hotel I cancelled a month ago.",
                 "I'm opening a dispute for that charge, you won't need to pay it while it's under review."),
            ],
            "late_fee_waiver": [
                ("I got charged a late fee but I paid a day after my statement, can that be waived?",
                 "Since this is your first late payment in a while, I'm going to waive that fee as a one-time courtesy."),
            ],
            "rewards_redemption": [
                ("How do I redeem my credit card points for a statement credit?",
                 "You can do that right in the app under Rewards, or I can process a redemption for you right now."),
            ],
            "payment_due_date_change": [
                ("Can I change my credit card due date, it doesn't line up with my paycheck.",
                 "I can move that to the 15th of the month, that'll take effect starting next cycle."),
            ],
        },
    },
}

VERIFY_LEADIN = "Thanks for calling Meridian Bank, for your security can I get your full name and the last four of your Social Security number?"

NAMES = ["Robert Nguyen", "Sarah Kim", "David Ortiz", "Linda Park", "James Whitfield",
         "Maria Gonzalez", "Kevin O'Brien", "Angela Ferraro", "Thomas Reyes", "Priya Sharma"]

def verify_turns():
    name = random.choice(NAMES)
    ssn4 = f"{random.randint(1000,9999)}"
    dob = f"{random.randint(1,12):02d}/{random.randint(1,28):02d}/19{random.randint(55,99)}"
    acct = "".join(str(random.randint(0, 9)) for _ in range(10))
    return [
        {"speaker": "Agent", "text": VERIFY_LEADIN},
        {"speaker": "Customer", "text": f"It's {name}, last four are {ssn4}."},
        {"speaker": "Agent", "text": "And can you confirm your date of birth for me as well?"},
        {"speaker": "Customer", "text": f"{dob}."},
        {"speaker": "Agent", "text": f"Perfect, I have your account ending in {acct[-4:]} pulled up, you're verified. How can I help today?"},
    ]

CLOSERS = [
    [{"speaker": "Agent", "text": "Is there anything else I can help you with today?"},
     {"speaker": "Customer", "text": "No, that covers it, thank you."},
     {"speaker": "Agent", "text": "Thanks for banking with Meridian, have a great day."}],
    [{"speaker": "Agent", "text": "Anything else I can take care of?"},
     {"speaker": "Customer", "text": "Nope, that's everything, thanks."},
     {"speaker": "Agent", "text": "You're welcome, take care."}],
]

SECOND_TOPIC_LEADIN = [
    "While I have you, one more thing —",
    "Actually, one more question —",
    "Oh, before you go —",
]


def build_topic_turns(top_key, sub_key, leadin=None):
    cust, agent = random.choice(INTENTS[top_key]["subs"][sub_key])
    if leadin:
        cust = f"{leadin} {cust[0].lower()}{cust[1:]}"
    return [
        {"speaker": "Customer", "text": cust},
        {"speaker": "Agent", "text": "Let me pull that up, one moment please."},
        {"speaker": "Agent", "text": agent},
    ]


# ---------- Quality (simulates QM-system output riding along on the call) ----------

AUTO_FAIL_REASONS = [
    "Skipped identity verification before discussing account details",
    "Disclosed balance information before full verification was complete",
    "Missed required Reg E dispute-rights disclosure",
    "Missed required Reg Z billing-error disclosure",
]

FLAG_POOL = ["long_hold_time", "rushed_close", "missed_upsell_opportunity", "tone_flat", "talked_over_customer"]


def gen_quality(call_date: str):
    if random.random() > 0.65:  # ~65% of calls get evaluated, like a real QM sampling rate
        return None

    compliance = round(random.triangular(55, 100, 96), 1)
    resolution = round(random.triangular(60, 100, 94), 1)
    soft_skills = round(random.triangular(60, 100, 92), 1)
    overall = round(compliance * 0.3 + resolution * 0.4 + soft_skills * 0.3, 1)

    auto_fail = random.random() < 0.04  # rare, hard compliance miss
    auto_fail_reason = random.choice(AUTO_FAIL_REASONS) if auto_fail else None
    if auto_fail:
        compliance = min(compliance, round(random.uniform(30, 55), 1))
        overall = min(overall, round(random.uniform(35, 65), 1))

    pass_fail = "fail" if (auto_fail or overall < 80) else "pass"

    flags = random.sample(FLAG_POOL, k=random.choice([0, 0, 0, 0, 1, 1, 2]))

    evaluation_type = "auto" if random.random() < 0.7 else "manual"
    evaluator = "QM-AutoEval-3" if evaluation_type == "auto" else random.choice(
        ["J. Alvarez", "M. Chen", "T. Brooks", "S. Whitfield"]
    )
    eval_date = (datetime.date.fromisoformat(call_date) + datetime.timedelta(days=random.randint(0, 3))).isoformat()

    return {
        "overall_score": overall,
        "pass_fail": pass_fail,
        "auto_fail": auto_fail,
        "auto_fail_reason": auto_fail_reason,
        "categories": {
            "compliance": {"score": compliance, "weight": 0.3},
            "resolution": {"score": resolution, "weight": 0.4},
            "soft_skills": {"score": soft_skills, "weight": 0.3},
        },
        "flags": flags,
        "evaluation_type": evaluation_type,
        "evaluator": evaluator,
        "evaluated_at": eval_date,
    }


def gen_call(call_id, date, time, customer_id, labeled=True):
    top_key = random.choice(list(INTENTS.keys()))
    sub_key = random.choice(list(INTENTS[top_key]["subs"].keys()))

    turns = verify_turns()
    turns += build_topic_turns(top_key, sub_key)
    intents = [{"path": f"{top_key}.{sub_key}"}]

    if random.random() < 0.3:
        top2 = random.choice(list(INTENTS.keys()))
        sub2 = random.choice(list(INTENTS[top2]["subs"].keys()))
        if (top2, sub2) != (top_key, sub_key):
            turns += build_topic_turns(top2, sub2, leadin=random.choice(SECOND_TOPIC_LEADIN))
            intents.append({"path": f"{top2}.{sub2}"})

    turns += random.choice(CLOSERS)
    duration = 55 * len(turns) // 2 + random.randint(30, 200)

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

    quality = gen_quality(date)
    if quality:
        call["quality"] = quality

    return call


def main():
    today = datetime.date.today()
    start = today - datetime.timedelta(days=90)

    def random_date():
        span = (today - start).days
        return (start + datetime.timedelta(days=random.randint(0, span))).isoformat()

    n_calls = 400
    calls = []
    for i in range(1, n_calls + 1):
        call_id = f"MB-{20000 + i}"
        date = random_date()
        time = f"{random.randint(7, 19):02d}:{random.randint(0, 59):02d}"
        labeled = random.random() < 0.85  # 15% unlabeled to exercise the LLM/clustering fallback
        calls.append(gen_call(call_id, date, time, "meridian", labeled=labeled))

    calls.sort(key=lambda c: c["date"])
    with open("calls_meridian_bank.json", "w") as f:
        json.dump(calls, f, indent=2)

    evaluated = sum(1 for c in calls if "quality" in c)
    print(f"wrote {len(calls)} calls (date range {start.isoformat()} to {today.isoformat()})")
    print(f"  {evaluated} have quality scores ({100*evaluated//len(calls)}%)")
    print(f"  {sum(1 for c in calls if 'intents' in c)} pre-labeled, "
          f"{sum(1 for c in calls if 'intents' not in c)} unlabeled")


if __name__ == "__main__":
    main()
