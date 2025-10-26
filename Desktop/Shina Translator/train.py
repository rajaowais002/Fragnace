import json
import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, LSTM, Dense, Embedding
import pickle

# 1. Load and verify data
with open('prepared_data.json') as f:
    data = json.load(f)

eng_texts = [pair['english'].lower() for pair in data['conversations']]
shina_texts = [f"<start> {pair['shina']} <end>" for pair in data['conversations']]

# 2. Improved tokenization
eng_tokenizer = Tokenizer(oov_token='<unk>', filters='')
eng_tokenizer.fit_on_texts(eng_texts)

shina_tokenizer = Tokenizer(oov_token='<unk>', filters='')
shina_tokenizer.fit_on_texts(['<start>', '<end>'])  # Force special tokens first
shina_tokenizer.fit_on_texts(shina_texts)

# 3. Verify tokenization
print("\nEnglish vocab size:", len(eng_tokenizer.word_index))
print("Shina vocab size:", len(shina_tokenizer.word_index))
print("Sample English tokens:", list(eng_tokenizer.word_index.items())[:5])
print("Sample Shina tokens:", list(shina_tokenizer.word_index.items())[:5])

# 4. Sequence preparation
encoder_sequences = eng_tokenizer.texts_to_sequences(eng_texts)
decoder_sequences = shina_tokenizer.texts_to_sequences(shina_texts)

max_encoder_len = max(len(seq) for seq in encoder_sequences) + 2
max_decoder_len = max(len(seq) for seq in decoder_sequences) + 2

encoder_input_data = pad_sequences(encoder_sequences, maxlen=max_encoder_len, padding='post')
decoder_input_data = pad_sequences(decoder_sequences, maxlen=max_decoder_len, padding='post')

# 5. Target data
decoder_target_data = np.zeros_like(decoder_input_data)
decoder_target_data[:, :-1] = decoder_input_data[:, 1:]

# 6. Simplified model
embedding_dim = 64
lstm_units = 64

# Encoder
encoder_inputs = Input(shape=(None,))
enc_emb = Embedding(len(eng_tokenizer.word_index)+1, embedding_dim)(encoder_inputs)
encoder_lstm = LSTM(lstm_units, return_state=True)
_, state_h, state_c = encoder_lstm(enc_emb)

# Decoder
decoder_inputs = Input(shape=(None,))
dec_emb = Embedding(len(shina_tokenizer.word_index)+1, embedding_dim)(decoder_inputs)
decoder_lstm = LSTM(lstm_units, return_sequences=True, return_state=True)
decoder_outputs, _, _ = decoder_lstm(dec_emb, initial_state=[state_h, state_c])
decoder_dense = Dense(len(shina_tokenizer.word_index)+1, activation='softmax')
decoder_outputs = decoder_dense(decoder_outputs)

# 7. Compile and train
model = Model([encoder_inputs, decoder_inputs], decoder_outputs)
model.compile(optimizer='adam', loss='sparse_categorical_crossentropy')

history = model.fit(
    [encoder_input_data, decoder_input_data],
    decoder_target_data,
    batch_size=8,
    epochs=100,
    validation_split=0.2,
    callbacks=[
        tf.keras.callbacks.EarlyStopping(patience=5, monitor='val_loss'),
        tf.keras.callbacks.ModelCheckpoint('best_shina_model.keras', save_best_only=True)
    ]
)

# 8. Save tokenizers
with open('shina_tokenizers.pkl', 'wb') as f:
    pickle.dump((eng_tokenizer, shina_tokenizer), f)

print("\nTraining complete!")
print("Final training loss:", history.history['loss'][-1])
print("Final validation loss:", history.history['val_loss'][-1])