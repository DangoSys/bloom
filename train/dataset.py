"""Build the multiplication prompts and reference answers for the GRPO smoke test."""


def build_dataset():
    from datasets import Dataset

    examples = [(137, 29), (83, 76), (94, 37), (73, 68), (59, 87), (56, 93)]
    return Dataset.from_list(
        [
            {
                "prompt": [
                    {
                        "role": "user",
                        "content": f"What is {a} times {b}? Reply with only the integer.",
                    }
                ],
                "answer": a * b,
            }
            for a, b in examples
        ]
    )
