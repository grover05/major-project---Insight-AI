"""Step 1b - run once after steps 01-03 (and again whenever the data or results change).

    python 04_build_chat_facts.py
"""
from data_loader import load_data
from chat.facts import build_facts, save_facts

if __name__ == "__main__":
    orders, items = load_data()
    facts = build_facts(orders, items)
    path = save_facts(facts)
    print(f"{len(facts) - 1} facts saved to {path}")
