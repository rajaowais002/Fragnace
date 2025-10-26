import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.sequence import pad_sequences
import pickle


class ShinaTranslator:
    def __init__(
        self, model_path="best_shina_model.keras", tokenizer_path="shina_tokenizers.pkl"
    ):

        self.model = load_model(model_path)
        with open(tokenizer_path, "rb") as f:
            self.eng_tokenizer, self.shina_tokenizer = pickle.load(f)

        self.reverse_word_index = {
            v: k for k, v in self.shina_tokenizer.word_index.items()
        }
        self.start_token = self.shina_tokenizer.word_index["<start>"]
        self.end_token = self.shina_tokenizer.word_index["<end>"]

        print("\nTranslator initialized!")
        print("English vocab size:", len(self.eng_tokenizer.word_index))
        print("Shina vocab size:", len(self.shina_tokenizer.word_index))

    def translate(self, text, max_length=30):
        if not text.strip():
            return ""

        # Tokenize input
        seq = self.eng_tokenizer.texts_to_sequences([text.lower()])
        if not seq or not seq[0]:
            return "[UNKNOWN_INPUT]"

        # Pad input
        encoder_input = pad_sequences(seq, maxlen=50, padding="post")

        # Initialize decoder
        decoder_input = np.zeros((1, max_length))
        decoder_input[0, 0] = self.start_token

        # Generate output with temperature
        output = []
        for i in range(1, max_length):
            preds = self.model.predict([encoder_input, decoder_input], verbose=0)[
                0, i - 1
            ]

            # Apply temperature sampling
            temperature = 0.7
            preds = np.log(preds + 1e-10) / temperature
            exp_preds = np.exp(preds)
            preds = exp_preds / np.sum(exp_preds)
            pred_idx = np.random.choice(len(preds), p=preds)

            if pred_idx == self.end_token:
                break

            word = self.reverse_word_index.get(pred_idx, f"[{pred_idx}]")
            output.append(word)
            decoder_input[0, i] = pred_idx

        return " ".join(output)


if __name__ == "__main__":
    try:
        translator = ShinaTranslator()
        print("\nEnglish to Shina Translator (type 'quit' to exit)")

        while True:
            text = input("\nEnglish: ").strip()
            if text.lower() in ("quit", "exit"):
                break

            translation = translator.translate(text)
            print(f"Shina: {translation}")

    except Exception as e:
        print(f"Error: {str(e)}")
