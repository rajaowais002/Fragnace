import json
import re


def clean_text(text):
    """More careful text cleaning preserving Shina characters"""
    text = text.strip()
    text = re.sub(r"\s+", " ", text)  # Remove extra whitespace
    return text


with open("augmented_data.json") as f:
    data = json.load(f)

# Clean and validate all entries
clean_data = []
for conv in data["conversation"]:
    clean_conv = {
        "question": clean_text(conv["question"]),
        "answer": clean_text(conv["answer"]),
        "answer2": clean_text(conv.get("answer2", "")),
        "question2": clean_text(conv.get("question2", "")),
    }

    # Only keep valid entries
    if (
        clean_conv["question"]
        and clean_conv["answer"]
        and not any(c.isdigit() for c in clean_conv["answer"])
    ):
        clean_data.append(clean_conv)

# Save cleaned data
with open("cleaned_data.json", "w") as f:
    json.dump({"conversation": clean_data}, f, indent=2, ensure_ascii=False)

print(
    f"Cleaned data saved. Original: {len(data['conversation'])} | Cleaned: {len(clean_data)}"
)
