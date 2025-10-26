import numpy as np
import tensorflow as tf
from tensorflow.keras.layers import Input, LSTM, Dense, Embedding, Bidirectional, Attention, Concatenate
from tensorflow.keras.models import Model
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from sklearn.model_selection import train_test_split
import re
import json

# Load data from JSON file
with open('shina_data.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

def prepare_data(data):
    """Prepare parallel English-Shina sentences from the dataset."""
    english = []
    shina = []
    
    for conv in data['conversation']:
        if 'english' in conv and 'original' in conv and conv['original'].strip():
            # Preprocess and add start/end tokens
            eng = preprocess_text(conv['english'])
            shi = '<start> ' + preprocess_text(conv['original']) + ' <end>'
            english.append(eng)
            shina.append(shi)
    
    return english, shina

def preprocess_text(text):
    """Clean and normalize text."""
    text = text.lower().strip()
    text = re.sub(r'[^\w\s]', '', text)  # Remove punctuation
    text = re.sub(r'\s+', ' ', text)     # Collapse multiple spaces
    return text

# Load and prepare data
english_sentences, shina_sentences = prepare_data(data)

# Split data into train and test (80-20 split)
X_train, X_test, y_train, y_test = train_test_split(
    english_sentences, 
    shina_sentences, 
    test_size=0.2, 
    random_state=42
)

print(f"Training samples: {len(X_train)}")
print(f"Test samples: {len(X_test)}")

# Tokenization - Character Level
eng_tokenizer = Tokenizer(filters='', char_level=True)
eng_tokenizer.fit_on_texts(X_train)
eng_vocab_size = len(eng_tokenizer.word_index) + 1
print(f"English vocabulary size: {eng_vocab_size}")

shina_tokenizer = Tokenizer(filters='', char_level=True)
shina_tokenizer.fit_on_texts(y_train)
shina_vocab_size = len(shina_tokenizer.word_index) + 1
print(f"Shina vocabulary size: {shina_vocab_size}")

# Convert text to sequences
X_train_seq = eng_tokenizer.texts_to_sequences(X_train)
X_test_seq = eng_tokenizer.texts_to_sequences(X_test)
y_train_seq = shina_tokenizer.texts_to_sequences(y_train)
y_test_seq = shina_tokenizer.texts_to_sequences(y_test)

# Pad sequences
max_eng_len = max(len(seq) for seq in X_train_seq)
max_shina_len = max(len(seq) for seq in y_train_seq)

X_train_pad = pad_sequences(X_train_seq, maxlen=max_eng_len, padding='post')
X_test_pad = pad_sequences(X_test_seq, maxlen=max_eng_len, padding='post')
y_train_pad = pad_sequences(y_train_seq, maxlen=max_shina_len, padding='post')
y_test_pad = pad_sequences(y_test_seq, maxlen=max_shina_len, padding='post')

# Model parameters
embedding_dim = 256
lstm_units = 512
batch_size = 8  # Reduced due to small dataset
epochs = 100

# Encoder
encoder_inputs = Input(shape=(None,))
enc_emb = Embedding(eng_vocab_size, embedding_dim)(encoder_inputs)
encoder_lstm = Bidirectional(LSTM(lstm_units, return_sequences=True, return_state=True))
encoder_outputs, forward_h, forward_c, backward_h, backward_c = encoder_lstm(enc_emb)

state_h = Concatenate()([forward_h, backward_h])
state_c = Concatenate()([forward_c, backward_c])
encoder_states = [state_h, state_c]

# Decoder
decoder_inputs = Input(shape=(None,))
dec_emb = Embedding(shina_vocab_size, embedding_dim)(decoder_inputs)
decoder_lstm = LSTM(lstm_units * 2, return_sequences=True, return_state=True)
decoder_outputs, _, _ = decoder_lstm(dec_emb, initial_state=encoder_states)

# Attention
attention = Attention()([decoder_outputs, encoder_outputs])
decoder_concat = Concatenate()([decoder_outputs, attention])

# Dense layer
decoder_dense = Dense(shina_vocab_size, activation='softmax')
decoder_outputs = decoder_dense(decoder_concat)

# Model
model = Model([encoder_inputs, decoder_inputs], decoder_outputs)
model.compile(optimizer='adam', loss='sparse_categorical_crossentropy', metrics=['accuracy'])
model.summary()

# Prepare decoder input and output data
def prepare_decoder_data(y_data):
    decoder_input_data = y_data[:, :-1]
    decoder_target_data = y_data[:, 1:]
    return decoder_input_data, decoder_target_data

decoder_input_train, decoder_target_train = prepare_decoder_data(y_train_pad)
decoder_input_test, decoder_target_test = prepare_decoder_data(y_test_pad)

# Training
history = model.fit(
    [X_train_pad, decoder_input_train],
    np.expand_dims(decoder_target_train, -1),
    batch_size=batch_size,
    epochs=epochs,
    validation_data=(
        [X_test_pad, decoder_input_test],
        np.expand_dims(decoder_target_test, -1)
    ),
    callbacks=[
        tf.keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True)
    ]
)

# Inference models
encoder_model = Model(encoder_inputs, [encoder_outputs, state_h, state_c])

decoder_state_input_h = Input(shape=(lstm_units * 2,))
decoder_state_input_c = Input(shape=(lstm_units * 2,))
decoder_states_inputs = [decoder_state_input_h, decoder_state_input_c]

decoder_inputs_inf = Input(shape=(None,))
dec_emb_inf = Embedding(shina_vocab_size, embedding_dim)(decoder_inputs_inf)
decoder_outputs_inf, state_h_inf, state_c_inf = decoder_lstm(
    dec_emb_inf, initial_state=decoder_states_inputs)

attention_inf = Attention()([decoder_outputs_inf, encoder_outputs])
decoder_concat_inf = Concatenate()([decoder_outputs_inf, attention_inf])
decoder_outputs_inf = decoder_dense(decoder_concat_inf)

decoder_model = Model(
    [decoder_inputs_inf, encoder_outputs] + decoder_states_inputs,
    [decoder_outputs_inf] + [state_h_inf, state_c_inf]
)

# Decode sequence function
def decode_sequence(input_seq):
    # Encode the input as state vectors
    enc_out, enc_h, enc_c = encoder_model.predict(input_seq, verbose=0)
    
    # Generate empty target sequence of length 1 with start token
    target_seq = np.zeros((1, 1))
    target_seq[0, 0] = shina_tokenizer.word_index['<start>']
    
    # Sampling loop
    stop_condition = False
    decoded_sentence = ''
    
    while not stop_condition:
        output_tokens, h, c = decoder_model.predict(
            [target_seq, enc_out, enc_h, enc_c], verbose=0)
        
        # Sample a token
        sampled_token_index = np.argmax(output_tokens[0, -1, :])
        sampled_char = shina_tokenizer.index_word.get(sampled_token_index, '')
        
        # Exit condition: either hit max length or find stop token
        if (sampled_char == '<end>' or len(decoded_sentence) > max_shina_len):
            stop_condition = True
        else:
            decoded_sentence += sampled_char
        
        # Update the target sequence
        target_seq = np.zeros((1, 1))
        target_seq[0, 0] = sampled_token_index
        
        # Update states
        enc_h, enc_c = h, c
    
    return decoded_sentence

# Translation function
def translate_sentence(sentence):
    """Translate an English sentence to Shina."""
    try:
        # Preprocess
        sentence = preprocess_text(sentence)
        
        # Convert to sequence
        seq = eng_tokenizer.texts_to_sequences([sentence])
        padded_seq = pad_sequences(seq, maxlen=max_eng_len, padding='post')
        
        # Translate
        translated = decode_sequence(padded_seq)
        return translated
    except Exception as e:
        return f"Translation error: {str(e)}"

# Save the model and tokenizers
model.save('eng_shina_translator.h5')
with open('eng_tokenizer.json', 'w') as f:
    f.write(eng_tokenizer.to_json())
with open('shina_tokenizer.json', 'w') as f:
    f.write(shina_tokenizer.to_json())

# Interactive translation
print("\nEnglish to Shina Translator")
print("Type 'quit' to exit\n")

while True:
    english_input = input("Enter English sentence: ")
    if english_input.lower() == 'quit':
        break
    
    shina_translation = translate_sentence(english_input)
    print(f"Shina: {shina_translation}\n")

print("Shina tokenizer vocab:", shina_tokenizer.word_index)
print("Sample training data:", y_train_pad[0])
