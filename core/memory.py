def build_memory(history):

    memory = ""

    for q, a in history[-3:]:
        memory += f"User: {q}\nAssistant: {a}\n"

    return memory