import json


def inspect_data(file_path):
    with open(file_path) as f:
        data = json.load(f)

    print(f"Total pairs: {len(data['conversations'])}")
    print("\nSample pairs:")
    for i, pair in enumerate(data["conversations"][:5]):
        print(f"{i+1}. English: {pair['english']}")
        print(f"   Shina: {pair['shina']}\n")


if __name__ == "__main__":
    inspect_data("prepared_data.json")
