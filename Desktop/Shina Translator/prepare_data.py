import json


def prepare_dataset(input_file, output_file):
    with open(input_file) as f:
        data = json.load(f)

    conversations = []
    for conv in data["conversation"]:
        # Create question-answer pairs
        conversations.append(
            {"english": conv["question"].strip(), "shina": conv["answer"].strip()}
        )
        # Add secondary question-answer pair if exists
        if "question2" in conv:
            conversations.append(
                {"english": conv["question2"].strip(), "shina": conv["answer2"].strip()}
            )

    # Save prepared data
    with open(output_file, "w") as f:
        json.dump({"conversations": conversations}, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    prepare_dataset("augmented_data.json", "prepared_data.json")
